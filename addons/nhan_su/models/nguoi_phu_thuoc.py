from odoo import api, fields, models


class NhanSuNguoiPhuThuoc(models.Model):
    _name = 'nhan_su.nguoi_phu_thuoc'
    _description = 'Người phụ thuộc (giảm trừ gia cảnh)'
    _inherit = ['ttdn.audit.mixin']
    _order = 'nhan_vien_id, id'

    nhan_vien_id = fields.Many2one('hr.employee', 'Nhân viên', required=True, ondelete='cascade')
    ho_ten = fields.Char('Họ tên', required=True)
    quan_he = fields.Selection([
        ('con', 'Con'),
        ('vo_chong', 'Vợ/Chồng'),
        ('cha_me', 'Cha/Mẹ'),
        ('khac', 'Khác'),
    ], string='Quan hệ', default='con', required=True)
    ngay_sinh = fields.Date('Ngày sinh')
    ma_so_thue = fields.Char('Mã số thuế')
    tu_ngay = fields.Date('Từ ngày', default=fields.Date.context_today, required=True)
    den_ngay = fields.Date('Đến ngày')
    active = fields.Boolean(default=True)
    dang_hieu_luc = fields.Boolean('Đang hiệu lực', compute='_compute_dang_hieu_luc')

    @api.depends('tu_ngay', 'den_ngay', 'active')
    def _compute_dang_hieu_luc(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.dang_hieu_luc = bool(
                rec.active
                and rec.tu_ngay and rec.tu_ngay <= today
                and (not rec.den_ngay or rec.den_ngay >= today)
            )
