from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDelegation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        manager_group = cls.env.ref('ttdn_security.group_role_manager')
        cls.user_a = Users.create({
            'name': 'User A', 'login': 'deleg_a_test',
            'group_ids': [(6, 0, [manager_group.id])],
        })
        cls.user_b = Users.create({
            'name': 'User B', 'login': 'deleg_b_test',
            'group_ids': [(6, 0, [manager_group.id])],
        })
        cls.emp_a = cls.env['hr.employee'].create({'name': 'User A Emp', 'user_id': cls.user_a.id})
        cls.loai = cls.env['loai_van_ban'].create({'ma_loai_van_ban': 'TB', 'ten_loai_van_ban': 'Thông báo'})

    def _create_doc_with_approval(self):
        doc = self.env['van_ban.document'].create({
            'name': 'VB ủy quyền',
            'loai_van_ban_id': self.loai.id,
        })
        self.env['van_ban.approval'].create({
            'document_id': doc.id,
            'level': 1,
            'approver_id': self.emp_a.id,
            'approver_user_id': self.user_a.id,
        })
        doc.action_submit_approval()
        return doc

    def test_uy_quyen_duyet(self):
        doc = self._create_doc_with_approval()
        self.env['van_ban.delegation'].create({
            'from_user_id': self.user_a.id,
            'to_user_id': self.user_b.id,
            'date_from': fields.Date.today(),
            'date_to': fields.Date.today() + timedelta(days=5),
            'reason': 'Đi công tác',
        })
        doc.with_user(self.user_b).action_approve()
        self.assertEqual(doc.status, 'approved')
        self.assertEqual(doc.approval_ids.delegate_user_id, self.user_b)

    def test_uy_quyen_het_han_khong_duyet_duoc(self):
        doc = self._create_doc_with_approval()
        self.env['van_ban.delegation'].create({
            'from_user_id': self.user_a.id,
            'to_user_id': self.user_b.id,
            'date_from': fields.Date.today() - timedelta(days=10),
            'date_to': fields.Date.today() - timedelta(days=1),
        })
        with self.assertRaises(UserError):
            doc.with_user(self.user_b).action_approve()
