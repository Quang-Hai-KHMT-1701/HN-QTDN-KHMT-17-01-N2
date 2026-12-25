from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestNhanSuAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.user_hr = Users.create({
            'name': 'HR Access Tester',
            'login': 'hr_access_test',
            'email': 'hr_access_test@example.com',
            'group_ids': [(6, 0, [cls.env.ref('ttdn_security.group_role_hr').id])],
        })
        cls.user_emp = Users.create({
            'name': 'Employee Access Tester',
            'login': 'emp_access_test',
            'email': 'emp_access_test@example.com',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.emp_own = cls.env['hr.employee'].create({
            'name': 'Nhân viên A',
            'user_id': cls.user_emp.id,
        })
        cls.emp_other = cls.env['hr.employee'].create({
            'name': 'Nhân viên B',
        })

    def test_hr_can_write_employee(self):
        self.emp_other.with_user(self.user_hr).write({'name': 'Nhân viên B (HR sửa)'})
        self.assertEqual(self.emp_other.name, 'Nhân viên B (HR sửa)')

    def test_employee_reads_own_record(self):
        self.assertEqual(self.emp_own.with_user(self.user_emp).name, 'Nhân viên A')

    def test_employee_cannot_read_colleague(self):
        with self.assertRaises(AccessError):
            self.emp_other.with_user(self.user_emp).read(['name'])

    def test_employee_cannot_write_employee(self):
        with self.assertRaises(AccessError):
            self.emp_own.with_user(self.user_emp).write({'name': 'Đổi trộm'})

    def test_kpi_fields_are_protected(self):
        with self.assertRaises(AccessError):
            self.emp_own.with_user(self.user_emp).read(['diem_kpi'])
        self.emp_own.with_user(self.user_hr).read(['diem_kpi'])
