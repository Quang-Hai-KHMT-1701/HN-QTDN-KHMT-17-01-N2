import logging
from datetime import timedelta

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

SLA_DAYS = {
    'khan_cap': 0.25,
    'cao': 1,
    'trung_binh': 3,
    'thap': 5,
}


class QlkhTicket(models.Model):
    _name = 'qlkh.ticket'
    _description = 'Ticket hỗ trợ khách hàng'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'ttdn.audit.mixin']
    _order = 'create_date desc, id desc'

    name = fields.Char('Tiêu đề', required=True)
    customer_id = fields.Many2one('qlkh.customer', 'Khách hàng', required=True)
    nhan_vien_id = fields.Many2one('hr.employee', 'Người xử lý')
    kenh = fields.Selection([
        ('dien_thoai', 'Điện thoại'),
        ('email', 'Email'),
        ('truc_tiep', 'Trực tiếp'),
        ('web', 'Website'),
    ], string='Kênh tiếp nhận', default='truc_tiep')
    uu_tien = fields.Selection([
        ('thap', 'Thấp'),
        ('trung_binh', 'Trung bình'),
        ('cao', 'Cao'),
        ('khan_cap', 'Khẩn cấp'),
    ], string='Ưu tiên', default='trung_binh', required=True)
    mo_ta = fields.Text('Mô tả')
    stage = fields.Selection([
        ('moi', 'Mới'),
        ('dang_xu_ly', 'Đang xử lý'),
        ('cho_khach', 'Chờ khách hàng'),
        ('da_giai_quyet', 'Đã giải quyết'),
        ('dong', 'Đóng'),
    ], string='Trạng thái', default='moi', tracking=True)
    date_deadline = fields.Datetime('Hạn xử lý (SLA)')
    is_overdue = fields.Boolean('Quá hạn', compute='_compute_is_overdue', store=True)
    csat_diem = fields.Integer('Điểm hài lòng (1-5)')
    csat_nhan_xet = fields.Text('Phản hồi khách hàng')

    @api.depends('date_deadline', 'stage')
    def _compute_is_overdue(self):
        now = fields.Datetime.now()
        for rec in self:
            rec.is_overdue = bool(
                rec.date_deadline
                and rec.stage not in ('da_giai_quyet', 'dong')
                and rec.date_deadline < now
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('date_deadline'):
                days = SLA_DAYS.get(vals.get('uu_tien', 'trung_binh'), 3)
                vals['date_deadline'] = fields.Datetime.now() + timedelta(days=days)
        return super().create(vals_list)

    def action_start(self):
        self.write({'stage': 'dang_xu_ly'})

    def action_resolve(self):
        self.write({'stage': 'da_giai_quyet'})

    def action_close(self):
        self.write({'stage': 'dong'})

    @api.model
    def _cron_escalate_overdue(self):
        """Nhắc các ticket quá hạn SLA."""
        tickets = self.search([
            ('stage', 'not in', ('da_giai_quyet', 'dong')),
            ('date_deadline', '<', fields.Datetime.now()),
        ])
        Activity = self.env['mail.activity']
        for ticket in tickets:
            user = ticket.nhan_vien_id.user_id
            if not user:
                continue
            existing = Activity.search([
                ('res_model', '=', ticket._name),
                ('res_id', '=', ticket.id),
                ('user_id', '=', user.id),
                ('summary', '=', 'Ticket quá hạn SLA'),
            ], limit=1)
            if existing:
                continue
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type:
                ticket.activity_schedule(
                    act_type_xmlid='mail.mail_activity_data_todo',
                    user_id=user.id,
                    summary='Ticket quá hạn SLA',
                    note=f'Ticket "{ticket.name}" đã quá hạn xử lý ({ticket.date_deadline}).',
                )
