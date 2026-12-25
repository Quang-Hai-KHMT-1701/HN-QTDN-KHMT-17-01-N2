from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestKhachHangAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        sales_group = cls.env.ref('ttdn_security.group_role_sales')
        auditor_group = cls.env.ref('ttdn_security.group_role_auditor')
        cls.user_sales = Users.create({
            'name': 'Sales A',
            'login': 'sales_a_access_test',
            'email': 'sales_a_access_test@example.com',
            'group_ids': [(6, 0, [sales_group.id])],
        })
        cls.user_sales_other = Users.create({
            'name': 'Sales B',
            'login': 'sales_b_access_test',
            'email': 'sales_b_access_test@example.com',
            'group_ids': [(6, 0, [sales_group.id])],
        })
        cls.user_auditor = Users.create({
            'name': 'Auditor Tester',
            'login': 'auditor_access_test',
            'email': 'auditor_access_test@example.com',
            'group_ids': [(6, 0, [auditor_group.id])],
        })
        cls.user_emp = Users.create({
            'name': 'Employee KH Tester',
            'login': 'emp_kh_access_test',
            'email': 'emp_kh_access_test@example.com',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.emp_sales = cls.env['hr.employee'].create({
            'name': 'Sales A Employee',
            'user_id': cls.user_sales.id,
        })
        cls.emp_sales_other = cls.env['hr.employee'].create({
            'name': 'Sales B Employee',
            'user_id': cls.user_sales_other.id,
        })
        cls.cust_mine = cls.env['qlkh.customer'].create({
            'name': 'KH của A',
            'customer_type': 'ca_nhan',
            'nhan_vien_phu_trach_id': cls.emp_sales.id,
        })
        cls.cust_other = cls.env['qlkh.customer'].create({
            'name': 'KH của B',
            'customer_type': 'ca_nhan',
            'nhan_vien_phu_trach_id': cls.emp_sales_other.id,
        })

    def test_sales_reads_own_customer(self):
        self.assertEqual(self.cust_mine.with_user(self.user_sales).name, 'KH của A')

    def test_sales_cannot_read_other_sales_customer(self):
        with self.assertRaises(AccessError):
            self.cust_other.with_user(self.user_sales).read(['name'])

    def test_auditor_cannot_write(self):
        with self.assertRaises(AccessError):
            self.cust_mine.with_user(self.user_auditor).write({'name': 'Đổi trộm'})

    def test_plain_employee_cannot_create_customer(self):
        with self.assertRaises(AccessError):
            self.env['qlkh.customer'].with_user(self.user_emp).create({
                'name': 'KH mới',
                'customer_type': 'ca_nhan',
            })
