from odoo import api, fields, models

DEFAULT_CRITERIA = [
    ('Thái độ làm việc', 20),
    ('Chất lượng công việc', 25),
    ('Tiến độ công việc', 20),
    ('Kỹ năng chuyên môn', 20),
    ('Tinh thần đồng đội', 15),
]


class NhanSuDanhGia(models.Model):
    _name = 'nhan_su.danh_gia'
    _description = 'Đánh giá KPI nhân viên'
    _inherit = ['mail.thread', 'ttdn.audit.mixin']
    _order = 'nam desc, id desc'

    name = fields.Char('Tên', compute='_compute_name', store=True)
    nhan_vien_id = fields.Many2one('hr.employee', 'Nhân viên', required=True, ondelete='cascade')
    ky = fields.Selection([
        ('thang', 'Tháng'),
        ('quy', 'Quý'),
        ('nam', 'Năm'),
    ], string='Kỳ đánh giá', required=True, default='thang')
    nam = fields.Integer('Năm', required=True, default=lambda self: fields.Date.today().year)
    thang = fields.Selection(
        [(str(i), f'Tháng {i}') for i in range(1, 13)], string='Tháng',
    )
    quy = fields.Selection([('1', 'Quý 1'), ('2', 'Quý 2'), ('3', 'Quý 3'), ('4', 'Quý 4')], string='Quý')
    line_ids = fields.One2many('nhan_su.danh_gia.line', 'danh_gia_id', 'Tiêu chí')
    tong_diem = fields.Float('Tổng điểm', compute='_compute_tong_diem', store=True)
    xep_loai = fields.Selection([
        ('a_plus', 'A+ (Xuất sắc)'),
        ('a', 'A (Tốt)'),
        ('b', 'B (Khá)'),
        ('c', 'C (Trung bình)'),
        ('d', 'D (Cần cải thiện)'),
    ], string='Xếp loại', compute='_compute_tong_diem', store=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('self_eval', 'Tự đánh giá'),
        ('manager_eval', 'Quản lý đánh giá'),
        ('done', 'Hoàn tất'),
    ], string='Trạng thái', default='draft', tracking=True)
    nhan_xet = fields.Text('Nhận xét')
    ket_qua = fields.Selection([
        ('khong', 'Không'),
        ('khen_thuong', 'Khen thưởng'),
        ('ky_luat', 'Kỷ luật'),
    ], string='Kết quả', default='khong')
    muc_thuong_phat = fields.Text('Mức thưởng / hình thức kỷ luật')

    @api.depends('nhan_vien_id', 'ky', 'nam', 'thang', 'quy')
    def _compute_name(self):
        for rec in self:
            label = dict(rec._fields['ky'].selection).get(rec.ky, '')
            detail = ''
            if rec.ky == 'thang' and rec.thang:
                detail = f' {rec.thang}'
            elif rec.ky == 'quy' and rec.quy:
                detail = f' Q{rec.quy}'
            rec.name = f'{label}{detail}/{rec.nam} - {rec.nhan_vien_id.name or ""}'

    @api.depends('line_ids.diem_cuoi', 'line_ids.trong_so')
    def _compute_tong_diem(self):
        for rec in self:
            lines = rec.line_ids
            total_weight = sum(lines.mapped('trong_so'))
            if not lines or not total_weight:
                rec.tong_diem = 0.0
            else:
                rec.tong_diem = sum(line.diem_cuoi * line.trong_so for line in lines) / total_weight
            score = rec.tong_diem
            if score >= 9:
                rec.xep_loai = 'a_plus'
            elif score >= 8:
                rec.xep_loai = 'a'
            elif score >= 7:
                rec.xep_loai = 'b'
            elif score >= 5:
                rec.xep_loai = 'c'
            else:
                rec.xep_loai = 'd'

    def action_load_criteria(self):
        for rec in self:
            if rec.line_ids:
                continue
            rec.line_ids = [
                (0, 0, {'tieu_chi': name, 'trong_so': weight})
                for name, weight in DEFAULT_CRITERIA
            ]

    def action_self_eval(self):
        self.write({'state': 'self_eval'})

    def action_manager_eval(self):
        self.write({'state': 'manager_eval'})

    def action_done(self):
        self.write({'state': 'done'})


class NhanSuDanhGiaLine(models.Model):
    _name = 'nhan_su.danh_gia.line'
    _description = 'Tiêu chí đánh giá'
    _order = 'id'

    danh_gia_id = fields.Many2one('nhan_su.danh_gia', required=True, ondelete='cascade')
    tieu_chi = fields.Char('Tiêu chí', required=True)
    trong_so = fields.Float('Trọng số', default=20)
    diem_tu = fields.Float('Tự đánh giá')
    diem_quan_ly = fields.Float('Quản lý đánh giá')
    diem_cuoi = fields.Float('Điểm cuối', compute='_compute_diem_cuoi', store=True)
    ghi_chu = fields.Text('Ghi chú')

    @api.depends('diem_tu', 'diem_quan_ly')
    def _compute_diem_cuoi(self):
        for rec in self:
            rec.diem_cuoi = rec.diem_quan_ly or rec.diem_tu
