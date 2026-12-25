import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class LienThongController(http.Controller):
    @http.route('/lien_thong/demo/receive', type='http', auth='public', methods=['POST'], csrf=False)
    def receive_document(self, **kwargs):
        """Endpoint demo nhận văn bản liên thông từ hệ thống bên ngoài."""
        try:
            payload = request.get_json_data() or {}
        except Exception:
            payload = {}
        log = request.env['van_ban.lien_thong'].sudo()._receive(payload)
        return request.make_json_response({
            'status': 'ok',
            'log_id': log.id,
            'document_id': log.document_id.id,
        })
