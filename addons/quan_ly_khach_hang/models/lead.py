import logging
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

STAGES = [
    ('moi', 'Mới'),
    ('lien_he', 'Đã liên hệ'),
    ('du_dieu_kien', 'Đủ điều kiện'),
    ('bao_gia', 'Đã báo giá'),
    ('dam_phan', 'Đàm phán'),
    ('thang', 'Thắng'),
    ('thua', 'Thua'),
]


class QlkhLead(models.Model):
    _name = 'qlkh.lead'
    _description = 'Lead / Cơ hội bán hàng'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'ttdn.audit.mixin']
    _order = 'priority desc, create_date desc'

    name = fields.Char('Tiêu đề', required=True)
    contact_name = fields.Char('Người liên hệ')
    company_name = fields.Char('Công ty')
    email = fields.Char('Email')
    phone = fields.Char('Điện thoại')
    customer_id = fields.Many2one('qlkh.customer', 'Khách hàng')
    nguon = fields.Selection([
        ('web', 'Website'),
        ('email', 'Email'),
        ('facebook', 'Facebook'),
        ('gioi_thieu', 'Giới thiệu'),
        ('su_kien', 'Sự kiện'),
        ('khac', 'Khác'),
    ], string='Nguồn', default='khac', tracking=True)
    stage = fields.Selection(STAGES, string='Giai đoạn', default='moi', tracking=True,
                             group_expand='_group_expand_stage')
    xac_suat = fields.Float('Xác suất (%)', default=10)
    doanh_thu_du_kien = fields.Float('Doanh thu dự kiến')
    doanh_thu_co_so = fields.Float('Doanh thu theo xác suất', compute='_compute_weighted', store=True)
    nhan_vien_phu_trach_id = fields.Many2one('hr.employee', 'Nhân viên phụ trách')
    ngay_hen = fields.Date('Ngày hẹn tiếp theo')
    last_activity_date = fields.Datetime('Hoạt động gần nhất', default=fields.Datetime.now)
    ly_do_thua = fields.Text('Lý do thua')
    doi_thu = fields.Char('Đối thủ')
    tags = fields.Char('Tags')
    priority = fields.Selection([
        ('0', 'Thường'), ('1', 'Ưu tiên'),
    ], default='0')
    score = fields.Integer('Điểm tiềm năng', compute='_compute_score', store=True)
    note = fields.Text('Ghi chú')

    @api.model
    def _group_expand_stage(self, stages, domain):
        return [key for key, _label in STAGES]

    @api.depends('doanh_thu_du_kien', 'xac_suat')
    def _compute_weighted(self):
        for rec in self:
            rec.doanh_thu_co_so = rec.doanh_thu_du_kien * (rec.xac_suat or 0) / 100.0

    @api.depends('doanh_thu_du_kien', 'xac_suat', 'stage')
    def _compute_score(self):
        for rec in self:
            score = (rec.xac_suat or 0) * 0.5 + min(50.0, (rec.doanh_thu_du_kien or 0) / 1_000_000)
            rec.score = min(100, int(score))

    def action_convert_customer(self):
        for rec in self:
            if rec.customer_id:
                continue
            customer = self.env['qlkh.customer'].create({
                'name': rec.company_name or rec.contact_name or rec.name,
                'customer_type': 'doanh_nghiep' if rec.company_name else 'ca_nhan',
                'email': rec.email,
                'phone': rec.phone,
                'nhan_vien_phu_trach_id': rec.nhan_vien_phu_trach_id.id,
            })
            rec.customer_id = customer.id

    def action_mark_won(self):
        self.write({'stage': 'thang', 'xac_suat': 100})

    def action_mark_lost(self):
        for rec in self:
            if not rec.ly_do_thua:
                raise UserError('Nhập lý do thua trước khi đánh dấu Thua.')
        self.write({'stage': 'thua', 'xac_suat': 0})

    @api.model
    def _create_from_web(self, payload):
        """Tạo lead từ form website (phân chia vòng tròn cho sales)."""
        payload = payload or {}
        if not (payload.get('name') or payload.get('contact_name')):
            raise UserError('Thiếu tiêu đề hoặc tên người liên hệ.')
        employees = self.env['hr.employee'].search([('user_id', '!=', False)])
        assigned = employees[self.search_count([]) % len(employees)] if employees else False
        return self.create({
            'name': payload.get('name') or f"Lead web - {payload.get('contact_name')}",
            'contact_name': payload.get('contact_name'),
            'company_name': payload.get('company_name'),
            'email': payload.get('email'),
            'phone': payload.get('phone'),
            'nguon': 'web',
            'note': payload.get('message'),
            'nhan_vien_phu_trach_id': assigned.id if assigned else False,
        })

    @api.model
    def _cron_followup_stale_leads(self):
        """Nhắc các lead không có hoạt động trong 7 ngày."""
        threshold = fields.Datetime.now() - timedelta(days=7)
        leads = self.search([
            ('stage', 'not in', ('thang', 'thua')),
            ('last_activity_date', '<', threshold),
        ])
        Activity = self.env['mail.activity']
        for lead in leads:
            user = lead.nhan_vien_phu_trach_id.user_id
            if not user:
                continue
            existing = Activity.search([
                ('res_model', '=', lead._name),
                ('res_id', '=', lead.id),
                ('user_id', '=', user.id),
                ('summary', '=', 'Lead chưa được chăm sóc'),
            ], limit=1)
            if existing:
                continue
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type:
                lead.activity_schedule(
                    act_type_xmlid='mail.mail_activity_data_todo',
                    user_id=user.id,
                    summary='Lead chưa được chăm sóc',
                    note=f'Lead "{lead.name}" không có hoạt động trong 7 ngày.',
                )
