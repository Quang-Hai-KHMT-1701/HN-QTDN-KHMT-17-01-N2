# -*- coding: utf-8 -*-
"""Sinh dữ liệu mẫu thực tế cho hệ thống TTDN ERP (chạy trong `odoo-bin shell`).

Đặc điểm:
- Phân bố dữ liệu có trọng số (không dàn đều): trạng thái, phòng ban, mức lương,
  số tiền... giống dữ liệu vận hành thật.
- Mỗi khối dữ liệu chạy trong savepoint riêng: một khối lỗi không làm mất các khối khác.
- Có kiểm tra đầu-cuối sau khi nạp (gọi thử các helper dashboard + đọc lại dữ liệu).

Chạy:
    venv/bin/python odoo-bin.py shell -c odoo-wsl.conf --log-level=error < scripts/seed_demo_data.py
"""
import random
import traceback
import unicodedata
from datetime import date, datetime, time, timedelta

from odoo import fields

random.seed(20261222)

TODAY = fields.Date.today()
NOW = datetime.now()

# ======================================================================
# Bộ dữ liệu tiếng Việt
# ======================================================================
HO = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Vũ', 'Đặng', 'Bùi', 'Đỗ', 'Ngô', 'Dương', 'Lý', 'Trịnh', 'Phan']
DEM = ['Văn', 'Thị', 'Minh', 'Hồng', 'Quang', 'Thu', 'Đức', 'Ngọc', 'Thanh', 'Hải', 'Mai', 'Tuấn', 'Phương', 'Gia', 'Anh']
TEN = ['An', 'Bình', 'Cường', 'Dũng', 'Hoa', 'Khánh', 'Linh', 'Minh', 'Nam', 'Oanh', 'Phúc', 'Quân', 'Sơn', 'Trang',
       'Tú', 'Vy', 'Hà', 'Hiếu', 'Kiên', 'Lan', 'My', 'Nga', 'Phong', 'Thảo', 'Trung', 'Vân', 'Yến', 'Hằng', 'Long', 'Thắng']
AREAS = ['Hà Nội', 'TP. Hồ Chí Minh', 'Đà Nẵng', 'Hải Phòng', 'Bắc Ninh', 'Quảng Ninh', 'Thanh Hóa', 'Nghệ An']
STREETS = ['Nguyễn Trãi', 'Lê Lợi', 'Trần Duy Hưng', 'Cầu Giấy', 'Kim Mã', 'Tôn Đức Thắng', 'Phạm Văn Đồng', 'Xã Đàn']

COMPANIES = [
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

AGENCIES = [
    'Bộ Giáo dục và Đào tạo', 'Sở Khoa học và Công nghệ Hà Nội', 'UBND quận Nam Từ Liêm',
    'Trường Đại học Bách khoa Hà Nội', 'Công ty CP AIoT Việt Nam', 'Ngân hàng TMCP Đại Nam',
    'Sở Thông tin và Truyền thông', 'Hội đồng Giáo dục Quốc gia',
]
SIGNERS = ['Hiệu trưởng', 'Phó Hiệu trưởng', 'Trưởng phòng HCNS', 'Trưởng phòng CNTT', 'Giám đốc']

DOC_TITLES = [
    'Quyết định thành lập hội đồng KPI', 'Công văn phối hợp đào tạo doanh nghiệp',
    'Thông báo lịch nghỉ lễ cuối năm', 'Báo cáo tình hình nhân sự quý IV',
    'Hợp đồng tư vấn chuyển đổi số', 'Công văn đề nghị cấp giấy phép lao động',
    'Quyết định phê duyệt danh sách sinh viên thực tập', 'Thông báo kế hoạch bảo vệ đồ án tốt nghiệp',
    'Báo cáo tổng kết công tác đào tạo', 'Công văn mời tham dự hội thảo khoa học',
    'Quyết định bổ nhiệm trưởng phòng', 'Thông báo tuyển dụng giảng viên',
    'Biên bản nghiệm thu hệ thống ERP', 'Công văn hướng dẫn thực tập doanh nghiệp',
    'Kế hoạch triển khai chuyển đổi số năm 2027',
]
DOC_PREFIX = ['QĐ', 'CV', 'TB', 'BC', 'HĐ']
PRODUCTS = ['Hệ thống IoT kho lạnh', 'Phần mềm quản lý văn bản', 'Giải pháp ERP nhân sự',
            'Hệ thống chấm công vân tay', 'Tư vấn chuyển đổi số', 'Camera AI giám sát',
            'Ứng dụng mobile CRM', 'Hệ thống lương tự động']

CERT_NAMES = [
    ('CC01', 'Cử nhân Công nghệ thông tin'), ('CC02', 'Chứng chỉ Tiếng Anh IELTS 7.0'),
    ('CC03', 'Thạc sĩ Quản trị kinh doanh'), ('CC04', 'Chứng chỉ Kế toán trưởng'),
]

UNIT_NAMES = [
    ('DV01', 'Phòng Hành chính - Nhân sự'), ('DV02', 'Phòng Công nghệ thông tin'),
    ('DV03', 'Phòng Kế toán - Tài chính'), ('DV04', 'Phòng Kinh doanh'),
    ('DV05', 'Ban Giám đốc'),
]
POSITION_NAMES = [('CV01', 'Giám đốc'), ('CV02', 'Trưởng phòng'), ('CV03', 'Chuyên viên'), ('CV04', 'Nhân viên')]


# ======================================================================
# Tiện ích
# ======================================================================
def selection_keys(model, field):
    try:
        return [key for key, _label in (env[model]._fields[field].selection or [])]
    except Exception:
        return []


def pick_weighted(model, field, preferences):
    """Chọn giá trị có trọng số; khóa không tồn tại trong selection thì bỏ qua."""
    keys = selection_keys(model, field)
    if not keys:
        return False
    weighted = [(key, weight) for key, weight in preferences if key in keys]
    known = {key for key, _w in weighted}
    weighted += [(key, 1) for key in keys if key not in known]
    values, weights = zip(*weighted)
    return random.choices(values, weights=weights, k=1)[0]


def create(model, values, sudo=True):
    Model = env[model].sudo() if sudo else env[model]
    clean = {
        key: value
        for key, value in values.items()
        if key in Model._fields and not (value is False and Model._fields[key].required)
    }
    return Model.create(clean)


def no_accent(text):
    text = unicodedata.normalize('NFD', text)
    text = ''.join(ch for ch in text if unicodedata.category(ch) != 'Mn')
    return text.replace('đ', 'd').replace('Đ', 'D')


def email_for(full_name):
    parts = full_name.split()
    ten = no_accent(parts[-1]).lower()
    initials = ''.join(no_accent(p)[0].lower() for p in parts[:-1])
    return '%s.%s@dnu.edu.vn' % (ten, initials)


def phone():
    return random.choice(['09', '03', '07', '08', '05']) + ''.join(str(random.randint(0, 9)) for _ in range(8))


def days_ago_weighted(max_days=365, power=1.8):
    """Ngày trong quá khứ, gần đây dày hơn (phân bố lệch phải)."""
    return TODAY - timedelta(days=int(max_days * random.random() ** power))


def random_money(low, high, skew=2.2):
    """Số tiền lệch: đa số nhỏ, một ít rất lớn."""
    return round(low + (high - low) * random.random() ** skew, -4)


def run_block(name, function):
    try:
        with env.cr.savepoint():
            result = function()
        env.cr.commit()
        print('BLOCK_OK  %-28s %s' % (name, '' if result is None else result))
        return result
    except Exception as error:
        env.cr.rollback()
        print('BLOCK_FAIL %s: %s' % (name, repr(error)))
        print(traceback.format_exc())
        return None


# ======================================================================
# Các khối dữ liệu
# ======================================================================
def seed_units():
    for code, name in UNIT_NAMES:
        if not env['don_vi'].search_count([('ma_don_vi', '=', code)]):
            create('don_vi', {'ma_don_vi': code, 'ten_don_vi': name})
    for code, name in POSITION_NAMES:
        if not env['chuc_vu'].search_count([('ma_chuc_vu', '=', code)]):
            create('chuc_vu', {'ma_chuc_vu': code, 'ten_chuc_vu': name})
    for code, name in CERT_NAMES:
        if not env['chung_chi_bang_cap'].search_count([('ma_chung_chi_bang_cap', '=', code)]):
            create('chung_chi_bang_cap', {'ma_chung_chi_bang_cap': code, 'ten_chung_chi_bang_cap': name})
    return 'đơn vị=%d chức vụ=%d' % (env['don_vi'].search_count([]), env['chuc_vu'].search_count([]))


EMPLOYEES = []
CUSTOMERS = []


def seed_employees():
    global EMPLOYEES
    Employee = env['hr.employee'].sudo()
    existing = Employee.search([], order='id')
    units = env['don_vi'].search([])
    positions = env['chuc_vu'].search([])
    # Gán đơn vị/chức vụ cho nhân viên cũ nếu còn trống + sửa tuổi bất thường
    for index, emp in enumerate(existing):
        values = {}
        if not emp.don_vi_id:
            values['don_vi_id'] = units[index % len(units)].id if units else False
        if not emp.chuc_vu_id:
            values['chuc_vu_id'] = positions[index % len(positions)].id if positions else False
        if 'birthday' in emp._fields and (emp.tuoi > 100 or not emp.tuoi):
            values['birthday'] = date(1990 + index % 10, 3 + index % 8, 5 + index % 20)
        if values:
            emp.write(values)

    if len(existing) > 12:
        EMPLOYEES = list(existing)
        return 'đã có %d nhân viên, bỏ qua tạo mới' % len(existing)

    names = set()
    while len(names) < 29:
        full = '%s %s %s' % (random.choice(HO), random.choice(DEM), random.choice(TEN))
        names.add(full)
    unit_weights = [(units[1], 40), (units[0], 20), (units[2], 15), (units[3], 20), (units[4], 5)] if len(units) >= 5 else [(u, 1) for u in units]
    position_weights = [(positions[3], 40), (positions[2], 35), (positions[1], 15), (positions[0], 10)] if len(positions) >= 4 else [(p, 1) for p in positions]
    new = []
    for full in sorted(names):
        parts = full.split()
        unit = random.choices([u for u, _w in unit_weights], weights=[w for _u, w in unit_weights])[0]
        position = random.choices([p for p, _w in position_weights], weights=[w for _p, w in position_weights])[0]
        employee = create('hr.employee', {
            'name': full,
            'ho_ten_dem': ' '.join(parts[:-1]),
            'ten': parts[-1],
            'work_email': email_for(full),
            'work_phone': phone(),
            'don_vi_id': unit.id,
            'chuc_vu_id': position.id,
            'que_quan': random.choice(AREAS),
            'birthday': date(random.randint(1970, 2002), random.randint(1, 12), random.randint(1, 28)),
            'company_id': env.company.id,
        })
        new.append(employee)
    EMPLOYEES = list(Employee.search([]))
    return 'nhân viên mới=%d tổng=%d' % (len(new), len(EMPLOYEES))


def seed_customer_data():
    global CUSTOMERS
    if env['qlkh.customer'].search_count([]) > 5:
        CUSTOMERS = list(env['qlkh.customer'].search([]))
        return 'đã có %d khách hàng, bỏ qua' % len(CUSTOMERS)
    created = []
    for index in range(42):
        name = COMPANIES[index % len(COMPANIES)]
        if index >= len(COMPANIES):
            name = '%s - Chi nhánh %d' % (name, index // len(COMPANIES) + 1)
        customer = create('qlkh.customer', {
            'name': name,
            'customer_type': pick_weighted('qlkh.customer', 'customer_type', [('company', 80), ('individual', 20)]),
            'status': pick_weighted('qlkh.customer', 'status', [
                ('tiem_nang', 30), ('da_xac_thuc', 20), ('dang_tu_van', 15), ('da_gui_bao_gia', 12),
                ('dam_phan', 8), ('sap_ky_hd', 6), ('thanh_cong', 6), ('that_bai', 3),
            ]),
            'priority': pick_weighted('qlkh.customer', 'priority', [('normal', 60), ('high', 30), ('low', 10)]),
            'area': random.choice(AREAS),
            'industry': random.choice(INDUSTRIES),
            'expected_revenue': random_money(50_000_000, 8_000_000_000),
            'email': 'lien.he%d@%s.vn' % (index, no_accent(name.split()[2] if len(name.split()) > 2 else 'congty').lower()),
            'phone': phone(),
            'address': '%d %s, %s' % (random.randint(1, 250), random.choice(STREETS), random.choice(AREAS)),
        })
        created.append(customer)
    CUSTOMERS = list(env['qlkh.customer'].search([]))
    return 'khách hàng mới=%d' % len(created)


def seed_leads():
    if env['qlkh.lead'].search_count([]) > 3:
        return 'đã có lead, bỏ qua'
    stage_probability = {'moi': 10, 'lien_he': 15, 'du_dieu_kien': 30, 'bao_gia': 45, 'dam_phan': 60, 'thang': 100, 'thua': 0}
    count = 0
    for _index in range(34):
        stage = pick_weighted('qlkh.lead', 'stage', [
            ('moi', 30), ('lien_he', 25), ('du_dieu_kien', 15), ('bao_gia', 12),
            ('dam_phan', 8), ('thang', 7), ('thua', 3),
        ])
        customer = random.choice(CUSTOMERS) if CUSTOMERS else None
        create('qlkh.lead', {
            'name': 'Cơ hội %s - %s' % (random.choice(PRODUCTS), customer.name if customer else random.choice(COMPANIES)),
            'stage': stage,
            'priority': pick_weighted('qlkh.lead', 'priority', [('1', 55), ('2', 30), ('3', 15)]),
            'doanh_thu_du_kien': random_money(30_000_000, 12_000_000_000),
            'xac_suat': stage_probability.get(stage, 20),
            'nhan_vien_phu_trach_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
            'ngay_hen': days_ago_weighted(30) + timedelta(days=random.randint(1, 45)),
        })
        count += 1
    return 'lead mới=%d' % count


def seed_quotations_contracts():
    result = []
    if env['qlkh.quotation'].search_count([]) <= 2 and CUSTOMERS:
        count = 0
        for _index in range(28):
            customer = random.choice(CUSTOMERS)
            create('qlkh.quotation', {
                'name': 'BG/%s/%03d' % (TODAY.year, _index + 1),
                'customer_id': customer.id,
                'date': days_ago_weighted(180),
                'status': pick_weighted('qlkh.quotation', 'status', [
                    ('nhap', 15), ('da_gui', 25), ('da_xem', 20), ('dam_phan', 15),
                    ('chap_nhan', 18), ('tu_choi', 7),
                ]),
            })
            count += 1
        result.append('báo giá=%d' % count)
    if env['qlkh.contract'].search_count([]) <= 2 and CUSTOMERS:
        count = 0
        for index in range(16):
            customer = random.choice(CUSTOMERS)
            start = days_ago_weighted(300)
            create('qlkh.contract', {
                'name': 'HĐ/%s/%03d' % (TODAY.year, index + 1),
                'customer_id': customer.id,
                'date_start': start,
                'date_end': start + timedelta(days=random.choice([180, 365, 730])),
                'status': pick_weighted('qlkh.contract', 'status', [
                    ('nhap', 8), ('cho_duyet', 12), ('da_duyet', 15), ('hieu_luc', 45),
                    ('sap_het_han', 10), ('het_han', 10),
                ]),
            })
            count += 1
        result.append('hợp đồng=%d' % count)
    return ', '.join(result) or 'đã có dữ liệu, bỏ qua'


def seed_tickets_invoices():
    result = []
    if env['qlkh.ticket'].search_count([]) <= 2 and CUSTOMERS:
        for index in range(24):
            customer = random.choice(CUSTOMERS)
            create('qlkh.ticket', {
                'name': 'Ticket #%03d - %s' % (index + 1, random.choice([
                    'Không đăng nhập được', 'Lỗi in văn bản', 'Cần hỗ trợ cấu hình email',
                    'Phản hồi chậm', 'Yêu cầu thêm người dùng', 'Dữ liệu lương sai',
                ])),
                'customer_id': customer.id,
                'uu_tien': pick_weighted('qlkh.ticket', 'uu_tien', [('thap', 30), ('trung_binh', 40), ('cao', 22), ('khan_cap', 8)]),
                'stage': pick_weighted('qlkh.ticket', 'stage', [('moi', 25), ('dang_xu_ly', 30), ('cho_khach', 15), ('da_giai_quyet', 20), ('dong', 10)]),
                'kenh': pick_weighted('qlkh.ticket', 'kenh', []),
            })
        result.append('ticket=24')
    if env['qlkh.hoa_don'].search_count([]) <= 2 and CUSTOMERS:
        for index in range(18):
            customer = random.choice(CUSTOMERS)
            total = random_money(5_000_000, 500_000_000)
            state = pick_weighted('qlkh.hoa_don', 'state', [('nhap', 10), ('da_gui', 30), ('da_thanh_toan', 55), ('huy', 5)])
            paid = total if state == 'da_thanh_toan' else (round(total * random.choice([0, 0.3, 0.5]), -4) if state == 'da_gui' else 0)
            issued = days_ago_weighted(150)
            create('qlkh.hoa_don', {
                'name': 'HD/%s/%03d' % (TODAY.year, index + 1),
                'customer_id': customer.id,
                'ngay_lap': issued,
                'ngay_den_han': issued + timedelta(days=30),
                'state': state,
                'so_tien': total,
                'da_thanh_toan': paid,
            })
        result.append('hóa đơn=18')
    return ', '.join(result) or 'đã có dữ liệu, bỏ qua'


def seed_appointments_events():
    result = []
    if env['qlkh.appointment'].search_count([]) <= 2 and CUSTOMERS:
        for index in range(14):
            customer = random.choice(CUSTOMERS)
            if index < 3:
                day = TODAY
                hour = [9, 14, 16][index]
            else:
                day = TODAY + timedelta(days=random.randint(1, 30))
                hour = random.choice([8, 10, 11, 14, 15, 16])
            create('qlkh.appointment', {
                'name': 'Tư vấn %s' % random.choice(PRODUCTS),
                'customer_id': customer.id,
                'nhan_vien_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
                'appointment_date': datetime.combine(day, time(hour, random.choice([0, 30]))),
                'status': pick_weighted('qlkh.appointment', 'status', []),
            })
        result.append('lịch hẹn=14')
    if env['calendar.event'].search_count([]) <= 2:
        titles = ['Họp giao ban văn thư', 'Gọi điện khách hàng', 'Ký hợp đồng tư vấn', 'Chốt bảng lương tháng',
                  'Họp hội đồng KPI', 'Đào tạo OWL nội bộ', 'Tiếp đoàn kiểm tra', 'Review sprint']
        for index in range(26):
            if index < 4:
                day = TODAY
            else:
                day = TODAY + timedelta(days=random.randint(-20, 20))
            start = datetime.combine(day, time(random.choice([8, 9, 10, 11, 14, 15, 16]), random.choice([0, 30])))
            create('calendar.event', {
                'name': random.choice(titles),
                'start': start,
                'stop': start + timedelta(minutes=random.choice([30, 45, 60, 90])),
                'show_as': 'busy',
                'user_id': env.user.id,
            })
        result.append('sự kiện lịch=26')
    return ', '.join(result) or 'đã có dữ liệu, bỏ qua'


FOLDERS = []


def seed_folders():
    global FOLDERS
    Folder = env['van_ban.folder'].sudo()
    if Folder.search_count([]) > 2:
        FOLDERS = list(Folder.search([]))
        return 'đã có %d thư mục, bỏ qua' % len(FOLDERS)
    tree = {
        'Văn bản đến': ['Công văn', 'Quyết định', 'Thông báo'],
        'Văn bản đi': ['Công văn', 'Quyết định', 'Báo cáo'],
        'Hồ sơ khách hàng': ['Hợp đồng', 'Báo giá', 'Biên bản'],
        'Hồ sơ nhân sự': ['Hợp đồng lao động', 'Bằng cấp - Chứng chỉ', 'Quyết định'],
    }
    for root_name, children in tree.items():
        root = create('van_ban.folder', {
            'name': root_name,
            'folder_type': pick_weighted('van_ban.folder', 'folder_type', [('general', 60), ('document_type', 20)]),
        })
        for child_name in children:
            create('van_ban.folder', {
                'name': child_name,
                'parent_id': root.id,
                'folder_type': pick_weighted('van_ban.folder', 'folder_type', [('document_type', 50), ('general', 30), ('department', 20)]),
            })
    FOLDERS = list(Folder.search([]))
    return 'thư mục=%d' % len(FOLDERS)


def seed_documents():
    if env['van_ban.document'].search_count([]) > 5:
        return 'đã có văn bản, bỏ qua'
    loai = env['loai_van_ban'].search([])
    count = 0
    documents = []
    sequence = [0]

    def next_code(prefix):
        sequence[0] += 1
        return '%d/%s-ĐHĐN' % (1000 + sequence[0], prefix)

    # 30 văn bản điện tử độc lập
    for _index in range(30):
        day = days_ago_weighted(300)
        prefix = random.choice(DOC_PREFIX)
        doc = create('van_ban.document', {
            'name': random.choice(DOC_TITLES),
            'so_ky_hieu': next_code(prefix),
            'doc_type': pick_weighted('van_ban.document', 'doc_type', [('bao_gia', 20), ('hop_dong', 25), ('phu_luc', 15), ('phap_ly', 25), ('khac', 15)]),
            'loai_van_ban_id': random.choice(loai).id if loai else False,
            'status': pick_weighted('van_ban.document', 'status', [('draft', 15), ('to_approve', 20), ('approved', 30), ('published', 30), ('archived', 5)]),
            'do_mat': pick_weighted('van_ban.document', 'do_mat', [('thuong', 82), ('mat', 10), ('toi_mat', 6), ('tuyet_mat', 2)]),
            'do_khan': pick_weighted('van_ban.document', 'do_khan', []),
            'ban_loai': pick_weighted('van_ban.document', 'ban_loai', []),
            'date': day,
            'ngay_ban_hanh': day,
            'nam_ban_hanh': day.year,
            'nguoi_ky': random.choice(SIGNERS),
            'trich_yeu': 'Trích yếu: %s' % random.choice(DOC_TITLES),
            'nhan_vien_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
            'customer_id': random.choice(CUSTOMERS).id if CUSTOMERS and random.random() < 0.4 else False,
            'folder_id': random.choice(FOLDERS).id if FOLDERS and random.random() < 0.5 else False,
        })
        documents.append(doc)
        count += 1
    # 38 văn bản đến + 18 văn bản đi (mỗi bản ghi gắn document gốc)
    for index in range(38):
        day = days_ago_weighted(240)
        doc = create('van_ban.document', {
            'name': random.choice(DOC_TITLES),
            'so_ky_hieu': next_code('CV'),
            'doc_type': 'phap_ly',
            'loai_van_ban_id': random.choice(loai).id if loai else False,
            'status': pick_weighted('van_ban.document', 'status', [('approved', 40), ('published', 40), ('to_approve', 20)]),
            'do_mat': 'thuong',
            'date': day,
            'ngay_ban_hanh': day,
            'nam_ban_hanh': day.year,
            'nguoi_ky': random.choice(SIGNERS),
        })
        create('van_ban_den', {
            'document_id': doc.id,
            'so_van_ban_den': 'VBD-%03d' % (index + 5),
            'ten_van_ban': random.choice(DOC_TITLES),
            'so_hieu_van_ban': '%d/CV-BGDĐT' % random.randint(1, 300),
            'noi_gui_den': random.choice(AGENCIES),
            'ngay_den': day + timedelta(days=random.randint(0, 3)),
            'ngay_ban_hanh': day,
            'loai_van_ban_id': random.choice(loai).id if loai else False,
            'nhan_vien_nhan_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
            'nguoi_ky': random.choice(SIGNERS),
            'trang_thai': pick_weighted('van_ban_den', 'trang_thai', []),
        })
        count += 1
    for index in range(18):
        day = days_ago_weighted(200)
        doc = create('van_ban.document', {
            'name': random.choice(DOC_TITLES),
            'so_ky_hieu': next_code('CV'),
            'doc_type': 'khac',
            'loai_van_ban_id': random.choice(loai).id if loai else False,
            'status': pick_weighted('van_ban.document', 'status', [('draft', 30), ('approved', 40), ('published', 30)]),
            'do_mat': 'thuong',
            'date': day,
            'ngay_ban_hanh': day,
            'nam_ban_hanh': day.year,
            'nguoi_ky': random.choice(SIGNERS),
        })
        create('van_ban_di', {
            'document_id': doc.id,
            'so_van_ban_di': 'VBDI-%03d' % (index + 4),
            'ten_van_ban': random.choice(DOC_TITLES),
            'so_hieu_van_ban': '%d/CV-FIT' % (index + 1),
            'noi_nhan': random.choice(AGENCIES),
            'ngay_di': day + timedelta(days=random.randint(0, 2)),
            'ngay_ban_hanh': day,
            'loai_van_ban_id': random.choice(loai).id if loai else False,
            'nhan_vien_tao_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
            'nguoi_ky': random.choice(SIGNERS),
            'trang_thai': pick_weighted('van_ban_di', 'trang_thai', []),
        })
        count += 1
    return 'văn bản mới=%d (đến=38, đi=18)' % count


def seed_approvals():
    if env['van_ban.approval'].search_count([]) > 2:
        return 'đã có phê duyệt, bỏ qua'
    documents = env['van_ban.document'].search([('status', 'in', ('to_approve', 'approved'))], limit=24)
    count = 0
    for index, document in enumerate(documents):
        approver = random.choice(EMPLOYEES) if EMPLOYEES else None
        create('van_ban.approval', {
            'document_id': document.id,
            'approver_id': approver.id if approver else False,
            'approver_user_id': env.user.id if index % 3 == 0 else False,
            'level': 1 if index % 4 else 2,
            'status': 'pending' if index % 3 == 0 else random.choice(['approved', 'approved', 'rejected']),
            'comment': random.choice(['', 'Đồng ý', 'Cần bổ sung hồ sơ', 'Chuyển cấp 2 xử lý']),
        })
        count += 1
    return 'phê duyệt=%d' % count


def seed_hr_records():
    result = []
    if EMPLOYEES and env['nhan_su.hop_dong'].search_count([]) <= 2:
        count = 0
        for employee in random.sample(EMPLOYEES, min(30, len(EMPLOYEES))):
            start = TODAY - timedelta(days=random.randint(60, 900))
            kind = pick_weighted('nhan_su.hop_dong', 'loai_hop_dong', [
                ('xac_dinh_thoi_han', 55), ('khong_xac_dinh', 30), ('thu_viec', 10), ('theo_vu', 5),
            ])
            create('nhan_su.hop_dong', {
                'name': 'HĐLĐ/%s/%03d' % (start.year, count + 1),
                'nhan_vien_id': employee.id,
                'loai_hop_dong': kind,
                'date_start': start,
                'date_end': (start + timedelta(days=365)) if kind == 'xac_dinh_thoi_han' else False,
                'luong_co_ban': random_money(8_000_000, 60_000_000),
                'he_so_luong': round(random.uniform(1.0, 3.5), 2),
                'phu_cap': random_money(0, 5_000_000),
            })
            count += 1
        result.append('hợp đồng lao động=%d' % count)

    if EMPLOYEES and env['nhan_su.bang_luong'].search_count([]) <= 2:
        months = selection_keys('nhan_su.bang_luong', 'thang')
        count = 0
        for employee in random.sample(EMPLOYEES, min(12, len(EMPLOYEES))):
            for month in sorted(set([months[-1], months[-2]] if len(months) >= 2 else months)):
                gross = random_money(8_000_000, 45_000_000)
                create('nhan_su.bang_luong', {
                    'nhan_vien_id': employee.id,
                    'thang': month,
                    'nam': TODAY.year,
                    'gross': gross,
                    'thuc_linh': round(gross * random.uniform(0.78, 0.88), -4),
                    'state': pick_weighted('nhan_su.bang_luong', 'state', [('draft', 20), ('confirmed', 35), ('paid', 45)]),
                })
                count += 1
        result.append('phiếu lương=%d' % count)

    if EMPLOYEES and env['nhan_su.danh_gia'].search_count([]) <= 2:
        ky = selection_keys('nhan_su.danh_gia', 'ky')
        count = 0
        for employee in random.sample(EMPLOYEES, min(12, len(EMPLOYEES))):
            create('nhan_su.danh_gia', {
                'nhan_vien_id': employee.id,
                'ky': random.choice(ky) if ky else False,
                'nam': TODAY.year,
                'state': pick_weighted('nhan_su.danh_gia', 'state', [('draft', 20), ('self_eval', 20), ('manager_eval', 30), ('done', 30)]),
                'ket_qua': pick_weighted('nhan_su.danh_gia', 'ket_qua', [('khong', 15), ('khen_thuong', 70), ('ky_luat', 15)]),
            })
            count += 1
        result.append('đánh giá KPI=%d' % count)

    if EMPLOYEES and env['nhan_su.ho_so_dien_tu'].search_count([]) <= 2:
        files = [('Bằng tốt nghiệp', 'bang_tot_nghiep.pdf'), ('CCCD', 'cccd.jpg'), ('Hợp đồng lao động', 'hop_dong.pdf'),
                 ('Chứng chỉ IELTS', 'ielts.pdf'), ('Sơ yếu lý lịch', 'ly_lich.pdf')]
        loai_keys = selection_keys('nhan_su.ho_so_dien_tu', 'loai_ho_so')
        count = 0
        for employee in random.sample(EMPLOYEES, min(10, len(EMPLOYEES))):
            for title, filename in random.sample(files, 2):
                create('nhan_su.ho_so_dien_tu', {
                    'nhan_vien_id': employee.id,
                    'ho_so': title,
                    'loai_ho_so': random.choice(loai_keys) if loai_keys else False,
                    'ten_file': filename,
                })
                count += 1
        result.append('hồ sơ điện tử=%d' % count)

    certificates = env['chung_chi_bang_cap'].search([])
    if EMPLOYEES and certificates and env['danh_sach_chung_chi_bang_cap'].search_count([]) <= 6:
        count = 0
        for employee in random.sample(EMPLOYEES, min(20, len(EMPLOYEES))):
            create('danh_sach_chung_chi_bang_cap', {
                'nhan_vien_id': employee.id,
                'chung_chi_bang_cap_id': random.choice(certificates).id,
            })
            count += 1
        result.append('chứng chỉ gán=%d' % count)
    return ', '.join(result) or 'đã có dữ liệu, bỏ qua'


def seed_demo_user():
    User = env['res.users'].sudo()
    user = User.search([('login', '=', 'binh.tt')], limit=1)
    if not user:
        groups = [env.ref('base.group_user').id]
        for xmlid in ('ttdn_security.group_role_hr', 'ttdn_security.group_role_payroll'):
            group = env.ref(xmlid, raise_if_not_found=False)
            if group:
                groups.append(group.id)
        user = User.create({
            'name': 'Trần Thị Bình',
            'login': 'binh.tt',
            'email': 'binh.tt@dnu.edu.vn',
            'password': 'admin',
            'group_ids': [(6, 0, groups)],
        })
    return 'user=%s' % user.login


def seed_delegations():
    if env['van_ban.delegation'].search_count([]) > 2:
        return 'đã có ủy quyền, bỏ qua'
    delegate = env['res.users'].sudo().search([('login', '=', 'binh.tt')], limit=1)
    if not delegate:
        return 'chưa có người được ủy quyền'
    admin = env.ref('base.user_admin')
    count = 0
    for index in range(3):
        start = TODAY - timedelta(days=5 + index * 20)
        create('van_ban.delegation', {
            'from_user_id': admin.id,
            'to_user_id': delegate.id,
            'date_from': start,
            'date_to': start + timedelta(days=30),
            'reason': random.choice(['Đi công tác', 'Nghỉ phép', 'Họp hội đồng cấp trường']),
            'state': pick_weighted('van_ban.delegation', 'state', [('active', 60), ('done', 25), ('cancel', 15)]),
            'active': True,
        })
        count += 1
    return 'ủy quyền=%d' % count


def seed_interactions():
    if env['qlkh.customer_interaction'].search_count([]) > 3:
        return 'đã có tương tác, bỏ qua'
    customers = env['qlkh.customer'].search([], limit=40)
    contents = [
        'Gọi điện giới thiệu giải pháp ERP, khách quan tâm gói văn thư.',
        'Gửi email báo giá, khách hẹn phản hồi trong tuần.',
        'Họp trực tiếp tại văn phòng khách hàng, demo phần mềm.',
        'Khách phản hồi cần bổ sung phụ lục hợp đồng.',
        'Chăm sóc sau bán, hỏi thăm tình hình sử dụng hệ thống.',
        'Xác nhận lịch triển khai và danh sách người dùng tham gia.',
    ]
    count = 0
    for customer in customers:
        for _ in range(random.randint(1, 3)):
            day = days_ago_weighted(120)
            create('qlkh.customer_interaction', {
                'customer_id': customer.id,
                'date': datetime.combine(day, time(random.randint(8, 17), random.choice([0, 15, 30, 45]))),
                'nhan_vien_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
                'type': pick_weighted('qlkh.customer_interaction', 'type', []),
                'status': pick_weighted('qlkh.customer_interaction', 'status', []),
                'sentiment_label': pick_weighted('qlkh.customer_interaction', 'sentiment_label', [('positive', 55), ('neutral', 30), ('negative', 15)]),
                'content': random.choice(contents),
                'note': '',
                'nps_score': random.choices([9, 10, 8, 7, 6, 5], weights=[30, 30, 20, 10, 5, 5])[0],
            })
            count += 1
    return 'tương tác=%d' % count


def seed_routing():
    if env['van_ban.routing'].search_count([]) > 2:
        return 'đã có quy trình, bỏ qua'
    stages = selection_keys('van_ban.routing', 'stage')
    count = 0
    for document in env['van_ban.document'].search([], limit=30):
        steps = random.randint(1, 3)
        for step in range(steps):
            create('van_ban.routing', {
                'document_id': document.id,
                'name': 'Bước %d: %s' % (step + 1, random.choice(['Tiếp nhận', 'Thẩm định', 'Phê duyệt', 'Lưu trữ'])),
                'assigned_to': random.choice(EMPLOYEES).id if EMPLOYEES else False,
                'date_deadline': TODAY + timedelta(days=random.randint(-5, 20)),
                'stage': random.choice(stages) if stages else False,
                'note': '',
            })
            count += 1
    return 'quy trình=%d' % count


def seed_versions():
    if env['van_ban.version'].search_count([]) > 2:
        return 'đã có phiên bản, bỏ qua'
    count = 0
    for document in env['van_ban.document'].search([], limit=20):
        for version in range(1, random.randint(2, 3)):
            create('van_ban.version', {
                'document_id': document.id,
                'version_no': 'v%d' % version,
                'created_date': datetime.combine(days_ago_weighted(90), time(9, 0)),
                'note': random.choice(['Bản đầu', 'Chỉnh sửa nội dung', 'Cập nhật phụ lục']),
                'file_name': 'van_ban_%d_v%d.pdf' % (document.id, version),
            })
            count += 1
    return 'phiên bản=%d' % count


def seed_lien_thong():
    if env['van_ban.lien_thong'].search_count([]) > 2:
        return 'đã có liên thông, bỏ qua'
    count = 0
    for document in env['van_ban.document'].search([], limit=20):
        if random.random() > 0.5:
            continue
        create('van_ban.lien_thong', {
            'document_id': document.id,
            'direction': pick_weighted('van_ban.lien_thong', 'direction', []),
            'partner': random.choice(AGENCIES),
            'endpoint': 'https://lienthong.demo.vn/api/v1/documents',
            'state': pick_weighted('van_ban.lien_thong', 'state', []),
            'payload': '{"so_ky_hieu": "%s"}' % (document.so_ky_hieu or ''),
        })
        count += 1
    return 'liên thông=%d' % count


def seed_timesheets():
    if env['nhan_su.bang_cong'].search_count([]) > 2:
        return 'đã có bảng công, bỏ qua'
    months = selection_keys('nhan_su.bang_cong', 'thang')
    count = 0
    for employee in random.sample(EMPLOYEES, min(20, len(EMPLOYEES))):
        for month in sorted(set(months[-2:] if len(months) >= 2 else months)):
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
            count += 1
    return 'bảng công=%d' % count


def seed_papers():
    if env['nhan_su.giay_to'].search_count([]) > 2:
        return 'đã có giấy tờ, bỏ qua'
    loai_keys = selection_keys('nhan_su.giay_to', 'loai')
    state_keys = selection_keys('nhan_su.giay_to', 'state')
    count = 0
    for employee in random.sample(EMPLOYEES, min(15, len(EMPLOYEES))):
        for _ in range(random.randint(1, 2)):
            issued = days_ago_weighted(700)
            create('nhan_su.giay_to', {
                'nhan_vien_id': employee.id,
                'loai': random.choice(loai_keys) if loai_keys else False,
                'so_giay_to': '%d/%d' % (random.randint(100, 999), issued.year),
                'ngay_cap': issued,
                'ngay_het_han': (issued + timedelta(days=random.choice([365, 730, 1825]))) if random.random() < 0.7 else False,
                'state': random.choice(state_keys) if state_keys else False,
                'ghi_chu': '',
            })
            count += 1
    return 'giấy tờ=%d' % count


def seed_dependents():
    if env['nhan_su.nguoi_phu_thuoc'].search_count([]) > 2:
        return 'đã có người phụ thuộc, bỏ qua'
    relations = selection_keys('nhan_su.nguoi_phu_thuoc', 'quan_he')
    count = 0
    for employee in random.sample(EMPLOYEES, min(12, len(EMPLOYEES))):
        if random.random() < 0.5:
            continue
        create('nhan_su.nguoi_phu_thuoc', {
            'nhan_vien_id': employee.id,
            'ho_ten': '%s %s' % (random.choice(HO), random.choice(TEN)),
            'quan_he': random.choice(relations) if relations else False,
            'ngay_sinh': date(random.randint(1955, 2015), random.randint(1, 12), random.randint(1, 28)),
            'tu_ngay': TODAY - timedelta(days=random.randint(30, 1500)),
            'ma_so_thue': ''.join(str(random.randint(0, 9)) for _ in range(10)),
        })
        count += 1
    return 'người phụ thuộc=%d' % count


def seed_onboarding():
    if env['nhan_su.onboarding'].search_count([]) > 2:
        return 'đã có hội nhập, bỏ qua'
    loai_keys = selection_keys('nhan_su.onboarding', 'loai')
    tasks_pool = ['Ký hợp đồng lao động', 'Cấp tài khoản email', 'Bàn giao thiết bị',
                  'Đào tạo quy trình', 'Cập nhật hồ sơ', 'Khám sức khỏe']
    count = 0
    for employee in random.sample(EMPLOYEES, min(10, len(EMPLOYEES))):
        onboarding = create('nhan_su.onboarding', {
            'nhan_vien_id': employee.id,
            'name': 'Hội nhập - %s' % employee.name,
            'loai': random.choice(loai_keys) if loai_keys else False,
            'date': days_ago_weighted(180),
            'state': pick_weighted('nhan_su.onboarding', 'state', [('draft', 20), ('progress', 40), ('done', 40)]),
        })
        for task_name in random.sample(tasks_pool, random.randint(2, 5)):
            create('nhan_su.onboarding.task', {
                'onboarding_id': onboarding.id,
                'name': task_name,
                'done': random.random() < 0.6,
                'responsible_id': random.choice(EMPLOYEES).id if EMPLOYEES else False,
                'deadline': TODAY + timedelta(days=random.randint(-10, 20)),
                'category': pick_weighted('nhan_su.onboarding.task', 'category', []),
            })
        count += 1
    return 'hội nhập=%d' % count


def seed_iot_products():
    result = []
    if env['qlkh.contract_product'].search_count([]) <= 2:
        products = [
            ('Cảm biến nhiệt độ kho lạnh IoT-T100', 'Cảm biến', 1_800_000, 2_500_000),
            ('Bộ gateway IoT-GW4', 'Thiết bị', 4_500_000, 6_200_000),
            ('Camera AI giám sát CA-200', 'Camera', 3_200_000, 4_800_000),
            ('Máy chấm công vân tay TA-50', 'Chấm công', 2_100_000, 3_200_000),
            ('Phần mềm quản lý văn bản (năm)', 'Phần mềm', 12_000_000, 18_000_000),
            ('Gói triển khai ERP', 'Dịch vụ', 25_000_000, 40_000_000),
        ]
        for name, category, cost, price in products:
            create('qlkh.contract_product', {
                'name': name,
                'category': category,
                'cost_price': cost,
                'list_price': price,
                'device_type': pick_weighted('qlkh.contract_product', 'device_type', []),
                'warranty': random.choice(['12 tháng', '24 tháng']),
                'connectivity': random.choice(['WiFi', '4G', 'Ethernet']),
            })
        result.append('sản phẩm=%d' % len(products))
    if env['iot_project_assignment'].search_count([]) <= 2 and EMPLOYEES:
        projects = ['Hệ thống IoT kho lạnh DNU', 'Camera AI giảng đường', 'Chấm công vân tay tòa A', 'ERP văn thư điện tử']
        for name in projects:
            create('iot_project_assignment', {
                'name': name,
                'nhan_vien_id': random.choice(EMPLOYEES).id,
                'role': random.choice(['Kỹ thuật viên', 'Trưởng nhóm', 'Tư vấn triển khai']),
                'date_start': TODAY - timedelta(days=random.randint(30, 300)),
                'date_end': TODAY + timedelta(days=random.randint(30, 300)),
                'description': 'Triển khai cho Trường Đại học Đại Nam',
            })
        result.append('dự án IoT=%d' % len(projects))
    return ', '.join(result) or 'đã có dữ liệu, bỏ qua'


def seed_quotation_lines():
    if env['qlkh.quotation.line'].search_count([]) > 2:
        return 'đã có dòng báo giá, bỏ qua'
    products = env['qlkh.contract_product'].search([])
    if not products:
        return 'chưa có sản phẩm'
    count = 0
    for quotation in env['qlkh.quotation'].search([], limit=30):
        for product in random.sample(products, min(len(products), random.randint(1, 3))):
            quantity = random.choice([1, 1, 2, 3, 5, 10])
            create('qlkh.quotation.line', {
                'quotation_id': quotation.id,
                'product_id': product.id,
                'product_name': product.name,
                'quantity': quantity,
                'unit_price': product.list_price,
                'vat_rate': random.choice([0, 8, 10]),
                'description': product.name,
            })
            count += 1
    return 'dòng báo giá=%d' % count


# ======================================================================
# Chạy
# ======================================================================
print('=== BẮT ĐẦU NẠP DỮ LIỆU MẪU ===')
run_block('don_vi/chuc_vu/chung_chi', seed_units)
run_block('nhan_vien', seed_employees)
run_block('khach_hang', seed_customer_data)
run_block('lead', seed_leads)
run_block('bao_gia/hop_dong', seed_quotations_contracts)
run_block('ticket/hoa_don', seed_tickets_invoices)
run_block('lich_hen/su_kien', seed_appointments_events)
run_block('thu_muc', seed_folders)
run_block('van_ban', seed_documents)
run_block('phe_duyet', seed_approvals)
run_block('nhan_su_nghiep_vu', seed_hr_records)
run_block('nguoi_dung_demo', seed_demo_user)
run_block('uy_quyen_duyet', seed_delegations)
run_block('lich_su_tuong_tac', seed_interactions)
run_block('quy_trinh_xu_ly', seed_routing)
run_block('phien_ban_van_ban', seed_versions)
run_block('lien_thong', seed_lien_thong)
run_block('bang_cong', seed_timesheets)
run_block('giay_to', seed_papers)
run_block('nguoi_phu_thuoc', seed_dependents)
run_block('hoi_nhap', seed_onboarding)
run_block('iot_san_pham', seed_iot_products)
run_block('dong_bao_gia', seed_quotation_lines)

# ======================================================================
# Kiểm tra sau khi nạp
# ======================================================================
print('=== KIỂM TRA SAU KHI NẠP ===')
checks = [
    ('hr.employee', []), ('qlkh.customer', []), ('qlkh.lead', []), ('qlkh.quotation', []),
    ('qlkh.contract', []), ('qlkh.ticket', []), ('qlkh.hoa_don', []), ('qlkh.appointment', []),
    ('qlkh.customer_interaction', []), ('qlkh.contract_product', []), ('qlkh.quotation.line', []),
    ('van_ban.document', []), ('van_ban_den', []), ('van_ban_di', []), ('van_ban.folder', []),
    ('van_ban.approval', []), ('van_ban.delegation', []), ('van_ban.routing', []),
    ('van_ban.version', []), ('van_ban.lien_thong', []),
    ('nhan_su.hop_dong', []), ('nhan_su.bang_luong', []), ('nhan_su.bang_cong', []),
    ('nhan_su.danh_gia', []), ('nhan_su.ho_so_dien_tu', []), ('nhan_su.giay_to', []),
    ('nhan_su.nguoi_phu_thuoc', []), ('nhan_su.onboarding', []), ('iot_project_assignment', []),
    ('calendar.event', []),
]
for model, domain in checks:
    try:
        total = env[model].sudo().search_count(domain)
        records = env[model].sudo().search(domain, limit=3)
        records.mapped('display_name')
        print('CHECK_OK   %-30s %d' % (model, total))
    except Exception as error:
        print('CHECK_FAIL %-30s %s' % (model, error))

helper = env['ttdn.overview.helper']
for method in ('get_overview_data', 'get_hr_dashboard_data', 'get_crm_dashboard_data',
               'get_van_ban_dashboard_data', 'get_folder_explorer_data'):
    try:
        data = helper.__getattribute__(method)()
        kpis = len(data.get('kpis') or []) if isinstance(data, dict) else 0
        print('HELPER_OK  %-28s kpis=%d' % (method, kpis))
    except Exception as error:
        print('HELPER_FAIL %-28s %s' % (method, error))
        traceback.print_exc()

print('=== XONG ===')
