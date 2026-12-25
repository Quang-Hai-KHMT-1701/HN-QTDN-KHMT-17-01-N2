from datetime import datetime, timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBangCong(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.emp = cls.env['hr.employee'].create({'name': 'NV Chấm công'})

    def test_tinh_bang_cong_tu_cham_cong(self):
        today = fields.Date.today()
        month_start = today.replace(day=1)
        for day_offset in (0, 1):
            day = month_start + timedelta(days=day_offset)
            self.env['hr.attendance'].create({
                'employee_id': self.emp.id,
                'check_in': datetime.combine(day, datetime.min.time()).replace(hour=8),
                'check_out': datetime.combine(day, datetime.min.time()).replace(hour=17),
            })
        record = self.env['nhan_su.bang_cong'].create({
            'nhan_vien_id': self.emp.id,
            'thang': str(month_start.month),
            'nam': month_start.year,
        })
        self.assertEqual(record.ngay_cong, 2)
        self.assertAlmostEqual(record.gio_lam, 18.0)
        self.assertAlmostEqual(record.gio_tang_ca, 2.0)

    def test_wizard_tao_bang_cong(self):
        today = fields.Date.today()
        wizard = self.env['nhan_su.bang_cong.wizard'].create({
            'thang': str(today.month),
            'nam': today.year,
        })
        wizard.action_generate()
        records = self.env['nhan_su.bang_cong'].search([
            ('thang', '=', str(today.month)),
            ('nam', '=', today.year),
        ])
        self.assertGreaterEqual(
            len(records),
            len(self.env['hr.employee'].search([('active', '=', True)])),
        )


@tagged('post_install', '-at_install')
class TestBangLuong(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.emp = cls.env['hr.employee'].create({'name': 'NV Lương'})
        cls.hop_dong = cls.env['nhan_su.hop_dong'].create({
            'nhan_vien_id': cls.emp.id,
            'loai_hop_dong': 'khong_xac_dinh',
            'date_start': fields.Date.today() - timedelta(days=30),
            'luong_co_ban': 20_000_000,
        })

    def _create_payslip(self, vals=None):
        base = {
            'nhan_vien_id': self.emp.id,
            'thang': str(fields.Date.today().month),
            'nam': fields.Date.today().year,
        }
        base.update(vals or {})
        return self.env['nhan_su.bang_luong'].create(base)

    def test_tinh_luong_va_thue(self):
        payslip = self._create_payslip({
            'luong_co_ban': 20_000_000,
            'he_so_luong': 1.0,
            'ngay_cong_chuan': 26,
            'ngay_cong': 26,
        })
        self.assertEqual(payslip.gross, 20_000_000)
        self.assertAlmostEqual(payslip.bhxh, 2_100_000)
        self.assertAlmostEqual(payslip.thu_nhap_chiu_thue, 6_900_000)
        self.assertAlmostEqual(payslip.thue_tncn, 440_000)
        self.assertAlmostEqual(payslip.thuc_linh, 17_460_000)

    def test_thue_luy_tien(self):
        Payslip = self.env['nhan_su.bang_luong']
        self.assertEqual(Payslip._calculate_pit(0), 0)
        self.assertAlmostEqual(Payslip._calculate_pit(5_000_000), 250_000)
        self.assertAlmostEqual(Payslip._calculate_pit(6_900_000), 440_000)
        self.assertAlmostEqual(Payslip._calculate_pit(20_000_000), 20_000_000 * 0.20 - 1_650_000)

    def test_action_compute_lay_hop_dong(self):
        payslip = self._create_payslip()
        payslip.action_compute()
        self.assertEqual(payslip.hop_dong_id, self.hop_dong)
        self.assertEqual(payslip.luong_co_ban, 20_000_000)

    def test_export_bank(self):
        payslip = self._create_payslip({'luong_co_ban': 10_000_000, 'ngay_cong': 26})
        payslip.action_confirm()
        action = payslip.action_export_bank()
        self.assertEqual(action['type'], 'ir.actions.act_url')

    def test_phieu_luong_report(self):
        payslip = self._create_payslip({'luong_co_ban': 10_000_000, 'ngay_cong': 26})
        html, _report_type = self.env['ir.actions.report']._render_qweb_html(
            'nhan_su.report_phieu_luong', payslip.ids,
        )
        content = html.decode() if isinstance(html, bytes) else html
        self.assertIn('PHIẾU LƯƠNG', content)

    def test_giam_tru_nguoi_phu_thuoc(self):
        self.env['nhan_su.nguoi_phu_thuoc'].create({
            'nhan_vien_id': self.emp.id,
            'ho_ten': 'Con A',
            'quan_he': 'con',
            'tu_ngay': fields.Date.today() - timedelta(days=365),
        })
        payslip = self._create_payslip({'luong_co_ban': 20_000_000, 'ngay_cong': 26})
        self.assertEqual(payslip.so_nguoi_phu_thuoc, 1)
        self.assertAlmostEqual(payslip.giam_tru_gia_canh, 15_400_000)
        self.assertAlmostEqual(payslip.thu_nhap_chiu_thue, 2_500_000)
        self.assertAlmostEqual(payslip.thue_tncn, 125_000)

    def test_cau_hinh_giam_tru(self):
        self.env['ir.config_parameter'].sudo().set_str('nhan_su.giam_tru_ban_than', '15000000')
        payslip = self._create_payslip({'luong_co_ban': 20_000_000, 'ngay_cong': 26})
        self.assertAlmostEqual(payslip.giam_tru_gia_canh, 15_000_000)
