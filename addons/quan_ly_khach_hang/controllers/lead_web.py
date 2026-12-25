from odoo import http
from odoo.http import request


class LeadWebController(http.Controller):
    @http.route('/khach-hang/lead', type='http', auth='public', methods=['POST'], csrf=False)
    def create_lead(self, **kwargs):
        """Nhận lead từ form website (demo)."""
        try:
            payload = request.get_json_data() or {}
        except Exception:
            payload = {}
        lead = request.env['qlkh.lead'].sudo()._create_from_web(payload)
        return request.make_json_response({
            'status': 'ok',
            'lead_id': lead.id,
        })
