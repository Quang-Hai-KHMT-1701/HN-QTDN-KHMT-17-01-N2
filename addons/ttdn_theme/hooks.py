# -*- coding: utf-8 -*-
import base64
import logging

from odoo import SUPERUSER_ID
from odoo.tools import file_open

_logger = logging.getLogger(__name__)

DEFAULT_COMPANY_NAMES = {'My Company', 'YourCompany', 'My Company (San Francisco)'}
FAVICON = 'ttdn_theme/static/description/icons/overview.png'


def post_init_hook(env):
    """Kích hoạt tiếng Việt và gắn thương hiệu TTDN cho công ty/người dùng admin."""
    _activate_vietnamese(env)
    _brand_company(env)


def _activate_vietnamese(env):
    try:
        lang = env['res.lang'].with_context(active_test=False).search(
            [('code', '=', 'vi_VN')], limit=1
        )
        if lang and not lang.active:
            wizard = env['base.language.install'].create({
                'lang_ids': [(6, 0, lang.ids)],
                'overwrite': False,
            })
            wizard.lang_install()
            _logger.info('TTDN: đã kích hoạt tiếng Việt (vi_VN)')
        admin = env.ref('base.user_admin', raise_if_not_found=False)
        if not admin:
            admin = env['res.users'].browse(SUPERUSER_ID)
        if admin.partner_id and admin.partner_id.lang != 'vi_VN':
            admin.partner_id.lang = 'vi_VN'
    except Exception as error:  # pragma: no cover - không chặn cài đặt
        _logger.warning('TTDN: không kích hoạt được tiếng Việt: %s', error)


def _brand_company(env):
    try:
        company = env.company
        values = {}
        if company.name in DEFAULT_COMPANY_NAMES:
            values['name'] = 'Trường Đại học Đại Nam'
        with file_open(FAVICON, 'rb') as icon:
            icon_data = base64.b64encode(icon.read())
        if 'favicon' in company._fields and not company.favicon:
            values['favicon'] = icon_data
        if 'logo' in company._fields and not company.logo:
            values['logo'] = icon_data
        if values:
            company.write(values)
    except Exception as error:  # pragma: no cover
        _logger.warning('TTDN: không cập nhật được thông tin công ty: %s', error)
