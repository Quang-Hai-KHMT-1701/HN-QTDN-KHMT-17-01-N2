from datetime import date, timedelta
import io

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tools import BinaryBytes


@tagged('post_install', '-at_install')
class TestVanBanWorkflow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        manager_group = cls.env.ref('ttdn_security.group_role_manager')
        cls.user_approver_1 = Users.create({
            'name': 'Approver 1', 'login': 'approver_1_test',
            'group_ids': [(6, 0, [manager_group.id])],
        })
        cls.user_approver_2 = Users.create({
            'name': 'Approver 2', 'login': 'approver_2_test',
            'group_ids': [(6, 0, [manager_group.id])],
        })
        cls.user_emp = Users.create({
            'name': 'Emp Workflow', 'login': 'emp_workflow_test',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.emp_1 = cls.env['hr.employee'].create({'name': 'Approver 1', 'user_id': cls.user_approver_1.id})
        cls.emp_2 = cls.env['hr.employee'].create({'name': 'Approver 2', 'user_id': cls.user_approver_2.id})
        cls.emp_user = cls.env['hr.employee'].create({'name': 'Emp Workflow', 'user_id': cls.user_emp.id})
        cls.loai = cls.env['loai_van_ban'].create({'ma_loai_van_ban': 'QĐ', 'ten_loai_van_ban': 'Quyết định'})

    def _create_doc(self, name):
        return self.env['van_ban.document'].create({
            'name': name,
            'loai_van_ban_id': self.loai.id,
            'nhan_vien_id': self.emp_user.id,
        })

    def _add_approval_lines(self, doc, levels):
        self.env['van_ban.approval'].create([
            {
                'document_id': doc.id,
                'level': level,
                'approver_id': emp.id,
                'approver_user_id': emp.user_id.id,
            }
            for level, emp in levels
        ])

    def test_so_ky_hieu_tu_dong(self):
        doc1 = self._create_doc('VB số 1')
        doc2 = self._create_doc('VB số 2')
        self.assertTrue(doc1.so_ky_hieu.endswith('/QĐ'))
        self.assertNotEqual(doc1.so_ky_hieu, doc2.so_ky_hieu)
        self.assertGreater(doc2.so_van_ban, doc1.so_van_ban)

    def test_phe_duyet_tuan_tu(self):
        doc = self._create_doc('VB duyệt tuần tự')
        self._add_approval_lines(doc, [(1, self.emp_1), (2, self.emp_2)])
        doc.action_submit_approval()
        self.assertEqual(doc.status, 'to_approve')
        self.assertEqual(doc._get_current_level(), 1)

        doc.with_user(self.user_approver_1).action_approve()
        self.assertEqual(doc.status, 'to_approve')
        self.assertEqual(doc._get_current_level(), 2)

        doc.with_user(self.user_approver_2).action_approve()
        self.assertEqual(doc.status, 'approved')
        self.assertTrue(doc.is_locked)

    def test_phe_duyet_song_song(self):
        doc = self._create_doc('VB duyệt song song')
        self._add_approval_lines(doc, [(1, self.emp_1), (1, self.emp_2)])
        doc.action_submit_approval()
        doc.with_user(self.user_approver_1).action_approve()
        self.assertEqual(doc.status, 'to_approve', 'Còn 1 người cùng cấp chưa duyệt')
        doc.with_user(self.user_approver_2).action_approve()
        self.assertEqual(doc.status, 'approved')

    def test_tu_choi(self):
        doc = self._create_doc('VB bị từ chối')
        self._add_approval_lines(doc, [(1, self.emp_1)])
        doc.action_submit_approval()
        doc.with_user(self.user_approver_1).action_reject()
        self.assertEqual(doc.status, 'draft')
        self.assertEqual(doc.approval_ids.status, 'rejected')

    def test_nguoi_khong_phai_approver_khong_duyet_duoc(self):
        doc = self._create_doc('VB không phải approver')
        self._add_approval_lines(doc, [(1, self.emp_1)])
        doc.action_submit_approval()
        with self.assertRaises(UserError):
            doc.with_user(self.user_approver_2).action_approve()

    def test_phat_hanh(self):
        doc = self._create_doc('VB phát hành')
        self._add_approval_lines(doc, [(1, self.emp_1)])
        doc.action_submit_approval()
        doc.with_user(self.user_approver_1).action_approve()
        self.assertEqual(doc.status, 'approved')
        doc.with_user(self.user_approver_1).action_publish()
        self.assertEqual(doc.status, 'published')
        self.assertTrue(doc.ngay_ban_hanh)

    def test_cron_nhac_qua_han(self):
        doc = self._create_doc('VB quá hạn')
        routing = doc.routing_ids[:1]
        routing.write({
            'assigned_to': self.emp_1.id,
            'date_deadline': fields.Date.today() - timedelta(days=1),
        })
        self.env['van_ban.routing']._cron_check_overdue_routing()
        activity = self.env['mail.activity'].search([
            ('res_model', '=', 'van_ban.document'),
            ('res_id', '=', doc.id),
            ('user_id', '=', self.user_approver_1.id),
            ('summary', '=', 'Văn bản quá hạn xử lý'),
        ])
        self.assertTrue(activity)

    def test_chuyen_tiep_routing(self):
        doc = self._create_doc('VB chuyển tiếp')
        routing = doc.routing_ids[:1]
        wizard = self.env['van_ban.routing.wizard'].create({
            'routing_id': routing.id,
            'action_type': 'forward',
            'employee_id': self.emp_1.id,
            'note': 'Chuyển cho anh 1 xử lý',
        })
        wizard.action_confirm()
        self.assertEqual(routing.stage, 'done')
        self.assertTrue(doc.routing_ids.filtered(lambda r: r.assigned_to == self.emp_1))

    def test_y_kien_routing(self):
        doc = self._create_doc('VB ý kiến')
        routing = doc.routing_ids[:1]
        wizard = self.env['van_ban.routing.wizard'].create({
            'routing_id': routing.id,
            'action_type': 'opinion',
            'note': 'Đã kiểm tra nội dung',
        })
        wizard.action_confirm()
        self.assertIn('Đã kiểm tra nội dung', routing.note)

    def test_report_so_van_ban_den(self):
        doc = self._create_doc('VB báo cáo')
        den = self.env['van_ban_den'].create({
            'document_id': doc.id,
            'so_van_ban_den': '01',
            'ten_van_ban': 'Công văn test',
            'so_hieu_van_ban': '01/CV',
            'ngay_den': fields.Date.today(),
        })
        html, _report_type = self.env['ir.actions.report']._render_qweb_html(
            'quan_ly_van_ban.report_so_van_ban_den', den.ids
        )
        content = html.decode() if isinstance(html, bytes) else html
        self.assertIn('SỔ ĐĂNG KÝ VĂN BẢN ĐẾN', content)

    def test_trich_metadata_tu_ocr(self):
        doc = self._create_doc('VB metadata')
        meta = doc._extract_metadata_from_text('Số: 123/QĐ-ĐHĐN ngày 21/12/2026')
        self.assertEqual(meta['so_ky_hieu'], '123/QĐ-ĐHĐN')
        self.assertEqual(meta['ngay_ban_hanh'], date(2026, 12, 21))

    def test_cron_ocr_hang_doi(self):
        from unittest.mock import patch
        from odoo.addons.quan_ly_van_ban.models.van_ban import VanBan

        doc = self.env['van_ban.document'].create({
            'name': 'VB OCR nền',
            'file': BinaryBytes(b'fake-image'),
            'file_name': 'scan.png',
            'ocr_status': 'processing',
        })
        doc.so_ky_hieu = False
        with patch.object(VanBan, '_run_ocr', lambda self: 'Số: 7/QĐ-ĐHĐN ngày 02/03/2026'):
            self.env['van_ban.document']._cron_process_ocr_queue()
        self.assertEqual(doc.ocr_status, 'completed')
        self.assertEqual(doc.so_ky_hieu, '7/QĐ-ĐHĐN')
        self.assertEqual(doc.ngay_ban_hanh, date(2026, 3, 2))

    def test_luu_tru_va_khoi_phuc(self):
        doc = self._create_doc('VB lưu trữ')
        doc.write({'status': 'approved'})
        doc.action_archive_document()
        self.assertEqual(doc.status, 'archived')
        doc.action_restore_document()
        self.assertIn(doc.status, ('draft', 'approved'))

    def test_tieu_huy_van_ban(self):
        doc = self._create_doc('VB tiêu hủy')
        doc.write({'status': 'approved'})
        doc.action_archive_document()
        doc.write({'retention_years': '5', 'ngay_ban_hanh': date(2020, 1, 1)})
        wizard = self.env['van_ban.destroy.wizard'].create({
            'document_ids': [(6, 0, doc.ids)],
            'reason': 'Hết thời hạn bảo quản',
            'confirm': True,
        })
        wizard.action_confirm()
        self.assertTrue(doc.is_destroyed)
        self.assertFalse(doc.file)

    def test_khong_tieu_huy_khi_con_han_bao_quan(self):
        doc = self._create_doc('VB còn hạn')
        doc.write({'status': 'approved'})
        doc.action_archive_document()
        doc.write({'retention_years': '20', 'ngay_ban_hanh': date.today()})
        wizard = self.env['van_ban.destroy.wizard'].create({
            'document_ids': [(6, 0, doc.ids)],
            'reason': 'Thử tiêu hủy sớm',
            'confirm': True,
        })
        with self.assertRaises(UserError):
            wizard.action_confirm()
        self.assertFalse(doc.is_destroyed)

    def _make_pdf(self, pages=3):
        from reportlab.pdfgen import canvas
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer)
        for i in range(pages):
            pdf.drawString(100, 750, f'Page {i + 1}')
            pdf.showPage()
        pdf.save()
        return buffer.getvalue()

    def _create_pdf_doc(self, name, pages=3):
        return self.env['van_ban.document'].create({
            'name': name,
            'file': BinaryBytes(self._make_pdf(pages)),
            'file_name': 'nguon.pdf',
        })

    def test_tach_pdf(self):
        doc = self._create_pdf_doc('PDF nguồn', 3)
        self.assertEqual(doc.total_pages, 3)
        wizard = self.env['van_ban.pdf.wizard'].create({
            'operation': 'split',
            'document_id': doc.id,
            'page_from': 2,
            'page_to': 3,
        })
        action = wizard.action_apply()
        new_doc = self.env['van_ban.document'].browse(action['res_id'])
        self.assertEqual(new_doc.total_pages, 2)

    def test_gop_pdf(self):
        doc1 = self._create_pdf_doc('PDF A', 2)
        doc2 = self._create_pdf_doc('PDF B', 3)
        wizard = self.env['van_ban.pdf.wizard'].create({
            'operation': 'merge',
            'document_ids': [(6, 0, (doc1 | doc2).ids)],
        })
        action = wizard.action_apply()
        new_doc = self.env['van_ban.document'].browse(action['res_id'])
        self.assertEqual(new_doc.total_pages, 5)

    def test_xoa_trang_pdf_luu_phien_ban(self):
        doc = self._create_pdf_doc('PDF xóa trang', 3)
        wizard = self.env['van_ban.pdf.wizard'].create({
            'operation': 'delete',
            'document_id': doc.id,
            'page_from': 2,
            'page_to': 2,
        })
        wizard.action_apply()
        self.assertEqual(doc.total_pages, 2)
        self.assertTrue(self.env['van_ban.version'].search([('document_id', '=', doc.id)]))
