import calendar
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import BinaryBytes

# Biểu thuế TNCN lũy tiến từng phần (tháng): (giới hạn thu nhập tính thuế, thuế suất, số giảm trừ nhanh)
PIT_BRACKETS = [
    (5_000_000, 0.05, 0),
    (10_000_000, 0.10, 250_000),
    (18_000_000, 0.15, 750_000),
    (32_000_000, 0.20, 1_650_000),
    (52_000_000, 0.25, 3_250_000),
    (80_000_000, 0.30, 5_850_000),
    (float('inf'), 0.35, 9_850_000),
]
GIAM_TRU_BAN_THAN = 11_000_000
BHXH_RATE = 0.105  # 8% BHXH + 1.5% BHYT + 1% BHTN (phần người lao động)


class NhanSuBangLuong(models.Model):
    _name = 'nhan_su.bang_luong'
    _description = 'Phiếu lương'
    _inherit = ['mail.thread', 'ttdn.audit.mixin']
    _order = 'nam desc, thang desc, nhan_vien_id'

    nhan_vien_id = fields.Many2one('hr.employee', 'Nhân viên', required=True, ondelete='cascade')
    thang = fields.Selection(
        [(str(i), f'Tháng {i}') for i in range(1, 13)],
        string='Tháng', required=True,
        default=lambda self: str(fields.Date.today().month),
    )
    nam = fields.Integer('Năm', required=True, default=lambda self: fields.Date.today().year)
    hop_dong_id = fields.Many2one('nhan_su.hop_dong', string='Hợp đồng')

    luong_co_ban = fields.Float('Lương cơ bản')
    he_so_luong = fields.Float('Hệ số lương', default=1.0)
    phu_cap = fields.Float('Phụ cấp')
    ngay_cong_chuan = fields.Integer('Ngày công chuẩn', default=26)
    ngay_cong = fields.Integer('Ngày công')
    gio_tang_ca = fields.Float('Giờ tăng ca')

    so_nguoi_phu_thuoc = fields.Integer('Số người phụ thuộc', compute='_compute_so_nguoi_phu_thuoc')
    giam_tru_gia_canh = fields.Float('Giảm trừ gia cảnh', compute='_compute_amounts', store=True)

    luong_theo_cong = fields.Float('Lương theo công', compute='_compute_amounts', store=True)
    don_gia_tang_ca = fields.Float('Đơn giá tăng ca', compute='_compute_amounts', store=True)
    tien_tang_ca = fields.Float('Tiền tăng ca', compute='_compute_amounts', store=True)
    thuong = fields.Float('Thưởng')
    khau_tru = fields.Float('Khấu trừ')
    gross = fields.Float('Tổng thu nhập', compute='_compute_amounts', store=True)
    bhxh = fields.Float('BHXH/BHYT/BHTN (10.5%)', compute='_compute_amounts', store=True)
    thu_nhap_chiu_thue = fields.Float('Thu nhập chịu thuế', compute='_compute_amounts', store=True)
    thue_tncn = fields.Float('Thuế TNCN', compute='_compute_amounts', store=True)
    thuc_linh = fields.Float('Thực lĩnh', compute='_compute_amounts', store=True)

    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('paid', 'Đã chi trả'),
    ], string='Trạng thái', default='draft', tracking=True)
    note = fields.Text('Ghi chú')

    _unique = models.Constraint(
        'UNIQUE(nhan_vien_id, thang, nam)',
        'Phiếu lương đã tồn tại cho nhân viên trong tháng!',
    )

    @api.depends('luong_co_ban', 'he_so_luong', 'ngay_cong_chuan', 'ngay_cong',
                 'gio_tang_ca', 'phu_cap', 'thuong', 'khau_tru', 'so_nguoi_phu_thuoc')
    def _compute_amounts(self):
        for rec in self:
            luong = rec.luong_co_ban * (rec.he_so_luong or 1.0)
            if rec.ngay_cong_chuan:
                luong = luong * rec.ngay_cong / rec.ngay_cong_chuan
            rec.luong_theo_cong = luong
            rec.don_gia_tang_ca = (luong / (rec.ngay_cong * 8) * 1.5) if rec.ngay_cong else 0.0
            rec.tien_tang_ca = rec.don_gia_tang_ca * rec.gio_tang_ca
            rec.gross = luong + rec.tien_tang_ca + rec.phu_cap + rec.thuong - rec.khau_tru
            rec.bhxh = rec.gross * BHXH_RATE
            rec.giam_tru_gia_canh = (
                self._get_personal_deduction()
                + (rec.so_nguoi_phu_thuoc or 0) * self._get_dependent_deduction()
            )
            rec.thu_nhap_chiu_thue = max(0.0, rec.gross - rec.bhxh - rec.giam_tru_gia_canh)
            rec.thue_tncn = self._calculate_pit(rec.thu_nhap_chiu_thue)
            rec.thuc_linh = rec.gross - rec.bhxh - rec.thue_tncn

    @api.depends('nhan_vien_id', 'thang', 'nam')
    def _compute_so_nguoi_phu_thuoc(self):
        for rec in self:
            if not rec.nhan_vien_id or not rec.thang:
                rec.so_nguoi_phu_thuoc = 0
                continue
            month, year = int(rec.thang), rec.nam
            first = date(year, month, 1)
            last = date(year, month, calendar.monthrange(year, month)[1])
            rec.so_nguoi_phu_thuoc = self.env['nhan_su.nguoi_phu_thuoc'].search_count([
                ('nhan_vien_id', '=', rec.nhan_vien_id.id),
                ('active', '=', True),
                ('tu_ngay', '<=', last),
                '|', ('den_ngay', '=', False), ('den_ngay', '>=', first),
            ])

    @api.model
    def _get_personal_deduction(self):
        value = self.env['ir.config_parameter'].sudo().get_str('nhan_su.giam_tru_ban_than')
        try:
            return float(value) if value else float(GIAM_TRU_BAN_THAN)
        except ValueError:
            return float(GIAM_TRU_BAN_THAN)

    @api.model
    def _get_dependent_deduction(self):
        value = self.env['ir.config_parameter'].sudo().get_str('nhan_su.giam_tru_nguoi_phu_thuoc')
        try:
            return float(value) if value else 4_400_000.0
        except ValueError:
            return 4_400_000.0

    @api.model
    def _calculate_pit(self, taxable):
        """Thuế TNCN lũy tiến từng phần (đơn giản hóa, theo tháng)."""
        for limit, rate, deduction in PIT_BRACKETS:
            if taxable <= limit:
                return max(0.0, taxable * rate - deduction)
        return 0.0

    def action_compute(self):
        BangCong = self.env['nhan_su.bang_cong']
        HopDong = self.env['nhan_su.hop_dong']
        for rec in self:
            contract = HopDong.search([
                ('nhan_vien_id', '=', rec.nhan_vien_id.id),
                ('state', '=', 'running'),
            ], order='date_start desc', limit=1)
            timesheet = BangCong.search([
                ('nhan_vien_id', '=', rec.nhan_vien_id.id),
                ('thang', '=', rec.thang),
                ('nam', '=', rec.nam),
            ], limit=1)
            rec.write({
                'hop_dong_id': contract.id or False,
                'luong_co_ban': contract.luong_co_ban if contract else 0.0,
                'he_so_luong': contract.he_so_luong if contract else 1.0,
                'phu_cap': contract.phu_cap if contract else 0.0,
                'ngay_cong_chuan': timesheet.ngay_cong_chuan if timesheet else 26,
                'ngay_cong': timesheet.ngay_cong if timesheet else 0,
                'gio_tang_ca': timesheet.gio_tang_ca if timesheet else 0.0,
            })

    def action_confirm(self):
        self.filtered(lambda rec: rec.state == 'draft').write({'state': 'confirmed'})

    def action_pay(self):
        self.filtered(lambda rec: rec.state == 'confirmed').write({'state': 'paid'})

    def action_export_bank(self):
        """Xuất file chuyển khoản ngân hàng (CSV) cho các phiếu đã xác nhận."""
        records = self.filtered(lambda rec: rec.state in ('confirmed', 'paid'))
        if not records:
            raise UserError('Không có phiếu lương đã xác nhận để xuất.')
        lines = ['Mã nhân viên,Tên nhân viên,Số tài khoản,Số tiền']
        for rec in records:
            account = rec.nhan_vien_id.bank_account_ids[:1]
            lines.append(
                f'{rec.nhan_vien_id.id},{rec.nhan_vien_id.name},'
                f'{account.account_number or ""},{rec.thuc_linh:.0f}'
            )
        content = '\n'.join(lines)
        attachment = self.env['ir.attachment'].create({
            'name': f'chuyen_khoan_{fields.Date.today()}.csv',
            'raw': BinaryBytes(content.encode('utf-8')),
            'res_model': self._name,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }


class NhanSuBangLuongWizard(models.TransientModel):
    _name = 'nhan_su.bang_luong.wizard'
    _description = 'Tính lương tháng'

    thang = fields.Selection(
        [(str(i), f'Tháng {i}') for i in range(1, 13)],
        required=True, default=lambda self: str(fields.Date.today().month),
    )
    nam = fields.Integer('Năm', required=True, default=lambda self: fields.Date.today().year)

    def action_generate(self):
        self.ensure_one()
        Payslip = self.env['nhan_su.bang_luong']
        contracts = self.env['nhan_su.hop_dong'].search([('state', '=', 'running')])
        for contract in contracts:
            payslip = Payslip.search([
                ('nhan_vien_id', '=', contract.nhan_vien_id.id),
                ('thang', '=', self.thang),
                ('nam', '=', self.nam),
            ], limit=1)
            if not payslip:
                payslip = Payslip.create({
                    'nhan_vien_id': contract.nhan_vien_id.id,
                    'thang': self.thang,
                    'nam': self.nam,
                })
            payslip.action_compute()
        return {'type': 'ir.actions.act_window_close'}
