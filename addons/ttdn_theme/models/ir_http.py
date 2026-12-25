from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    """Bật chế độ tối theo cookie ``color_scheme`` (Odoo Community mặc định luôn sáng)."""

    _inherit = 'ir.http'

    def color_scheme(self):
        if request:
            scheme = request.cookies.get('color_scheme')
            if scheme in ('light', 'dark'):
                return scheme
        return super().color_scheme()
