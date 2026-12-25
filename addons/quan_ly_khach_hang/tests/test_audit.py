from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAuditLog(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env['qlkh.customer'].create({
            'name': 'KH Audit',
            'customer_type': 'ca_nhan',
        })

    def _logs(self, customer, action):
        return self.env['ttdn.audit.log'].search([
            ('model_name', '=', 'qlkh.customer'),
            ('res_id', '=', customer.id),
            ('action', '=', action),
        ])

    def test_create_is_logged(self):
        self.assertTrue(self._logs(self.customer, 'create'))

    def test_write_is_logged_with_values(self):
        self.customer.write({'name': 'KH Audit 2'})
        logs = self._logs(self.customer, 'write').filtered(lambda log: log.field_name == 'name')
        self.assertTrue(logs)
        last = logs.sorted('id')[-1]
        self.assertEqual(last.old_value, 'KH Audit')
        self.assertEqual(last.new_value, 'KH Audit 2')
        self.assertEqual(last.user_id, self.env.user)

    def test_unlink_is_logged(self):
        customer = self.env['qlkh.customer'].create({
            'name': 'KH Audit 3',
            'customer_type': 'ca_nhan',
        })
        customer_id = customer.id
        customer.unlink()
        logs = self.env['ttdn.audit.log'].search([
            ('model_name', '=', 'qlkh.customer'),
            ('res_id', '=', customer_id),
            ('action', '=', 'unlink'),
        ])
        self.assertTrue(logs)
