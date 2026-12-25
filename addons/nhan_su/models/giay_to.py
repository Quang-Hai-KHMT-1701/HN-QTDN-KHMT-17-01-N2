from odoo import api, fields, models
from datetime import timedelta

LOAI_GIAY_TO = [
    ('cccd', 'Căn cước công dân'),
    ('ho_chieu', 'Hộ chiếu'),
    ('giay_phep_lao_dong', 'Giấy phép lao động'),
    ('kham_suc_khoe', 'Khám sức khỏe'),
    ('bhxh', 'Sổ BHXH'),
    ('chung_chi', 'Chứng chỉ / bằng cấp'),
    ('noi_quy', 'Nội quy lao động'),
    ('thoa_uoc', 'Thỏa ước lao động'),
    ('khac', 'Khác'),
]


class NhanSuGiayTo(models.Model):
    _name = 'nhan_su.giay_to'
    _description = 'Giấy tờ, hồ sơ pháp lý nhân sự'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'ttdn.audit.mixin']
    _order = 'ngay_het_han desc, id desc'

    nhan_vien_id = fields.Many2one('hr.employee', 'Nhân viên', required=True, ondelete='cascade')
    loai = fields.Selection(LOAI_GIAY_TO, string='Loại giấy tờ', required=True, default='khac')
    so_giay_to = fields.Char('Số')
    ngay_cap = fields.Date('Ngày cấp')
    ngay_het_han = fields.Date('Ngày hết hạn')
    file = fields.Binary('Tệp đính kèm', attachment=True)
    file_name = fields.Char('Tên tệp')
    ghi_chu = fields.Text('Ghi chú')
    state = fields.Selection([
        ('valid', 'Còn hiệu lực'),
        ('expiring', 'Sắp hết hạn'),
        ('expired', 'Hết hạn'),
    ], string='Trạng thái', compute='_compute_state', store=True)

    @api.depends('ngay_het_han')
    def _compute_state(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if not rec.ngay_het_han:
                rec.state = 'valid'
            elif rec.ngay_het_han < today:
                rec.state = 'expired'
            elif rec.ngay_het_han <= today + timedelta(days=30):
                rec.state = 'expiring'
            else:
                rec.state = 'valid'

    @api.model
    def _cron_check_expiry(self):
        """Cảnh báo giấy tờ sắp hết hạn trong 30 ngày."""
        today = fields.Date.today()
        documents = self.search([
            ('ngay_het_han', '>=', today),
            ('ngay_het_han', '<=', today + timedelta(days=30)),
        ])
        Activity = self.env['mail.activity']
        for document in documents:
            user = document.nhan_vien_id.user_id or document.nhan_vien_id.parent_id.user_id
            if not user:
                hr_group = self.env.ref('ttdn_security.group_role_hr', raise_if_not_found=False)
                user = hr_group and hr_group.all_user_ids[:1] or self.env.ref('base.user_admin', raise_if_not_found=False)
            if not user:
                continue
            existing = Activity.search([
                ('res_model', '=', document._name),
                ('res_id', '=', document.id),
                ('user_id', '=', user.id),
                ('summary', '=', 'Giấy tờ sắp hết hạn'),
            ], limit=1)
            if existing:
                continue
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type:
                document.activity_schedule(
                    act_type_xmlid='mail.mail_activity_data_todo',
                    user_id=user.id,
                    summary='Giấy tờ sắp hết hạn',
                    note=f'{dict(LOAI_GIAY_TO).get(document.loai)} của {document.nhan_vien_id.name} hết hạn ngày {document.ngay_het_han}.',
                )
