# -*- coding: utf-8 -*-
"""Nhân dữ liệu mẫu lên gấp 5 lần (chạy trong `odoo-bin shell`).

Mỗi bản ghi tạo trong savepoint riêng: bản ghi lỗi (vd trùng ràng buộc unique)
bị bỏ qua và thử lại với giá trị ngẫu nhiên khác, không làm hỏng cả khối.

Chạy:
    venv/bin/python odoo-bin.py shell -c odoo-wsl.conf --log-level=error < scripts/seed_scale_data.py
"""
import random
from datetime import datetime, time, timedelta

from odoo import fields

random.seed(20261223)
TODAY = fields.Date.today()

HO = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Vũ', 'Đặng', 'Bùi', 'Đỗ', 'Ngô', 'Dương', 'Lý', 'Trịnh', 'Phan', 'Đinh', 'Mai']
DEM = ['Văn', 'Thị', 'Minh', 'Hồng', 'Quang', 'Thu', 'Đức', 'Ngọc', 'Thanh', 'Hải', 'Mai', 'Tuấn', 'Phương', 'Gia', 'Anh', 'Khánh', 'Bảo', 'Diệu']
TEN = ['An', 'Bình', 'Cường', 'Dũng', 'Hoa', 'Khánh', 'Linh', 'Minh', 'Nam', 'Oanh', 'Phúc', 'Quân', 'Sơn', 'Trang',
       'Tú', 'Vy', 'Hà', 'Hiếu', 'Kiên', 'Lan', 'My', 'Nga', 'Phong', 'Thảo', 'Trung', 'Vân', 'Yến', 'Hằng', 'Long', 'Thắng',
       'Huyền', 'Giang', 'Tâm', 'Khoa', 'Như', 'Thịnh']
AREAS = ['Hà Nội', 'TP. Hồ Chí Minh', 'Đà Nẵng', 'Hải Phòng', 'Bắc Ninh', 'Quảng Ninh', 'Thanh Hóa', 'Nghệ An', 'Huế', 'Cần Thơ']
STREETS = ['Nguyễn Trãi', 'Lê Lợi', 'Trần Duy Hưng', 'Cầu Giấy', 'Kim Mã', 'Tôn Đức Thắng', 'Phạm Văn Đồng', 'Xã Đàn']
COMPANY_BASES = [
    'Công ty CP AIoT Việt Nam', 'Công ty TNHH Phần mềm FPT', 'Ngân hàng TMCP Đại Nam',
    'Công ty CP Hạ tầng số DNU', 'Trường THPT Đại Nam', 'Công ty TNHH Thương mại An Phú',
    'Công ty CP Logistics Hà Nội', 'Bệnh viện Đa khoa Hồng Hà', 'Công ty TNHH Sản xuất Minh Phát',
    'Công ty CP Bất động sản Tây Hồ', 'Công ty TNHH Giáo dục Vinh An', 'Công ty CP Nông nghiệp Xanh',
    'Công ty TNHH Điện tử Sáng Tạo', 'Công ty CP Du lịch Việt', 'Công ty TNHH Dược phẩm Tâm An',
    'Công ty CP Xây dựng Tiến Đạt', 'Công ty TNHH Cơ khí Chính Xác', 'Công ty CP Truyền thông MK',
    'Công ty TNHH Thực phẩm Sạch', 'Công ty CP Vận tải Sông Hồng',
]
INDUSTRIES = ['Công nghệ thông tin', 'Tài chính - Ngân hàng', 'Giáo dục', 'Bán lẻ', 'Sản xuất',
              'Logistics', 'Y tế', 'Bất động sản', 'Nông nghiệp', 'Du lịch']
AGENCIES = ['Bộ Giáo dục và Đào tạo', 'Sở Khoa học và Công nghệ Hà Nội', 'UBND quận Nam Từ Liêm',
            'Trường Đại học Bách khoa Hà Nội', 'Công ty CP AIoT Việt Nam', 'Ngân hàng TMCP Đại Nam',
            'Sở Thông tin và Truyền thông', 'Hội đồng Giáo dục Quốc gia']
SIGNERS = ['Hiệu trưởng', 'Phó Hiệu trưởng', 'Trưởng phòng HCNS', 'Trưởng phòng CNTT', 'Giám đốc']
DOC_TITLES = ['Quyết định thành lập hội đồng KPI', 'Công văn phối hợp đào tạo doanh nghiệp',
              'Thông báo lịch nghỉ lễ cuối năm', 'Báo cáo tình hình nhân sự quý IV',
              'Hợp đồng tư vấn chuyển đổi số', 'Công văn đề nghị cấp giấy phép lao động',
              'Quyết định phê duyệt danh sách sinh viên thực tập', 'Thông báo kế hoạch bảo vệ đồ án tốt nghiệp',
              'Báo cáo tổng kết công tác đào tạo', 'Công văn mời tham dự hội thảo khoa học',
              'Quyết định bổ nhiệm trưởng phòng', 'Thông báo tuyển dụng giảng viên',
              'Biên bản nghiệm thu hệ thống ERP', 'Công văn hướng dẫn thực tập doanh nghiệp',
              'Kế hoạch triển khai chuyển đổi số năm 2027']
DOC_PREFIX = ['QĐ', 'CV', 'TB', 'BC', 'HĐ']
PRODUCTS = ['Hệ thống IoT kho lạnh', 'Phần mềm quản lý văn bản', 'Giải pháp ERP nhân sự',
            'Hệ thống chấm công vân tay', 'Tư vấn chuyển đổi số', 'Camera AI giám sát',
            'Ứng dụng mobile CRM', 'Hệ thống lương tự động']
INTERACTION_CONTENTS = [
    'Gọi điện giới thiệu giải pháp ERP, khách quan tâm gói văn thư.',
    'Gửi email báo giá, khách hẹn phản hồi trong tuần.',
    'Họp trực tiếp tại văn phòng khách hàng, demo phần mềm.',
    'Khách phản hồi cần bổ sung phụ lục hợp đồng.',
    'Chăm sóc sau bán, hỏi thăm tình hình sử dụng hệ thống.',
    'Xác nhận lịch triển khai và danh sách người dùng tham gia.',
]
TICKET_TITLES = ['Không đăng nhập được', 'Lỗi in văn bản', 'Cần hỗ trợ cấu hình email',
                 'Phản hồi chậm', 'Yêu cầu thêm người dùng', 'Dữ liệu lương sai']
TASK_POOL = ['Ký hợp đồng lao động', 'Cấp tài khoản email', 'Bàn giao thiết bị',
             'Đào tạo quy trình', 'Cập nhật hồ sơ', 'Khám sức khỏe']


def sel(model, field):
    return [key for key, _label in (env[model]._fields[field].selection or [])]


def pick(model, field, preferences):
    keys = sel(model, field)
    if not keys:
        return False
    weighted = [(key, weight) for key, weight in preferences if key in keys]
    known = {key for key, _weight in weighted}
    weighted += [(key, 1) for key in keys if key not in known]
    values, weights = zip(*weighted)
    return random.choices(values, weights=weights, k=1)[0]


def days_ago(max_days=365, power=1.8):
    return TODAY - timedelta(days=int(max_days * random.random() ** power))


def money(low, high, skew=2.2):
    return round(low + (high - low) * random.random() ** skew, -4)


def create(model, values):
    Model = env[model].sudo()
    clean = {
        key: value
        for key, value in values.items()
        if key in Model._fields and not (value is False and Model._fields[key].required)
    }
    return Model.create(clean)


EMPLOYEES = list(env['hr.employee'].sudo().search([]))
CUSTOMERS = list(env['qlkh.customer'].sudo().search([]))
LOAI_VAN_BAN = env['loai_van_ban'].sudo().search([])
FOLDERS = env['van_ban.folder'].sudo().search([])
UNITS = env['don_vi'].sudo().search([])
POSITIONS = env['chuc_vu'].sudo().search([])
PRODUCTS = list(env['qlkh.contract_product'].sudo().search([]))


def top_up(label, model, target, factory):
    Model = env[model].sudo()
    start = Model.search_count([])
    if start >= target:
        print('SCALE_SKIP %-30s %d' % (label, start))
        return
    attempts = 0
    max_attempts = max((target - start) * 4, 10)
    while Model.search_count([]) < target and attempts < max_attempts:
        attempts += 1
        try:
            with env.cr.savepoint():
                factory()
        except Exception as error:
            if attempts <= 3:
                print('SCALE_RETRY %s: %s' % (label, repr(error)[:150]))
    env.cr.commit()
    print('SCALE_OK   %-30s %d -> %d' % (label, start, Model.search_count([])))


# ----------------------------------------------------------------------
# Factory
# ----------------------------------------------------------------------
def make_employee():
    full = '%s %s %s' % (random.choice(HO), random.choice(DEM), random.choice(TEN))
    if env['hr.employee'].sudo().search_count([('name', '=', full)]):
        raise ValueError('trùng tên nhân viên')
    employee = create('hr.employee', {
        'name': full,
        'ho_ten_dem': ' '.join(full.split()[:-1]),
        'ten': full.split()[-1],
        'work_email': '%s.%s%d@dnu.edu.vn' % (full.split()[-1].lower().encode('ascii', 'ignore').decode(), full.split()[0][0].lower(), random.randint(1, 99)),
        'work_phone': '09' + ''.join(str(random.randint(0, 9)) for _ in range(8)),
        'don_vi_id': random.choice(UNITS).id if UNITS else False,
        'chuc_vu_id': random.choice(POSITIONS).id if POSITIONS else False,
        'que_quan': random.choice(AREAS),
        'birthday': fields.Date.today() - timedelta(days=random.randint(8000, 20000)),
        'company_id': env.company.id,
    })
    EMPLOYEES.append(employee)


def make_customer():
    base = random.choice(COMPANY_BASES)
    area = random.choice(AREAS)
    name = '%s - %s' % (base, area)
    index = 2
    while env['qlkh.customer'].sudo().search_count([('name', '=', name)]):
        name = '%s - %s %d' % (base, area, index)
        index += 1
    customer = create('qlkh.customer', {
        'name': name,
        'customer_type': pick('qlkh.customer', 'customer_type', [('doanh_nghiep', 85), ('ca_nhan', 15)]),
        'status': pick('qlkh.customer', 'status', [
            ('tiem_nang', 30), ('da_xac_thuc', 20), ('dang_tu_van', 15), ('da_gui_bao_gia', 12),
            ('dam_phan', 8), ('sap_ky_hd', 6), ('thanh_cong', 6), ('that_bai', 3),
        ]),
        'priority': pick('qlkh.customer', 'priority', [('medium', 55), ('high', 30), ('low', 15)]),
        'area': area,
        'industry': random.choice(INDUSTRIES),
        'expected_revenue': money(50_000_000, 8_000_000_000),
        'email': 'lienhe%d@demo.vn' % random.randint(1, 999999),
        'phone': '09' + ''.join(str(random.randint(0, 9)) for _ in range(8)),
        'address': '%d %s, %s' % (random.randint(1, 250), random.choice(STREETS), area),
    })
    CUSTOMERS.append(customer)


def make_interaction():
    create('qlkh.customer_interaction', {
        'customer_id': random.choice(CUSTOMERS).id,
        'date': datetime.combine(days_ago(150), time(random.randint(8, 17), random.choice([0, 15, 30, 45]))),
        'nhan_vien_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'type': pick('qlkh.customer_interaction', 'type', []),
        'status': pick('qlkh.customer_interaction', 'status', [('da_thuc_hien', 60), ('moi', 30), ('huy', 10)]),
        'sentiment_label': pick('qlkh.customer_interaction', 'sentiment_label', [('positive', 55), ('neutral', 30), ('negative', 15)]),
        'content': random.choice(INTERACTION_CONTENTS),
        'nps_score': random.choices([9, 10, 8, 7, 6, 5], weights=[30, 30, 20, 10, 5, 5])[0],
    })


def make_lead():
    customer = random.choice(CUSTOMERS) if CUSTOMERS else None
    create('qlkh.lead', {
        'name': 'Cơ hội %s - %s' % (random.choice(PRODUCTS), customer.name if customer else random.choice(COMPANY_BASES)),
        'stage': pick('qlkh.lead', 'stage', [('moi', 30), ('lien_he', 25), ('du_dieu_kien', 15), ('bao_gia', 12), ('dam_phan', 8), ('thang', 7), ('thua', 3)]),
        'priority': pick('qlkh.lead', 'priority', []),
        'doanh_thu_du_kien': money(30_000_000, 12_000_000_000),
        'xac_suat': random.choice([10, 15, 30, 45, 60, 100]),
        'nhan_vien_phu_trach_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'ngay_hen': TODAY + timedelta(days=random.randint(-10, 45)),
    })


def make_quotation():
    create('qlkh.quotation', {
        'name': 'BG/%s/%05d' % (TODAY.year, random.randint(1, 99999)),
        'customer_id': random.choice(CUSTOMERS).id,
        'date': days_ago(365),
        'status': pick('qlkh.quotation', 'status', [('nhap', 15), ('da_gui', 25), ('da_xem', 20), ('dam_phan', 15), ('chap_nhan', 18), ('tu_choi', 7)]),
    })


def make_quotation_line():
    quotations = env['qlkh.quotation'].sudo().search([], limit=400)
    if not quotations or not PRODUCTS:
        raise ValueError('thiếu báo giá/sản phẩm')
    product = random.choice(PRODUCTS)
    create('qlkh.quotation.line', {
        'quotation_id': random.choice(quotations).id,
        'product_id': product.id,
        'product_name': product.name,
        'description': product.name,
        'quantity': random.choice([1, 1, 2, 3, 5, 10]),
        'unit_price': product.list_price,
        'vat_rate': random.choice([0, 8, 10]),
    })


def make_contract():
    start = days_ago(400)
    create('qlkh.contract', {
        'name': 'HĐ/%s/%05d' % (TODAY.year, random.randint(1, 99999)),
        'customer_id': random.choice(CUSTOMERS).id,
        'date_start': start,
        'date_end': start + timedelta(days=random.choice([180, 365, 730])),
        'status': pick('qlkh.contract', 'status', [('nhap', 8), ('cho_duyet', 12), ('da_duyet', 15), ('hieu_luc', 45), ('sap_het_han', 10), ('het_han', 10)]),
    })


def make_ticket():
    create('qlkh.ticket', {
        'name': 'Ticket - %s' % random.choice(TICKET_TITLES),
        'customer_id': random.choice(CUSTOMERS).id,
        'uu_tien': pick('qlkh.ticket', 'uu_tien', [('thap', 30), ('trung_binh', 40), ('cao', 22), ('khan_cap', 8)]),
        'stage': pick('qlkh.ticket', 'stage', [('moi', 25), ('dang_xu_ly', 30), ('cho_khach', 15), ('da_giai_quyet', 20), ('dong', 10)]),
        'kenh': pick('qlkh.ticket', 'kenh', []),
    })


def make_invoice():
    total = money(5_000_000, 500_000_000)
    state = pick('qlkh.hoa_don', 'state', [('nhap', 10), ('da_gui', 30), ('da_thanh_toan', 55), ('huy', 5)])
    paid = total if state == 'da_thanh_toan' else (round(total * random.choice([0, 0.3, 0.5]), -4) if state == 'da_gui' else 0)
    issued = days_ago(200)
    create('qlkh.hoa_don', {
        'name': 'HD/%s/%05d' % (TODAY.year, random.randint(1, 99999)),
        'customer_id': random.choice(CUSTOMERS).id,
        'ngay_lap': issued,
        'ngay_den_han': issued + timedelta(days=30),
        'state': state,
        'so_tien': total,
        'da_thanh_toan': paid,
    })


def make_appointment():
    customer = random.choice(CUSTOMERS)
    day = TODAY + timedelta(days=random.randint(-10, 30))
    create('qlkh.appointment', {
        'name': 'Tư vấn %s' % random.choice(PRODUCTS),
        'customer_id': customer.id,
        'nhan_vien_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'appointment_date': datetime.combine(day, time(random.choice([8, 9, 10, 14, 15, 16]), random.choice([0, 30]))),
        'status': pick('qlkh.appointment', 'status', []),
    })


def make_document_values():
    day = days_ago(300)
    customer = random.choice(CUSTOMERS) if CUSTOMERS else None
    return {
        'name': random.choice(DOC_TITLES),
        'so_ky_hieu': '%d/%s-ĐHĐN' % (random.randint(10000, 999999), random.choice(DOC_PREFIX)),
        'doc_type': pick('van_ban.document', 'doc_type', [('bao_gia', 20), ('hop_dong', 25), ('phu_luc', 15), ('phap_ly', 25), ('khac', 15)]),
        'loai_van_ban_id': random.choice(LOAI_VAN_BAN).id if LOAI_VAN_BAN else False,
        'status': pick('van_ban.document', 'status', [('draft', 15), ('to_approve', 20), ('approved', 30), ('published', 30), ('archived', 5)]),
        'do_mat': pick('van_ban.document', 'do_mat', [('thuong', 82), ('mat', 10), ('toi_mat', 6), ('tuyet_mat', 2)]),
        'date': day,
        'ngay_ban_hanh': day,
        'nam_ban_hanh': day.year,
        'nguoi_ky': random.choice(SIGNERS),
        'nhan_vien_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'customer_id': customer.id if customer and random.random() < 0.4 else False,
        'folder_id': random.choice(FOLDERS).id if FOLDERS and random.random() < 0.5 else False,
    }


def make_den():
    day = days_ago(300)
    document = create('van_ban.document', make_document_values())
    create('van_ban_den', {
        'document_id': document.id,
        'so_van_ban_den': 'VBD-%05d' % random.randint(100, 99999),
        'ten_van_ban': random.choice(DOC_TITLES),
        'so_hieu_van_ban': '%d/CV-BGDĐT' % random.randint(1, 300),
        'noi_gui_den': random.choice(AGENCIES),
        'ngay_den': day + timedelta(days=random.randint(0, 3)),
        'ngay_ban_hanh': day,
        'loai_van_ban_id': random.choice(LOAI_VAN_BAN).id if LOAI_VAN_BAN else False,
        'nhan_vien_nhan_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'nguoi_ky': random.choice(SIGNERS),
        'trang_thai': pick('van_ban_den', 'trang_thai', [('moi', 40), ('dang_xu_ly', 30), ('da_xu_ly', 25), ('luu_tru', 5)]),
    })


def make_di():
    day = days_ago(300)
    document = create('van_ban.document', make_document_values())
    create('van_ban_di', {
        'document_id': document.id,
        'so_van_ban_di': 'VBDI-%05d' % random.randint(100, 99999),
        'ten_van_ban': random.choice(DOC_TITLES),
        'so_hieu_van_ban': '%d/CV-FIT' % random.randint(1, 300),
        'noi_nhan': random.choice(AGENCIES),
        'ngay_di': day + timedelta(days=random.randint(0, 2)),
        'ngay_ban_hanh': day,
        'loai_van_ban_id': random.choice(LOAI_VAN_BAN).id if LOAI_VAN_BAN else False,
        'nhan_vien_tao_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'nguoi_ky': random.choice(SIGNERS),
        'trang_thai': pick('van_ban_di', 'trang_thai', [('draft', 30), ('da_ky', 25), ('da_gui', 30), ('hoan_thanh', 15)]),
    })


def make_document():
    create('van_ban.document', make_document_values())


def make_approval():
    documents = env['van_ban.document'].sudo().search([], limit=300)
    if not documents:
        raise ValueError('chưa có văn bản')
    create('van_ban.approval', {
        'document_id': random.choice(documents).id,
        'approver_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
        'approver_user_id': 2 if random.random() < 0.4 else False,
        'level': random.randint(1, 2),
        'status': random.choices(['pending', 'approved', 'rejected'], weights=[30, 60, 10])[0],
        'comment': random.choice(['', 'Đồng ý', 'Cần bổ sung hồ sơ', 'Chuyển cấp 2 xử lý']),
    })


def make_labour_contract():
    employee = random.choice(EMPLOYEES)
    start = TODAY - timedelta(days=random.randint(60, 900))
    kind = pick('nhan_su.hop_dong', 'loai_hop_dong', [('xac_dinh_thoi_han', 55), ('khong_xac_dinh', 30), ('thu_viec', 10), ('theo_vu', 5)])
    create('nhan_su.hop_dong', {
        'name': 'HĐLĐ/%s/%05d' % (start.year, random.randint(1, 99999)),
        'nhan_vien_id': employee.id,
        'loai_hop_dong': kind,
        'date_start': start,
        'date_end': (start + timedelta(days=365)) if kind == 'xac_dinh_thoi_han' else False,
        'luong_co_ban': money(8_000_000, 60_000_000),
        'he_so_luong': round(random.uniform(1.0, 3.5), 2),
        'phu_cap': money(0, 5_000_000),
    })


def make_payslip():
    employee = random.choice(EMPLOYEES)
    months = sel('nhan_su.bang_luong', 'thang')
    month = random.choice(months)
    year = random.choice([2025, 2026])
    if env['nhan_su.bang_luong'].sudo().search_count([('nhan_vien_id', '=', employee.id), ('thang', '=', month), ('nam', '=', year)]):
        raise ValueError('phiếu lương đã tồn tại')
    base = random.choice([9_500_000, 12_000_000, 15_500_000, 18_000_000, 22_000_000, 28_000_000, 35_000_000])
    create('nhan_su.bang_luong', {
        'nhan_vien_id': employee.id,
        'thang': month,
        'nam': year,
        'luong_co_ban': base,
        'he_so_luong': round(random.uniform(1.0, 2.6), 2),
        'phu_cap': random.choice([0, 500_000, 1_000_000, 1_500_000, 2_500_000]),
        'ngay_cong': random.choice([24, 25, 26, 26, 26, 25]),
        'thuong': random.choice([0, 0, 500_000, 1_000_000]),
        'state': pick('nhan_su.bang_luong', 'state', [('draft', 20), ('confirmed', 35), ('paid', 45)]),
    })


def make_timesheet():
    employee = random.choice(EMPLOYEES)
    months = sel('nhan_su.bang_cong', 'thang')
    month = random.choice(months)
    if env['nhan_su.bang_cong'].sudo().search_count([('nhan_vien_id', '=', employee.id), ('thang', '=', month), ('nam', '=', TODAY.year)]):
        raise ValueError('bảng công đã tồn tại')
    ngay_cong = random.choices([26, 25, 24, 23, 22], weights=[40, 25, 15, 10, 10])[0]
    create('nhan_su.bang_cong', {
        'nhan_vien_id': employee.id,
        'thang': month,
        'nam': TODAY.year,
        'ngay_cong_chuan': 26,
        'ngay_cong': ngay_cong,
        'ngay_nghi_phep': random.choice([0, 0, 1, 2]),
        'gio_lam': round(ngay_cong * 8 + random.uniform(0, 10), 1),
        'gio_tang_ca': random.choice([0, 0, 2, 5, 8]),
    })


def make_evaluation():
    ky = sel('nhan_su.danh_gia', 'ky')
    create('nhan_su.danh_gia', {
        'nhan_vien_id': random.choice(EMPLOYEES).id,
        'ky': random.choice(ky) if ky else False,
        'nam': random.choice([2025, 2026]),
        'state': pick('nhan_su.danh_gia', 'state', [('draft', 20), ('self_eval', 20), ('manager_eval', 30), ('done', 30)]),
        'ket_qua': pick('nhan_su.danh_gia', 'ket_qua', [('khong', 15), ('khen_thuong', 70), ('ky_luat', 15)]),
    })


def make_edoc():
    files = [('Bằng tốt nghiệp', 'bang_tot_nghiep.pdf'), ('CCCD', 'cccd.jpg'), ('Hợp đồng lao động', 'hop_dong.pdf'),
             ('Chứng chỉ IELTS', 'ielts.pdf'), ('Sơ yếu lý lịch', 'ly_lich.pdf')]
    loai_keys = sel('nhan_su.ho_so_dien_tu', 'loai_ho_so')
    title, filename = random.choice(files)
    create('nhan_su.ho_so_dien_tu', {
        'nhan_vien_id': random.choice(EMPLOYEES).id,
        'ho_so': title,
        'loai_ho_so': random.choice(loai_keys) if loai_keys else False,
        'ten_file': filename,
    })


def make_paper():
    loai_keys = sel('nhan_su.giay_to', 'loai')
    state_keys = sel('nhan_su.giay_to', 'state')
    issued = days_ago(700)
    create('nhan_su.giay_to', {
        'nhan_vien_id': random.choice(EMPLOYEES).id,
        'loai': random.choice(loai_keys) if loai_keys else False,
        'so_giay_to': '%d/%d' % (random.randint(100, 999), issued.year),
        'ngay_cap': issued,
        'ngay_het_han': (issued + timedelta(days=random.choice([365, 730, 1825]))) if random.random() < 0.7 else False,
        'state': random.choice(state_keys) if state_keys else False,
    })


def make_dependent():
    relations = sel('nhan_su.nguoi_phu_thuoc', 'quan_he')
    create('nhan_su.nguoi_phu_thuoc', {
        'nhan_vien_id': random.choice(EMPLOYEES).id,
        'ho_ten': '%s %s' % (random.choice(HO), random.choice(TEN)),
        'quan_he': random.choice(relations) if relations else False,
        'ngay_sinh': TODAY - timedelta(days=random.randint(3000, 25000)),
        'tu_ngay': TODAY - timedelta(days=random.randint(30, 1500)),
        'ma_so_thue': ''.join(str(random.randint(0, 9)) for _ in range(10)),
    })


def make_onboarding():
    loai_keys = sel('nhan_su.onboarding', 'loai')
    onboarding = create('nhan_su.onboarding', {
        'nhan_vien_id': random.choice(EMPLOYEES).id,
        'name': 'Hội nhập nhân sự mới',
        'loai': random.choice(loai_keys) if loai_keys else False,
        'date': days_ago(200),
        'state': pick('nhan_su.onboarding', 'state', [('draft', 20), ('in_progress', 40), ('done', 40)]),
    })
    for task_name in random.sample(TASK_POOL, random.randint(2, 5)):
        create('nhan_su.onboarding.task', {
            'onboarding_id': onboarding.id,
            'name': task_name,
            'done': random.random() < 0.6,
            'responsible_id': random.choice(EMPLOYEES).id,
            'deadline': TODAY + timedelta(days=random.randint(-10, 20)),
            'category': pick('nhan_su.onboarding.task', 'category', []),
        })


def make_event():
    titles = ['Họp giao ban văn thư', 'Gọi điện khách hàng', 'Ký hợp đồng tư vấn', 'Chốt bảng lương tháng',
              'Họp hội đồng KPI', 'Đào tạo OWL nội bộ', 'Tiếp đoàn kiểm tra', 'Review sprint',
              'Phỏng vấn ứng viên', 'Demo giải pháp ERP']
    day = TODAY + timedelta(days=random.randint(-25, 25))
    start = datetime.combine(day, time(random.choice([8, 9, 10, 11, 14, 15, 16]), random.choice([0, 30])))
    create('calendar.event', {
        'name': random.choice(titles),
        'start': start,
        'stop': start + timedelta(minutes=random.choice([30, 45, 60, 90])),
        'show_as': 'busy',
        'user_id': 2,
    })


# ----------------------------------------------------------------------
# Chạy
# ----------------------------------------------------------------------
print('=== NHÂN DỮ LIỆU ×5 ===')
top_up('nhân viên', 'hr.employee', 170, make_employee)
top_up('khách hàng', 'qlkh.customer', 210, make_customer)
top_up('lịch sử tương tác', 'qlkh.customer_interaction', 405, make_interaction)
top_up('cơ hội (lead)', 'qlkh.lead', 170, make_lead)
top_up('báo giá', 'qlkh.quotation', 150, make_quotation)
top_up('dòng báo giá', 'qlkh.quotation.line', 300, make_quotation_line)
top_up('hợp đồng', 'qlkh.contract', 80, make_contract)
top_up('ticket', 'qlkh.ticket', 120, make_ticket)
top_up('hóa đơn', 'qlkh.hoa_don', 90, make_invoice)
top_up('lịch hẹn', 'qlkh.appointment', 25, make_appointment)
top_up('văn bản đến', 'van_ban_den', 210, make_den)
top_up('văn bản đi', 'van_ban_di', 335, make_di)
top_up('văn bản điện tử', 'van_ban.document', 660, make_document)
top_up('phê duyệt', 'van_ban.approval', 325, make_approval)
top_up('hợp đồng lao động', 'nhan_su.hop_dong', 140, make_labour_contract)
top_up('phiếu lương', 'nhan_su.bang_luong', 110, make_payslip)
top_up('bảng công', 'nhan_su.bang_cong', 170, make_timesheet)
top_up('đánh giá KPI', 'nhan_su.danh_gia', 60, make_evaluation)
top_up('hồ sơ điện tử', 'nhan_su.ho_so_dien_tu', 100, make_edoc)
top_up('giấy tờ', 'nhan_su.giay_to', 130, make_paper)
top_up('người phụ thuộc', 'nhan_su.nguoi_phu_thuoc', 20, make_dependent)
top_up('hội nhập', 'nhan_su.onboarding', 50, make_onboarding)
top_up('sự kiện lịch', 'calendar.event', 130, make_event)
print('=== XONG ===')
