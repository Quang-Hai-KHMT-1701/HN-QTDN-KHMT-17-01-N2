# -*- coding: utf-8 -*-
{
    'name': 'Quản lý khách hàng',
    'version': '1.0',
    'category': 'CRM',
    'summary': 'Quản lý hồ sơ khách hàng, báo giá, hợp đồng, giao dịch, chăm sóc khách hàng',
    'description': 'Module quản lý khách hàng cho doanh nghiệp IoT',
    'license': 'LGPL-3',
    'author': 'Your Company',
    'website': 'http://yourcompany.com',
    'depends': ['base', 'hr', 'ttdn_security'],
    'data': [
        'security/ir.access.csv',
        'data/sequence.xml',
        'data/cron.xml',
        'views/customer.xml',
        'views/quotation.xml',
        'views/contract.xml',
        'views/customer_interaction.xml',
        'views/appointment.xml',
        'views/product.xml',
        'views/dashboard.xml',  # Dashboard action
        'views/menu.xml',       # Menu
        'views/lead.xml',
        'views/ticket.xml',
        'views/hoa_don.xml',
        'views/crm_extensions.xml',
        'report/quotation_report.xml',
    ],
    # Dashboard CRM được vẽ lại bằng OWL trong module ttdn_theme (Odoo 20).
    'installable': True,
    'application': True,
}