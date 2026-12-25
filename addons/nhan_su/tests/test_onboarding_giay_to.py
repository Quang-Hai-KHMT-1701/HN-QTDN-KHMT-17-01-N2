from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestOnboarding(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.user_emp = Users.create({
            'name': 'Emp Onboarding', 'login': 'emp_onboarding_test',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.emp = cls.env['hr.employee'].create({'name': 'NV Onboarding', 'user_id': cls.user_emp.id})

    def test_quy_trinh_hoi_nhap(self):
        onboarding = self.env['nhan_su.onboarding'].create({
            'nhan_vien_id': self.emp.id, 'loai': 'vao',
        })
        onboarding.action_start()
        self.assertEqual(onboarding.state, 'in_progress')
        self.assertEqual(len(onboarding.task_ids), 6)
        with self.assertRaises(UserError):
            onboarding.action_done()
        onboarding.task_ids.write({'done': True})
        onboarding.action_done()
        self.assertEqual(onboarding.state, 'done')
        self.assertEqual(onboarding.progress, 100.0)

    def test_nhan_vien_chi_xem_cua_minh(self):
        own = self.env['nhan_su.onboarding'].create({'nhan_vien_id': self.emp.id})
        other_emp = self.env['hr.employee'].create({'name': 'NV khác'})
        other = self.env['nhan_su.onboarding'].create({'nhan_vien_id': other_emp.id})
        self.assertEqual(own.with_user(self.user_emp).name, own.name)
        with self.assertRaises(AccessError):
            other.with_user(self.user_emp).read(['name'])


@tagged('post_install', '-at_install')
class TestGiayTo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.emp = cls.env['hr.employee'].create({'name': 'NV Giấy tờ'})

    def test_trang_thai_giay_to(self):
        record = self.env['nhan_su.giay_to'].create({
            'nhan_vien_id': self.emp.id,
            'loai': 'giay_phep_lao_dong',
            'ngay_het_han': fields.Date.today() + timedelta(days=10),
        })
        self.assertEqual(record.state, 'expiring')
        record.ngay_het_han = fields.Date.today() - timedelta(days=1)
        self.assertEqual(record.state, 'expired')
        record.ngay_het_han = fields.Date.today() + timedelta(days=300)
        self.assertEqual(record.state, 'valid')

    def test_cron_canh_bao_giay_to(self):
        record = self.env['nhan_su.giay_to'].create({
            'nhan_vien_id': self.emp.id,
            'loai': 'kham_suc_khoe',
            'ngay_het_han': fields.Date.today() + timedelta(days=10),
        })
        self.env['nhan_su.giay_to']._cron_check_expiry()
        activity = self.env['mail.activity'].search([
            ('res_model', '=', 'nhan_su.giay_to'),
            ('res_id', '=', record.id),
        ])
        self.assertTrue(activity)
