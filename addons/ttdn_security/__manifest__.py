# -*- coding: utf-8 -*-
{
    'name': 'TTDN Security - Vai trò & phân quyền',
    'version': '1.0',
    'category': 'Hidden',
    'summary': 'Nhóm vai trò dùng chung cho hệ thống ERP TTDN',
    'author': 'FIT-DNU',
    'license': 'LGPL-3',
    'depends': ['base'],
    'data': [
        'security/security.xml',
        'security/ir.access.csv',
        'views/audit_log_views.xml',
    ],
    'installable': True,
    'application': False,
}
