import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class VanBanLienThong(models.Model):
    _name = 'van_ban.lien_thong'
    _description = 'Nhật ký liên thông văn bản (demo)'
    _order = 'create_date desc, id desc'

    document_id = fields.Many2one('van_ban.document', string='Văn bản', ondelete='set null')
    direction = fields.Selection([
        ('send', 'Gửi đi'),
        ('receive', 'Nhận về'),
    ], string='Chiều', required=True, default='send')
    partner = fields.Char('Đơn vị liên thông')
    endpoint = fields.Char('Endpoint')
    payload = fields.Text('Dữ liệu')
    state = fields.Selection([
        ('success', 'Thành công'),
        ('failed', 'Thất bại'),
    ], string='Kết quả', default='success')
    error = fields.Text('Lỗi')

    @api.model
    def _receive(self, payload):
        """Xử lý văn bản nhận từ đơn vị bên ngoài (được controller gọi)."""
        payload = payload or {}
        ten = payload.get('ten_van_ban') or payload.get('name') or 'Văn bản liên thông'
        so_hieu = payload.get('so_hieu') or payload.get('so_ky_hieu') or ''
        partner = payload.get('noi_gui') or payload.get('partner') or 'Đơn vị liên thông'

        document = self.env['van_ban.document'].sudo().create({
            'name': ten,
            'so_ky_hieu': so_hieu or False,
            'trich_yeu': payload.get('trich_yeu') or False,
            'noi_nhan': payload.get('noi_nhan') or False,
            'nguoi_ky': payload.get('nguoi_ky') or False,
            'do_mat': 'thuong',
        })
        self.env['van_ban_den'].sudo().create({
            'document_id': document.id,
            'so_van_ban_den': payload.get('so_van_ban_den') or f'LT-{document.id}',
            'ten_van_ban': ten,
            'so_hieu_van_ban': so_hieu or 'LT',
            'noi_gui_den': partner,
            'ngay_den': fields.Date.today(),
            'trich_yeu': payload.get('trich_yeu') or False,
        })
        return self.sudo().create({
            'document_id': document.id,
            'direction': 'receive',
            'partner': partner,
            'payload': str(payload),
            'state': 'success',
        })
