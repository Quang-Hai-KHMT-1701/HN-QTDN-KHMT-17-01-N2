# -*- coding: utf-8 -*-
{
    'name': "Quản Lý Nhân Sự",
    'summary': """
        Quản lý các thông tin liên quan đến nhân sự
    """,
    'author': "My Company",
    'website': "http://www.yourcompany.com",
    'category': 'Human Resources',
    'version': '0.1',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'ttdn_security', 'quan_ly_van_ban', 'quan_ly_khach_hang'],
    'data': [
        'security/security.xml',
        'security/ir.access.csv',
        'data/sequence.xml',
        'data/cron.xml',
        'views/don_vi.xml',
        'views/chuc_vu.xml',
        'views/nhan_vien.xml',
        'views/lich_su_cong_tac.xml',
        'views/chung_chi_bang_cap.xml',
        'views/danh_sach_chung_chi_bang_cap.xml',
        'views/ho_so_dien_tu.xml',
        'views/iot_project_assignment.xml',
        'views/hop_dong.xml',
        'views/dashboard.xml',  # Dashboard action
        'views/menu.xml',       # Menu
        'views/hr_extensions.xml',
        'views/bang_luong.xml',
        'views/danh_gia.xml',
        'views/self_service.xml',
        'views/nguoi_phu_thuoc.xml',
        'report/phieu_luong_report.xml',
    ],
    # Dashboard Nhân sự được vẽ lại bằng OWL trong module ttdn_theme (Odoo 20).
    'installable': True,
    'application': True,
}