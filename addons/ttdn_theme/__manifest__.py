# -*- coding: utf-8 -*-
{
    'name': 'TTDN Theme - Giao diện TTDN ERP',
    'version': '1.0',
    'category': 'Themes/Backend',
    'summary': 'Giao diện TTDN ERP cho Odoo 20: dashboard, chế độ tối, trang đăng nhập, menu tiếng Việt',
    'description': """
        Giao diện thương hiệu TTDN ERP:
        - Bảng màu navy/blue/green (variant A), font Be Vietnam Pro + Noto Sans
        - Dashboard tổng quan và dashboard Nhân sự / Khách hàng / Văn bản (OWL)
        - Chế độ tối (dark mode) theo tông xám Chrome
        - Trang đăng nhập thương hiệu
        - Sắp xếp lại menu tiếng Việt
    """,
    'author': 'FIT-DNU',
    'license': 'LGPL-3',
    'depends': [
        'web',
        'mail',
        'calendar',
        'hr',
        'hr_attendance',
        'hr_recruitment',
        'hr_holidays',
        'utm',
        'muk_web_theme',
        'muk_web_appsbar',
        'muk_web_colors',
        'nhan_su',
        'quan_ly_khach_hang',
        'quan_ly_van_ban',
        'ttdn_security',
    ],
    'data': [
        'security/ir.access.csv',
        'data/actions.xml',
        'data/menus.xml',
        'views/login_templates.xml',
        'views/layout_templates.xml',
        'views/chatbot_log_views.xml',
    ],
    'assets': {
        'web._assets_primary_variables': [
            (
                'after',
                'web/static/src/scss/primary_variables.scss',
                'ttdn_theme/static/src/scss/primary_variables.scss',
            ),
        ],
        'web.assets_backend': [
            'ttdn_theme/static/src/scss/backend.scss',
            'ttdn_theme/static/src/scss/dashboard.scss',
            'ttdn_theme/static/src/scss/chatbot.scss',
            'ttdn_theme/static/src/js/**/*.js',
            'ttdn_theme/static/src/xml/**/*.xml',
        ],
        'web.assets_web_dark': [
            (
                'before',
                'web/static/src/scss/primary_variables.scss',
                'ttdn_theme/static/src/scss/dark_seed.scss',
            ),
            'ttdn_theme/static/src/scss/backend_dark.scss',
        ],
        'web.assets_frontend': [
            'ttdn_theme/static/src/scss/login.scss',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
