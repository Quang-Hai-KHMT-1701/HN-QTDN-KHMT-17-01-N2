from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestVanBanAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.user_clerk = Users.create({
            'name': 'Văn thư Tester',
            'login': 'clerk_access_test',
            'email': 'clerk_access_test@example.com',
            'group_ids': [(6, 0, [cls.env.ref('ttdn_security.group_role_clerk').id])],
        })
        cls.user_emp = Users.create({
            'name': 'Employee VB Tester',
            'login': 'emp_vb_access_test',
            'email': 'emp_vb_access_test@example.com',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.emp = cls.env['hr.employee'].create({
            'name': 'NV Văn bản',
            'user_id': cls.user_emp.id,
        })
        cls.doc_own = cls.env['van_ban.document'].create({
            'name': 'VB của tôi',
            'nhan_vien_id': cls.emp.id,
        })
        cls.doc_other = cls.env['van_ban.document'].create({
            'name': 'VB người khác',
        })

    def test_clerk_reads_all_documents(self):
        self.assertEqual(self.doc_other.with_user(self.user_clerk).name, 'VB người khác')

    def test_employee_reads_own_document(self):
        self.assertEqual(self.doc_own.with_user(self.user_emp).name, 'VB của tôi')

    def test_employee_cannot_read_other_document(self):
        with self.assertRaises(AccessError):
            self.doc_other.with_user(self.user_emp).read(['name'])

    def test_employee_cannot_delete_document(self):
        with self.assertRaises(AccessError):
            self.doc_own.with_user(self.user_emp).unlink()

    def test_employee_cannot_read_secret_document(self):
        self.doc_own.write({'do_mat': 'mat'})
        with self.assertRaises(AccessError):
            self.doc_own.with_user(self.user_emp).read(['name'])
        # Văn thư vẫn đọc được văn bản mật
        self.assertEqual(self.doc_own.with_user(self.user_clerk).name, 'VB của tôi')
