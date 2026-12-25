from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestRoleGroups(TransactionCase):
    ROLE_XMLIDS = [
        'ttdn_security.group_role_clerk',
        'ttdn_security.group_role_hr',
        'ttdn_security.group_role_payroll',
        'ttdn_security.group_role_sales',
        'ttdn_security.group_role_manager',
        'ttdn_security.group_role_director',
        'ttdn_security.group_role_auditor',
    ]

    def test_role_groups_exist_and_imply_internal_user(self):
        internal = self.env.ref('base.group_user')
        for xid in self.ROLE_XMLIDS:
            group = self.env.ref(xid)
            self.assertTrue(group, f'Thiếu nhóm quyền {xid}')
            self.assertIn(internal, group.implied_ids, f'{xid} phải kế thừa base.group_user')

    def test_audit_log_access(self):
        log = self.env['ttdn.audit.log'].sudo().create({
            'user_id': self.env.user.id,
            'action': 'login',
            'model_name': 'res.users',
            'res_name': 'test',
        })
        Users = self.env['res.users'].with_context(no_reset_password=True)
        auditor = Users.create({
            'name': 'Auditor Log Tester',
            'login': 'auditor_log_test',
            'group_ids': [(6, 0, [self.env.ref('ttdn_security.group_role_auditor').id])],
        })
        employee = Users.create({
            'name': 'Employee Log Tester',
            'login': 'emp_log_test',
            'group_ids': [(6, 0, [self.env.ref('base.group_user').id])],
        })

        # Kiểm toán được đọc, nhân viên thường không được đọc
        self.assertEqual(log.with_user(auditor).action, 'login')
        with self.assertRaises(AccessError):
            log.with_user(employee).read(['action'])

        # Nhật ký chỉ được ghi thêm (append-only), không ai được sửa/xóa
        with self.assertRaises(AccessError):
            log.with_user(auditor).write({'note': 'sửa trộm'})
        with self.assertRaises(AccessError):
            log.with_user(auditor).unlink()
