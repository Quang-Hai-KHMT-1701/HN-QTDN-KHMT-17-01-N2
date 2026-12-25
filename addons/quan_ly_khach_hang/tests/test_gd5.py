from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestLead(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.sales_user = Users.create({
            'name': 'Sales Lead Tester',
            'login': 'sales_lead_test',
            'group_ids': [(6, 0, [cls.env.ref('ttdn_security.group_role_sales').id])],
        })
        cls.sales_emp = cls.env['hr.employee'].create({
            'name': 'Sales Lead Employee',
            'user_id': cls.sales_user.id,
        })

    def test_tao_lead_tu_web(self):
        lead = self.env['qlkh.lead']._create_from_web({
            'contact_name': 'Anh A',
            'email': 'a@example.com',
            'message': 'Cần tư vấn giải pháp',
        })
        self.assertEqual(lead.nguon, 'web')
        self.assertEqual(lead.email, 'a@example.com')

    def test_chuyen_thanh_khach_hang(self):
        lead = self.env['qlkh.lead'].create({
            'name': 'Lead A',
            'company_name': 'Công ty Lead A',
            'email': 'leada@example.com',
        })
        lead.action_convert_customer()
        self.assertTrue(lead.customer_id)
        self.assertEqual(lead.customer_id.name, 'Công ty Lead A')

    def test_thang_thua(self):
        lead = self.env['qlkh.lead'].create({'name': 'Lead B'})
        lead.action_mark_won()
        self.assertEqual(lead.stage, 'thang')
        self.assertEqual(lead.xac_suat, 100)

        lead_2 = self.env['qlkh.lead'].create({'name': 'Lead C'})
        with self.assertRaises(UserError):
            lead_2.action_mark_lost()
        lead_2.ly_do_thua = 'Giá cao'
        lead_2.action_mark_lost()
        self.assertEqual(lead_2.stage, 'thua')

    def test_cron_lead_khong_cham_soc(self):
        lead = self.env['qlkh.lead'].create({
            'name': 'Lead cũ',
            'nhan_vien_phu_trach_id': self.sales_emp.id,
            'last_activity_date': fields.Datetime.now() - timedelta(days=10),
        })
        self.env['qlkh.lead']._cron_followup_stale_leads()
        activity = self.env['mail.activity'].search([
            ('res_model', '=', 'qlkh.lead'),
            ('res_id', '=', lead.id),
        ])
        self.assertTrue(activity)


@tagged('post_install', '-at_install')
class TestTicket(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env['qlkh.customer'].create({
            'name': 'KH Ticket',
            'customer_type': 'ca_nhan',
        })

    def test_sla_theo_uu_tien(self):
        ticket = self.env['qlkh.ticket'].create({
            'name': 'Ticket gấp',
            'customer_id': self.customer.id,
            'uu_tien': 'cao',
        })
        self.assertTrue(ticket.date_deadline)
        delta = ticket.date_deadline - fields.Datetime.now()
        self.assertGreater(delta, timedelta(hours=23))
        self.assertLessEqual(delta, timedelta(days=1))

    def test_qua_han_va_dong(self):
        ticket = self.env['qlkh.ticket'].create({
            'name': 'Ticket quá hạn',
            'customer_id': self.customer.id,
        })
        ticket.date_deadline = fields.Datetime.now() - timedelta(hours=1)
        self.assertTrue(ticket.is_overdue)
        ticket.action_close()
        self.assertFalse(ticket.is_overdue)


@tagged('post_install', '-at_install')
class TestHoaDon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.sales_user = Users.create({
            'name': 'Sales Invoice Tester',
            'login': 'sales_invoice_test',
            'group_ids': [(6, 0, [cls.env.ref('ttdn_security.group_role_sales').id])],
        })
        cls.sales_emp = cls.env['hr.employee'].create({
            'name': 'Sales Invoice Employee',
            'user_id': cls.sales_user.id,
        })
        cls.customer = cls.env['qlkh.customer'].create({
            'name': 'KH Hóa đơn',
            'customer_type': 'ca_nhan',
            'nhan_vien_phu_trach_id': cls.sales_emp.id,
        })

    def test_hoa_don_thanh_toan(self):
        invoice = self.env['qlkh.hoa_don'].create({
            'customer_id': self.customer.id,
            'so_tien': 1_000_000,
        })
        self.assertTrue(invoice.name)
        invoice.action_send()
        self.assertEqual(invoice.state, 'da_gui')
        invoice.action_pay()
        self.assertEqual(invoice.state, 'da_thanh_toan')
        self.assertEqual(invoice.con_lai, 0)

    def test_cron_nhac_hoa_don_qua_han(self):
        invoice = self.env['qlkh.hoa_don'].create({
            'customer_id': self.customer.id,
            'so_tien': 500_000,
            'ngay_den_han': fields.Date.today() - timedelta(days=1),
        })
        invoice.action_send()
        self.env['qlkh.hoa_don']._cron_remind_overdue()
        activity = self.env['mail.activity'].search([
            ('res_model', '=', 'qlkh.hoa_don'),
            ('res_id', '=', invoice.id),
        ])
        self.assertTrue(activity)


@tagged('post_install', '-at_install')
class TestQuotationApproval(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env['qlkh.customer'].create({
            'name': 'KH Báo giá',
            'customer_type': 'ca_nhan',
            'email': 'quote@example.com',
        })

    def _create_quotation(self):
        return self.env['qlkh.quotation'].create({'customer_id': self.customer.id})

    def test_duyet_bao_gia(self):
        quotation = self._create_quotation()
        quotation.action_send_approval()
        self.assertEqual(quotation.approval_state, 'cho_duyet')
        with self.assertRaises(UserError):
            quotation.action_send_quotation()
        quotation.action_approve_quotation()
        self.assertEqual(quotation.approval_state, 'da_duyet')

    def test_phien_ban_bao_gia(self):
        quotation = self._create_quotation()
        self.assertEqual(quotation.revision, 1)
        quotation.action_new_revision()
        self.assertEqual(quotation.revision, 2)

    def test_tao_hop_dong_tu_bao_gia(self):
        quotation = self._create_quotation()
        action = quotation.action_tao_hop_dong()
        contract = self.env['qlkh.contract'].browse(action['res_id'])
        self.assertEqual(contract.quotation_id, quotation)
        with self.assertRaises(UserError):
            quotation.action_tao_hop_dong()

    def test_gui_bao_gia(self):
        quotation = self._create_quotation()
        quotation.action_send_quotation()
        self.assertEqual(quotation.status, 'da_gui')

    def test_chiet_khau_cao_can_duyet(self):
        quotation = self._create_quotation()
        quotation.chiet_khau_phan_tram = 15
        with self.assertRaises(UserError):
            quotation.action_send_quotation()
        quotation.action_send_approval()
        quotation.action_approve_quotation()
        quotation.action_send_quotation()
        self.assertEqual(quotation.status, 'da_gui')

    def test_bao_gia_report(self):
        quotation = self._create_quotation()
        html, _report_type = self.env['ir.actions.report']._render_qweb_html(
            'quan_ly_khach_hang.report_quotation', quotation.ids,
        )
        content = html.decode() if isinstance(html, bytes) else html
        self.assertIn('BÁO GIÁ', content)

    def test_thanh_ly_hop_dong(self):
        contract = self.env['qlkh.contract'].create({
            'name': 'HĐ-THANH-LY-1',
            'customer_id': self.customer.id,
            'date_start': fields.Date.today(),
            'date_end': fields.Date.today() + timedelta(days=365),
        })
        contract.action_liquidate()
        self.assertTrue(contract.is_liquidated)
        self.assertTrue(contract.ngay_thanh_ly)
