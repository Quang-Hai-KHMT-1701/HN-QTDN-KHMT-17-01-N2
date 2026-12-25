from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestLienThong(TransactionCase):
    def test_receive_tao_van_ban(self):
        log = self.env['van_ban.lien_thong']._receive({
            'ten_van_ban': 'Văn bản từ Sở KHCN',
            'so_hieu': 'LT-88/CV',
            'noi_gui': 'Sở KHCN',
            'trich_yeu': 'Về việc phối hợp',
        })
        self.assertEqual(log.direction, 'receive')
        self.assertEqual(log.state, 'success')
        self.assertTrue(log.document_id)
        self.assertEqual(log.document_id.name, 'Văn bản từ Sở KHCN')
        self.assertTrue(self.env['van_ban_den'].search([('document_id', '=', log.document_id.id)]))

    def test_send_thanh_cong(self):
        doc = self.env['van_ban.document'].create({'name': 'VB gửi liên thông'})
        with patch('odoo.addons.quan_ly_van_ban.models.van_ban.requests.post') as post:
            post.return_value.raise_for_status.return_value = None
            doc.action_send_lien_thong()
            post.assert_called_once()
        log = self.env['van_ban.lien_thong'].search([
            ('document_id', '=', doc.id), ('direction', '=', 'send'),
        ], limit=1)
        self.assertEqual(log.state, 'success')

    def test_send_that_bai_ghi_log(self):
        doc = self.env['van_ban.document'].create({'name': 'VB gửi lỗi'})
        with patch(
            'odoo.addons.quan_ly_van_ban.models.van_ban.requests.post',
            side_effect=Exception('Không kết nối được'),
        ):
            doc.action_send_lien_thong()
        log = self.env['van_ban.lien_thong'].search([
            ('document_id', '=', doc.id), ('direction', '=', 'send'),
        ], limit=1)
        self.assertEqual(log.state, 'failed')
        self.assertIn('Không kết nối được', log.error)
