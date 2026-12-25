from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestHopDong(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.user_hr = Users.create({
            'name': 'HR Contract Tester',
            'login': 'hr_contract_test',
            'group_ids': [(6, 0, [cls.env.ref('ttdn_security.group_role_hr').id])],
        })
        cls.user_emp = Users.create({
            'name': 'Emp Contract Tester',
            'login': 'emp_contract_test',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.user_other = Users.create({
            'name': 'Other Contract Tester',
            'login': 'other_contract_test',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.emp = cls.env['hr.employee'].create({'name': 'NV Hợp đồng', 'user_id': cls.user_emp.id})
        cls.emp_other = cls.env['hr.employee'].create({'name': 'NV Khác', 'user_id': cls.user_other.id})

    def _create_contract(self, employee=None, date_end=None):
        return self.env['nhan_su.hop_dong'].create({
            'nhan_vien_id': (employee or self.emp).id,
            'loai_hop_dong': 'xac_dinh_thoi_han',
            'date_start': fields.Date.today() - timedelta(days=100),
            'date_end': date_end or fields.Date.today() + timedelta(days=200),
            'luong_co_ban': 10000000,
        })

    def test_ma_hop_dong_tu_dong(self):
        contract_1 = self._create_contract()
        contract_2 = self._create_contract()
        self.assertTrue(contract_1.name)
        self.assertNotEqual(contract_1.name, contract_2.name)

    def test_trang_thai_hop_dong(self):
        contract = self._create_contract(date_end=fields.Date.today() + timedelta(days=10))
        self.assertEqual(contract.state, 'running')
        contract.date_end = fields.Date.today() - timedelta(days=1)
        self.assertEqual(contract.state, 'expired')

    def test_cron_canh_bao_het_han(self):
        contract = self._create_contract(date_end=fields.Date.today() + timedelta(days=10))
        self.env['nhan_su.hop_dong']._cron_check_contract_expiry()
        activity = self.env['mail.activity'].search([
            ('res_model', '=', 'nhan_su.hop_dong'),
            ('res_id', '=', contract.id),
            ('summary', '=', 'Hợp đồng sắp hết hạn'),
        ])
        self.assertTrue(activity)

    def test_nhan_vien_chi_xem_hop_dong_cua_minh(self):
        contract_own = self._create_contract()
        contract_other = self._create_contract(employee=self.emp_other)
        self.assertEqual(contract_own.with_user(self.user_emp).name, contract_own.name)
        with self.assertRaises(AccessError):
            contract_other.with_user(self.user_emp).read(['name'])

    def test_hr_tao_hop_dong(self):
        contract = self.env['nhan_su.hop_dong'].with_user(self.user_hr).create({
            'nhan_vien_id': self.emp.id,
            'loai_hop_dong': 'thu_viec',
            'date_start': fields.Date.today(),
            'luong_co_ban': 5000000,
        })
        self.assertTrue(contract.id)
