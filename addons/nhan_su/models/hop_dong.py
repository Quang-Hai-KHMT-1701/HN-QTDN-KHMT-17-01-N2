from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

LOAI_HOP_DONG = [
    ('thu_viec', 'Thử việc'),
    ('xac_dinh_thoi_han', 'Xác định thời hạn'),
    ('khong_xac_dinh', 'Không xác định thời hạn'),
    ('theo_vu', 'Theo vụ việc'),
]


class NhanSuHopDong(models.Model):
    _name = 'nhan_su.hop_dong'
    _description = 'Hợp đồng lao động'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'ttdn.audit.mixin']
    _order = 'date_start desc, id desc'

    name = fields.Char('Số hợp đồng', required=True, copy=False,
                       default=lambda self: self.env['ir.sequence'].next_by_code('nhan_su.hop_dong') or 'HĐ')
    nhan_vien_id = fields.Many2one('hr.employee', string='Nhân viên', required=True,
                                  ondelete='cascade', tracking=True)
    don_vi_id = fields.Many2one('don_vi', string='Đơn vị')
    chuc_vu_id = fields.Many2one('chuc_vu', string='Chức vụ')
    loai_hop_dong = fields.Selection(LOAI_HOP_DONG, string='Loại hợp đồng',
                                    required=True, default='thu_viec', tracking=True)
    date_start = fields.Date('Ngày bắt đầu', required=True,
                             default=fields.Date.context_today, tracking=True)
    date_end = fields.Date('Ngày kết thúc', tracking=True)
    luong_co_ban = fields.Float('Lương cơ bản', groups='ttdn_security.group_role_hr,ttdn_security.group_role_payroll,ttdn_security.group_role_auditor')
    he_so_luong = fields.Float('Hệ số lương', groups='ttdn_security.group_role_hr,ttdn_security.group_role_payroll,ttdn_security.group_role_auditor')
    phu_cap = fields.Float('Phụ cấp', groups='ttdn_security.group_role_hr,ttdn_security.group_role_payroll,ttdn_security.group_role_auditor')
    terminated = fields.Boolean('Đã chấm dứt', readonly=True)
    terminate_date = fields.Date('Ngày chấm dứt', readonly=True)
    terminate_reason = fields.Text('Lý do chấm dứt', readonly=True)
    state = fields.Selection([
        ('draft', 'Nháp / Chưa hiệu lực'),
        ('running', 'Đang hiệu lực'),
        ('expired', 'Hết hạn'),
        ('terminated', 'Đã chấm dứt'),
    ], string='Trạng thái', compute='_compute_state', store=True, tracking=True)
    note = fields.Text('Ghi chú')

    @api.depends('date_start', 'date_end', 'terminated')
    def _compute_state(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.terminated:
                rec.state = 'terminated'
            elif rec.date_start and rec.date_start > today:
                rec.state = 'draft'
            elif rec.date_end and rec.date_end < today:
                rec.state = 'expired'
            else:
                rec.state = 'running'

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            if rec.date_start and rec.date_end and rec.date_end < rec.date_start:
                raise UserError('Ngày kết thúc phải sau ngày bắt đầu.')

    def action_terminate(self):
        for rec in self:
            if rec.terminated:
                continue
            rec.write({
                'terminated': True,
                'terminate_date': fields.Date.today(),
            })

    def action_renew(self):
        """Tạo hợp đồng mới nối tiếp hợp đồng hiện tại."""
        self.ensure_one()
        if self.terminated:
            raise UserError('Hợp đồng đã chấm dứt, không thể gia hạn.')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gia hạn hợp đồng',
            'res_model': 'nhan_su.hop_dong',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_nhan_vien_id': self.nhan_vien_id.id,
                'default_don_vi_id': self.don_vi_id.id,
                'default_chuc_vu_id': self.chuc_vu_id.id,
                'default_loai_hop_dong': self.loai_hop_dong,
                'default_date_start': self.date_end or fields.Date.today(),
                'default_luong_co_ban': self.luong_co_ban,
                'default_he_so_luong': self.he_so_luong,
                'default_phu_cap': self.phu_cap,
            },
        }

    @api.model
    def _cron_check_contract_expiry(self):
        """Cảnh báo hợp đồng sắp hết hạn trong 30 ngày tới."""
        today = fields.Date.today()
        soon = today + timedelta(days=30)
        contracts = self.search([
            ('terminated', '=', False),
            ('date_end', '!=', False),
            ('date_end', '>=', today),
            ('date_end', '<=', soon),
        ])
        Activity = self.env['mail.activity']
        for contract in contracts:
            user = (
                contract.nhan_vien_id.parent_id.user_id
                or contract.nhan_vien_id.department_id.manager_id.user_id
            )
            if not user:
                hr_group = self.env.ref('ttdn_security.group_role_hr', raise_if_not_found=False)
                user = hr_group and hr_group.all_user_ids[:1] or self.env.ref('base.user_admin', raise_if_not_found=False)
            if not user:
                continue
            existing = Activity.search([
                ('res_model', '=', contract._name),
                ('res_id', '=', contract.id),
                ('user_id', '=', user.id),
                ('summary', '=', 'Hợp đồng sắp hết hạn'),
            ], limit=1)
            if existing:
                continue
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type:
                contract.activity_schedule(
                    act_type_xmlid='mail.mail_activity_data_todo',
                    user_id=user.id,
                    summary='Hợp đồng sắp hết hạn',
                    note=f'Hợp đồng {contract.name} của {contract.nhan_vien_id.name} hết hạn ngày {contract.date_end}.',
                )
