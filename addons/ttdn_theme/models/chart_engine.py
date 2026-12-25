# -*- coding: utf-8 -*-
"""Bộ máy lọc ngày/danh mục và dựng biểu đồ dùng chung cho các dashboard TTDN.

Mọi phương thức chỉ đọc dữ liệu thật (sudo, read-only) và trả về dict thuần
(JSON) để OWL hiển thị. Không có số liệu giả: khi khoảng lọc không có bản ghi,
biểu đồ trả về dạng 'empty' kèm thông điệp rõ ràng.
"""
import logging
from collections import Counter, OrderedDict
from datetime import date, datetime, time, timedelta

from odoo import api, fields, models
from odoo.orm.domains import Domain

_logger = logging.getLogger(__name__)

GRANULARITIES = ('day', 'month', 'year')
GRANULARITY_LABELS = {'day': 'ngày', 'month': 'tháng', 'year': 'năm'}
MAX_BUCKETS = {'day': 45, 'month': 24, 'year': 8}
NEUTRAL_COLOR = '#94A3B8'

STATUS_TONES = {
    'draft': 'muted', 'nhap': 'muted', 'archived': 'muted', 'moi': 'warning',
    'to_approve': 'warning', 'pending': 'warning', 'cho_duyet': 'warning',
    'sap_het_han': 'warning', 'sap_ky_hd': 'warning', 'cho_khach': 'warning',
    'dam_phan': 'warning', 'manager_eval': 'warning', 'cao': 'warning',
    'to_process': 'warning', 'high': 'warning', 'self_eval': 'info',
    'da_gui': 'info', 'da_xem': 'info', 'published': 'info', 'da_phat_hanh': 'info',
    'dang_xu_ly': 'info', 'dang_tu_van': 'info', 'in_progress': 'info',
    'trung_binh': 'info', 'medium': 'info', 'confirmed': 'info', 'tiem_nang': 'info',
    'da_xac_thuc': 'info', 'lien_he': 'info', 'du_dieu_kien': 'info',
    'da_gui_bao_gia': 'info', 'neutral': 'info', 'approved': 'success',
    'da_duyet': 'success', 'running': 'success', 'hieu_luc': 'success',
    'paid': 'success', 'da_thanh_toan': 'success', 'hoan_thanh': 'success',
    'da_ky': 'success', 'thanh_cong': 'success', 'chap_nhan': 'success',
    'hoan_tat': 'success', 'da_giai_quyet': 'success', 'da_xu_ly': 'success',
    'done': 'success', 'success': 'success', 'da_xac_nhan': 'success',
    'khen_thuong': 'success', 'valid': 'success', 'positive': 'success',
    'thang': 'success', 'da_thuc_hien': 'success', 'rejected': 'danger',
    'tu_choi': 'danger', 'that_bai': 'danger', 'huy': 'danger', 'expired': 'danger',
    'het_han': 'danger', 'ky_luat': 'danger', 'khan_cap': 'danger',
    'failed': 'danger', 'cancelled': 'danger', 'negative': 'danger',
    'thua': 'danger', 'luu_tru': 'muted', 'dong': 'muted', 'khong': 'muted',
    'thap': 'muted', 'low': 'muted', 'terminated': 'muted',
}
CHART_TONE_COLORS = {
    'success': '#16A34A', 'warning': '#D97706', 'danger': '#DC2626',
    'info': '#2563EB', 'muted': '#64748B',
}
CHART_PALETTE = [
    '#2563EB', '#16A34A', '#D97706', '#DC2626', '#7C3AED',
    '#0EA5E9', '#64748B', '#DB2777', '#14B8A6', '#F59E0B',
]


def dom_and(*domains):
    """Giao (AND) nhiều domain, giữ đúng độ ưu tiên tiền tố."""
    items = [Domain(d) for d in domains if d is not None]
    return list(Domain.AND(items)) if items else []


def dom_or(*domains):
    """Hợp (OR) nhiều domain."""
    items = [Domain(d) for d in domains if d is not None]
    return list(Domain.OR(items)) if items else []


class ChartEngineMixin:
    """Mixin dùng chung: lọc, gom nhóm, dựng payload biểu đồ."""

    # ------------------------------------------------------------------
    # Bộ lọc: ngày (ngày/tháng/năm) + danh mục + chiều nhóm theo thẻ
    # ------------------------------------------------------------------
    @api.model
    def _today(self):
        return fields.Date.context_today(self)

    @api.model
    def _to_date(self, value):
        if not value:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        try:
            return date.fromisoformat(str(value)[:10])
        except Exception:
            return None

    @api.model
    def _as_date(self, value):
        if not value:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        return self._to_date(value)

    @api.model
    def _parse_filters(self, filters=None):
        raw = dict(filters or {})
        today = self._today()
        gran = raw.get('granularity')
        if gran not in GRANULARITIES:
            gran = 'month'
        dfrom = self._to_date(raw.get('date_from'))
        dto = self._to_date(raw.get('date_to'))
        if not dto:
            dto = today
        if not dfrom:
            if gran == 'day':
                dfrom = dto - timedelta(days=13)
            elif gran == 'month':
                dfrom = date(dto.year, 1, 1)
            else:
                dfrom = date(dto.year - 4, 1, 1)
        if dfrom > dto:
            dfrom, dto = dto, dfrom
        note = ''
        if gran == 'day':
            limit = MAX_BUCKETS['day'] - 1
            if (dto - dfrom).days > limit:
                dfrom = dto - timedelta(days=limit)
                note = 'Khoảng ngày quá dài cho chế độ Ngày — đang hiển thị %d ngày gần nhất.' % MAX_BUCKETS['day']
        elif gran == 'month':
            months = (dto.year - dfrom.year) * 12 + (dto.month - dfrom.month) + 1
            if months > MAX_BUCKETS['month']:
                y, m = dto.year, dto.month - (MAX_BUCKETS['month'] - 1)
                while m <= 0:
                    m += 12
                    y -= 1
                dfrom = date(y, m, 1)
                note = 'Khoảng tháng quá dài — đang hiển thị %d tháng gần nhất.' % MAX_BUCKETS['month']
        else:
            years = dto.year - dfrom.year + 1
            if years > MAX_BUCKETS['year']:
                dfrom = date(dto.year - MAX_BUCKETS['year'] + 1, 1, 1)
                note = 'Khoảng năm quá dài — đang hiển thị %d năm gần nhất.' % MAX_BUCKETS['year']
        raw_cat = dict(raw.get('category') or {})
        for key in list(raw.keys()):
            if key not in ('granularity', 'date_from', 'date_to', 'category', 'dims') and key not in raw_cat:
                raw_cat[key] = raw[key]
        cats = {}
        for key, value in raw_cat.items():
            if value in (None, ''):
                cats[str(key)] = 'all'
            else:
                cats[str(key)] = str(value)
        dims = {}
        for key, value in dict(raw.get('dims') or {}).items():
            if value:
                dims[str(key)] = str(value)
        return {
            'granularity': gran, 'date_from': dfrom, 'date_to': dto,
            'note': note, 'category': cats, 'dims': dims,
        }

    @api.model
    def _validated_filters(self, filters, categories):
        """Chuẩn hóa bộ lọc và loại bỏ giá trị danh mục không hợp lệ."""
        f = self._parse_filters(filters)
        cats = f.setdefault('category', {})
        for cat in categories or []:
            valid = {str(option.get('value')) for option in cat.get('options') or []}
            value = str(cats.get(cat['key']) or 'all')
            if valid and value not in valid:
                value = 'all'
            cats[cat['key']] = value
        return f

    @api.model
    def _cat(self, f, key, default='all'):
        return (f.get('category') or {}).get(key) or default

    @api.model
    def _choice(self, value):
        """'all'/None -> None (không lọc); 'none' -> False; số -> int; còn lại giữ chuỗi."""
        if value in (None, '', 'all'):
            return None
        if value == 'none':
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return value
        text = str(value)
        if text.isdigit():
            return int(text)
        return text

    @api.model
    def _dim_choice(self, f, card_key):
        return (f.get('dims') or {}).get(card_key)

    @api.model
    def _presets(self, granularity, today=None):
        today = today or self._today()
        iso = lambda d: d.isoformat()
        if granularity == 'day':
            return [
                {'key': '7d', 'label': '7 ngày', 'from': iso(today - timedelta(days=6)), 'to': iso(today)},
                {'key': '14d', 'label': '14 ngày', 'from': iso(today - timedelta(days=13)), 'to': iso(today)},
                {'key': '30d', 'label': '30 ngày', 'from': iso(today - timedelta(days=29)), 'to': iso(today)},
            ]
        if granularity == 'month':
            month_start = today.replace(day=1)
            q_month = ((today.month - 1) // 3) * 3 + 1
            sy, sm = today.year, today.month - 5
            while sm <= 0:
                sm += 12
                sy -= 1
            return [
                {'key': 'this_month', 'label': 'Tháng này', 'from': iso(month_start), 'to': iso(today)},
                {'key': 'this_quarter', 'label': 'Quý này', 'from': iso(date(today.year, q_month, 1)), 'to': iso(today)},
                {'key': '6m', 'label': '6 tháng', 'from': iso(date(sy, sm, 1)), 'to': iso(today)},
                {'key': 'this_year', 'label': 'Năm nay', 'from': iso(date(today.year, 1, 1)), 'to': iso(today)},
            ]
        return [
            {'key': '3y', 'label': '3 năm', 'from': iso(date(today.year - 2, 1, 1)), 'to': iso(today)},
            {'key': '5y', 'label': '5 năm', 'from': iso(date(today.year - 4, 1, 1)), 'to': iso(today)},
        ]

    @api.model
    def _filterbar(self, f, categories=None, today=None):
        today = today or self._today()
        gran = f['granularity']
        presets = self._presets(gran, today)
        active = ''
        for preset in presets:
            if preset['from'] == f['date_from'].isoformat() and preset['to'] == f['date_to'].isoformat():
                active = preset['key']
                break
        cat_out = []
        for cat in categories or []:
            value = (f.get('category') or {}).get(cat['key'], 'all') or 'all'
            values = {str(opt['value']) for opt in cat['options']}
            if str(value) not in values:
                value = 'all'
            cat_out.append({
                'key': cat['key'], 'label': cat['label'], 'value': str(value),
                'options': cat['options'],
            })
        return {
            'granularity': gran,
            'date_from': f['date_from'].isoformat(),
            'date_to': f['date_to'].isoformat(),
            'range_label': '%s – %s' % (f['date_from'].strftime('%d/%m/%Y'), f['date_to'].strftime('%d/%m/%Y')),
            'note': f.get('note') or '',
            'granularities': [
                {'value': 'day', 'label': 'Ngày'},
                {'value': 'month', 'label': 'Tháng'},
                {'value': 'year', 'label': 'Năm'},
            ],
            'presets': presets,
            'active_preset': active,
            'categories': cat_out,
            'dims': dict(f.get('dims') or {}),
        }

    @api.model
    def _selection_options(self, model, field_name, all_label='Tất cả'):
        labels = self._labels(model, field_name)
        options = [{'value': 'all', 'label': all_label}]
        for key, label in labels.items():
            options.append({'value': str(key), 'label': label})
        return options

    @api.model
    def _m2o_options(self, model, all_label='Tất cả', none_label=False, order='id'):
        options = [{'value': 'all', 'label': all_label}]
        try:
            for record in self.env[model].sudo().search([], order=order):
                options.append({'value': str(record.id), 'label': record.display_name or str(record.id)})
        except Exception:
            pass
        if none_label:
            options.append({'value': 'none', 'label': none_label})
        return options

    @api.model
    def _char_options(self, model, field_name, all_label='Tất cả'):
        options = [{'value': 'all', 'label': all_label}]
        values = []
        try:
            groups = self.env[model].sudo()._read_group([(field_name, '!=', False)], [field_name], ['__count'])
            values = sorted({key for key, _count in groups if key})
        except Exception:
            values = []
        for value in values:
            options.append({'value': str(value), 'label': str(value)})
        return options

    @api.model
    def _dim(self, key, label, path=None, **kwargs):
        dim = {'key': key, 'label': label, 'path': path or key}
        dim.update(kwargs)
        return dim

    # ------------------------------------------------------------------
    # Khoảng thời gian & chia bucket
    # ------------------------------------------------------------------
    @api.model
    def _date_field_domain(self, model, field_name, dfrom, dto):
        if not field_name or not dfrom or not dto:
            return []
        field = self.env[model]._fields.get(field_name) if model in self.env else None
        if field is not None and field.type == 'datetime':
            return [
                (field_name, '>=', datetime.combine(dfrom, time.min)),
                (field_name, '<', datetime.combine(dto + timedelta(days=1), time.min)),
            ]
        return [(field_name, '>=', dfrom), (field_name, '<=', dto)]

    @api.model
    def _range_domain(self, model, field_name, f, *extra):
        return dom_and(self._date_field_domain(model, field_name, f['date_from'], f['date_to']), *extra)

    @api.model
    def _bucket_list(self, f):
        gran, dfrom, dto = f['granularity'], f['date_from'], f['date_to']
        ref_year = dto.year
        out = []
        if gran == 'day':
            cur = dfrom
            while cur <= dto:
                out.append({'label': cur.strftime('%d/%m'), 'from': cur, 'to': cur, 'start': cur})
                cur += timedelta(days=1)
        elif gran == 'month':
            cur = dfrom.replace(day=1)
            last = dto.replace(day=1)
            while cur <= last:
                nxt = (cur + timedelta(days=32)).replace(day=1)
                end = nxt - timedelta(days=1)
                label = 'T%d' % cur.month + ('' if cur.year == ref_year else '/%02d' % (cur.year % 100))
                out.append({'label': label, 'from': max(cur, dfrom), 'to': min(end, dto), 'start': cur})
                cur = nxt
        else:
            for year in range(dfrom.year, dto.year + 1):
                out.append({
                    'label': str(year),
                    'from': max(date(year, 1, 1), dfrom),
                    'to': min(date(year, 12, 31), dto),
                    'start': date(year, 1, 1),
                })
        return out

    @api.model
    def _bucket_key(self, day, gran):
        day = self._as_date(day)
        if not day:
            return None
        if gran == 'day':
            return day
        if gran == 'month':
            return (day.year, day.month)
        return day.year

    @api.model
    def _bucket_actions(self, model, field_name, f, cat_domain=None, extra=None):
        """Trả về list action mở danh sách đã lọc theo từng bucket thời gian."""
        out = []
        for bucket in self._bucket_list(f):
            dom = dom_and(
                self._date_field_domain(model, field_name, bucket['from'], bucket['to']),
                cat_domain or [], extra or [],
            )
            out.append(self._list_action(model, dom))
        return out

    @api.model
    def _periods_between(self, dfrom, dto):
        out = []
        y, m = dfrom.year, dfrom.month
        while (y, m) <= (dto.year, dto.month):
            out.append((y, m))
            m += 1
            if m > 12:
                m = 1
                y += 1
        return out

    @api.model
    def _period_domain(self, dfrom, dto, year_field='nam', month_field='thang'):
        periods = self._periods_between(dfrom, dto)
        if not periods:
            return [('id', '=', 0)]
        return dom_or(*[[(year_field, '=', y), (month_field, '=', str(m))] for y, m in periods])

    @api.model
    def _payroll_day(self, rec):
        try:
            return date(int(rec.get('nam') or 0), int(rec.get('thang') or 1), 1)
        except Exception:
            return None

    @api.model
    def _eval_day(self, rec):
        try:
            year = int(rec.get('nam') or 0)
            if not year:
                return None
            ky = rec.get('ky') or 'nam'
            if ky == 'thang':
                return date(year, max(1, min(12, int(rec.get('thang') or 1))), 1)
            if ky == 'quy':
                return date(year, max(1, min(12, (int(rec.get('quy') or 1) - 1) * 3 + 1)), 1)
            return date(year, 1, 1)
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Đọc dữ liệu & phân giải đường dẫn danh mục
    # ------------------------------------------------------------------
    @api.model
    def _read(self, model, domain, fields_list):
        if not model or model not in self.env:
            return []
        names = list(OrderedDict.fromkeys(fields_list))
        try:
            model_fields = self.env[model]._fields
            names = [name for name in names if name in model_fields] or ['id']
            return self.env[model].sudo().search_read(domain or [], names)
        except Exception as exc:
            _logger.warning('ttdn chart read %s failed: %s', model, exc)
            return []

    @api.model
    def _name_map(self, model, ids):
        uniq = list({i for i in ids if i})
        if not uniq or model not in self.env:
            return {}
        try:
            return {
                row['id']: row['display_name']
                for row in self.env[model].sudo().browse(uniq).read(['display_name'])
            }
        except Exception:
            return {}

    @api.model
    def _dim_pairs(self, model, recs, path):
        """Với mỗi bản ghi (dict) trả về (giá trị kỹ thuật, nhãn hiển thị) theo path."""
        parts = [p for p in (path or '').split('.') if p]
        if not parts or not recs:
            return []
        values = [rec.get(parts[0]) for rec in recs]
        cur_model = model
        for index, part in enumerate(parts):
            field = self.env[cur_model]._fields.get(part) if cur_model in self.env else None
            if field is None:
                return [(False, 'Chưa phân bổ')] * len(recs)
            if index == len(parts) - 1:
                if field.type == 'many2one':
                    ids = [v[0] if isinstance(v, (list, tuple)) else v for v in values]
                    names = self._name_map(field.comodel_name, ids)
                    return [
                        (vid, names.get(vid, '#' + str(vid))) if vid else (False, 'Chưa phân bổ')
                        for vid in ids
                    ]
                if field.type == 'selection':
                    labels = dict(field.selection or [])
                    return [
                        (False, 'Chưa phân bổ') if v in (False, None, '') else (v, labels.get(v, str(v)))
                        for v in values
                    ]
                return [
                    (False, 'Chưa phân bổ') if v in (False, None, '') else (v, str(v))
                    for v in values
                ]
            if field.type != 'many2one':
                return [(False, 'Chưa phân bổ')] * len(recs)
            ids = [v[0] if isinstance(v, (list, tuple)) else v for v in values]
            comodel = field.comodel_name
            nxt = parts[index + 1]
            if nxt not in self.env[comodel]._fields:
                return [(False, 'Chưa phân bổ')] * len(recs)
            mapped = {}
            uniq = list({vid for vid in ids if vid})
            if uniq:
                try:
                    for row in self.env[comodel].sudo().browse(uniq).read([nxt]):
                        mapped[row['id']] = row.get(nxt)
                except Exception:
                    mapped = {}
            values = [mapped.get(vid) if vid else False for vid in ids]
            cur_model = comodel
        return []

    @api.model
    def _dim_label(self, dim, tech, label):
        override = (dim.get('labels') or {}).get(str(tech))
        if override is not None:
            return override
        if dim.get('describe_model') and isinstance(tech, str) and tech in self.env:
            try:
                return self.env[tech]._description or label
            except Exception:
                return label
        return label

    @api.model
    def _groups_from_recs(self, recs, model, dim, limit=None):
        path = dim.get('path') or dim['key']
        pairs = self._dim_pairs(model, recs, path)
        groups = OrderedDict()
        for tech, label in pairs:
            label = self._dim_label(dim, tech, label)
            group = groups.get(label)
            if group is None:
                group = groups[label] = {
                    'label': label, 'value': 0, 'tech': tech, 'path': path,
                }
            group['value'] += 1
        items = list(groups.values())
        order = dim.get('order')
        if order:
            pos = {str(t): i for i, t in enumerate(order)}
            items.sort(key=lambda it: (pos.get(str(it['tech']), len(pos)), -it['value'], it['label']))
        else:
            items.sort(key=lambda it: (-it['value'], it['label']))
        if limit and len(items) > limit:
            head, tail = items[:limit], items[limit:]
            items = head + [{
                'label': 'Khác (%d)' % len(tail),
                'value': sum(t['value'] for t in tail),
                'tech': None, 'path': path, 'is_other': True,
            }]
        return items

    @api.model
    def _group_color(self, tech, index, semantic=False, used=None):
        color = None
        if semantic and isinstance(tech, str):
            tone = self._tone(tech)
            if tech in STATUS_TONES or tone != 'muted':
                color = CHART_TONE_COLORS.get(tone)
        if not color:
            color = CHART_PALETTE[index % len(CHART_PALETTE)]
        if used is not None:
            if color in used:
                color = next((c for c in CHART_PALETTE if c not in used), color)
            used.add(color)
        return color

    # ------------------------------------------------------------------
    # Định dạng số liệu
    # ------------------------------------------------------------------
    @api.model
    def _trim_num(self, text):
        text = text.rstrip('0').rstrip('.') if '.' in text else text
        return text.replace('.', ',')

    @api.model
    def _short_money(self, amount):
        amount = amount or 0.0
        sign = '-' if amount < 0 else ''
        value = abs(amount)
        if value >= 1e9:
            text = self._trim_num('%.2f' % (value / 1e9)) + ' tỷ'
        elif value >= 1e6:
            text = self._trim_num('%.1f' % (value / 1e6)) + ' tr'
        elif value >= 1e5:
            text = self._trim_num('%.0f' % (value / 1e3)) + ' ng'
        else:
            text = '{:,.0f}'.format(value).replace(',', '.') + ' ₫'
        return sign + text

    @api.model
    def _axis_number(self, value):
        try:
            value = float(value or 0)
        except Exception:
            return '0'
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return ('%.1f' % value).rstrip('0').rstrip('.').replace('.', ',')

    @api.model
    def _list_action(self, model, domain=None, view='list'):
        return {'model': model, 'domain': domain or [], 'view': view}

    @api.model
    def _form_action(self, model, res_id):
        return {'model': model, 'view': 'form', 'resId': res_id, 'domain': []}

    # ------------------------------------------------------------------
    # Thẻ dạng thanh ngang (bars)
    # ------------------------------------------------------------------
    @api.model
    def _bars_from_rows(self, key, title, rows, *, span=4, sub='', money=False,
                        msg=None, footer=None, link=None, dims=None, dim=None):
        dims = dims or []
        if not rows:
            return self._card(
                title, sub, span=span, type_='empty', key=key, dims=dims, dim=dim, link=link,
                message=msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        max_value = max(row['value'] for row in rows) or 1
        used = set()
        out = []
        for index, row in enumerate(rows):
            color = row.get('color')
            if color:
                used.add(color)
            else:
                color = self._group_color(
                    row.get('tech'), index, bool(row.get('semantic')), used,
                )
            out.append({
                'label': row['label'],
                'value': row['value'],
                'display': row.get('display') or (self._short_money(row['value']) if money else row['value']),
                'pct': max(2, round(row['value'] * 100 / max_value)) if row['value'] else 0,
                'color': color,
                'action': row.get('action'),
            })
        return self._card(
            title, sub, span=span, type_='bars', rows=out, key=key, footer=footer,
            link=link, dims=dims, dim=dim,
        )

    @api.model
    def _bar_card(self, key, title, model, domain, f, dims, *, span=4, limit=6,
                  money=False, sub=None, action_domain=None, msg=None, footer=None,
                  link=None, semantic=False):
        dims = [dim for dim in dims if dim]
        active = self._dim_choice(f, key)
        dim = next((d for d in dims if d['key'] == active), None) or dims[0]
        top = (dim.get('path') or dim['key']).split('.')[0]
        recs = self._read(model, domain, [top])
        items = self._groups_from_recs(recs, model, dim, limit=limit) if recs else []
        base = action_domain if action_domain is not None else domain
        rows = []
        for item in items:
            if item.get('is_other'):
                rows.append({'label': item['label'], 'value': item['value'], 'color': NEUTRAL_COLOR, 'action': None})
                continue
            rows.append({
                'label': item['label'],
                'value': item['value'],
                'tech': item['tech'],
                'semantic': semantic or bool(dim.get('semantic')),
                'action': self._list_action(model, dom_and(base, [(item['path'], '=', item['tech'])])),
            })
        options = [{'key': d['key'], 'label': d['label']} for d in dims]
        card_sub = sub if sub is not None else '· %d bản ghi' % len(recs)
        return self._bars_from_rows(
            key, title, rows, span=span, sub=card_sub, money=money, msg=msg, footer=footer,
            link=link, dims=options if len(options) > 1 else [], dim=dim['key'],
        )

    # ------------------------------------------------------------------
    # Thẻ dạng donut (tỷ trọng)
    # ------------------------------------------------------------------
    @api.model
    def _donut_card(self, key, title, model, domain, f, dims, *, span=4, limit=7,
                    money=False, sub=None, action_domain=None, msg=None, footer=None,
                    link=None, center_label='bản ghi'):
        dims = [dim for dim in dims if dim]
        active = self._dim_choice(f, key)
        dim = next((d for d in dims if d['key'] == active), None) or dims[0]
        top = (dim.get('path') or dim['key']).split('.')[0]
        recs = self._read(model, domain, [top])
        items = self._groups_from_recs(recs, model, dim, limit=limit) if recs else []
        base = action_domain if action_domain is not None else domain
        total = sum(item['value'] for item in items)
        options = [{'key': d['key'], 'label': d['label']} for d in dims]
        card_sub = sub if sub is not None else '· %d bản ghi' % len(recs)
        if not items or not total:
            return self._card(
                title, card_sub, span=span, type_='empty', key=key, dims=options if len(options) > 1 else [],
                dim=dim['key'], link=link, message=msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        used = set()
        segments = []
        for index, item in enumerate(items):
            if item.get('is_other'):
                color = NEUTRAL_COLOR
                action = None
            else:
                color = self._group_color(item['tech'], index, bool(dim.get('semantic')), used)
                action = self._list_action(model, dom_and(base, [(item['path'], '=', item['tech'])]))
            segments.append({
                'label': item['label'],
                'value': item['value'],
                'display': self._short_money(item['value']) if money else item['value'],
                'pct': round(item['value'] * 100 / total, 1) if total else 0,
                'color': color,
                'action': action,
            })
        return self._card(
            title, card_sub, span=span, type_='donut', segments=segments, total=total,
            centerValue=self._short_money(total) if money else total,
            centerLabel=center_label, key=key, dims=options if len(options) > 1 else [],
            dim=dim['key'], footer=footer, link=link,
        )

    # ------------------------------------------------------------------
    # Chuỗi thời gian: cột đơn (columns) / đường (line)
    # ------------------------------------------------------------------
    @api.model
    def _time_points(self, f, pairs):
        buckets = self._bucket_list(f)
        gran = f['granularity']
        index = {self._bucket_key(b['start'], gran): i for i, b in enumerate(buckets)}
        values = [0.0] * len(buckets)
        for day, value in pairs:
            day = self._as_date(day)
            if not day:
                continue
            pos = index.get(self._bucket_key(day, gran))
            if pos is not None:
                values[pos] += value or 0
        return [(buckets[i], values[i]) for i in range(len(buckets))]

    @api.model
    def _time_series_card(self, card_type, key, title, points, f, *, span=8,
                          color='#2563EB', money=False, sub=None, action_fn=None,
                          msg=None, footer=None, link=None, dims=None, dim=None):
        """points: list {'day': date, 'value': number}; action_fn(bucket) -> action."""
        pairs = [(p.get('day'), p.get('value') or 0) for p in points]
        series = self._time_points(f, pairs)
        values = [value for _bucket, value in series]
        max_value = max(values or [0])
        total = sum(values)
        dims = dims or []
        if not max_value:
            return self._card(
                title, sub or '', span=span, type_='empty', key=key, dims=dims, dim=dim, link=link,
                message=msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        out_points = []
        for bucket, value in series:
            display = self._short_money(value) if money else value
            out_points.append({
                'label': bucket['label'],
                'value': value,
                'display': display,
                'pct': round(value * 100 / max_value, 1) if value else 0,
                'action': action_fn(bucket) if action_fn else None,
                'tooltip': '%s: %s' % (bucket['label'], display),
            })
        if sub is None:
            sub = '· Tổng %s' % (self._short_money(total) if money else total)
        mid_value = max_value / 2.0
        axis = {
            'max': self._short_money(max_value) if money else self._axis_number(max_value),
            'mid': self._short_money(mid_value) if money else self._axis_number(mid_value),
        }
        return self._card(
            title, sub, span=span, type_=card_type, points=out_points, color=color, key=key,
            axis=axis, dims=dims, dim=dim, footer=footer, link=link,
        )

    # ------------------------------------------------------------------
    # Cột xếp chồng theo thời gian (stacked)
    # ------------------------------------------------------------------
    @api.model
    def _dim_series_data(self, model, recs, dim, day_fn, *, date_field=None,
                         cat_domain=None, range_domain=None, value_fn=None, limit=6):
        """Gom bản ghi thành series (theo chiều danh mục) + entries theo ngày."""
        path = dim.get('path') or dim['key']
        pairs = self._dim_pairs(model, recs, path)
        groups = OrderedDict()
        for rec, (tech, label) in zip(recs, pairs):
            raw_day = rec.get(day_fn) if isinstance(day_fn, str) else day_fn(rec)
            day = self._as_date(raw_day)
            if not day:
                continue
            label = self._dim_label(dim, tech, label)
            group = groups.get(label)
            if group is None:
                group = groups[label] = {'label': label, 'tech': tech, 'total': 0.0, 'entries': []}
            value = value_fn(rec) if value_fn else 1
            value = value or 0
            group['total'] += value
            group['entries'].append((day, value))
        items = list(groups.values())
        order = dim.get('order')
        if order:
            pos = {str(t): i for i, t in enumerate(order)}
            items.sort(key=lambda g: (pos.get(str(g['tech']), len(pos)), -g['total'], g['label']))
        else:
            items.sort(key=lambda g: (-g['total'], g['label']))
        if limit and len(items) > limit:
            head, tail = items[:limit], items[limit:]
            items = head + [{
                'label': 'Khác (%d)' % len(tail), 'tech': None,
                'total': sum(g['total'] for g in tail),
                'entries': [entry for g in tail for entry in g['entries']],
                'is_other': True,
            }]
        used = set()
        series_defs, entries = [], []
        for index, group in enumerate(items):
            if not group['entries']:
                continue
            if group.get('is_other'):
                skey, extra, color, clickable = 'other', None, NEUTRAL_COLOR, False
            else:
                skey = str(group['tech'])
                extra = [(path, '=', group['tech'])]
                color = self._group_color(group['tech'], index, bool(dim.get('semantic')), used)
                clickable = True
            series_defs.append({
                'key': skey, 'label': group['label'], 'color': color, 'clickable': clickable,
                'model': model, 'date_field': date_field, 'extra_domain': extra,
                'base_domain': cat_domain or [],
                'range_domain': range_domain if range_domain is not None else (cat_domain or []),
            })
            for day, value in group['entries']:
                if value:
                    entries.append({'day': day, 'series': skey, 'value': value})
        return series_defs, entries

    @api.model
    def _stacked_card(self, key, title, series_defs, entries, f, *, span=8,
                      money=False, sub=None, msg=None, footer=None, link=None,
                      dims=None, dim=None):
        buckets = self._bucket_list(f)
        gran = f['granularity']
        index = {self._bucket_key(b['start'], gran): i for i, b in enumerate(buckets)}
        totals = [0.0] * len(buckets)
        cells = {}
        series_totals = Counter()
        for entry in entries:
            pos = index.get(self._bucket_key(entry.get('day'), gran))
            if pos is None:
                continue
            value = entry.get('value') or 0
            if not value:
                continue
            skey = entry['series']
            cells[(pos, skey)] = cells.get((pos, skey), 0.0) + value
            totals[pos] += value
            series_totals[skey] += value
        max_total = max(totals or [0])
        axis = {
            'max': self._short_money(max_total) if money else self._axis_number(max_total),
            'mid': self._short_money(max_total / 2.0) if money else self._axis_number(max_total / 2.0),
        }
        dims = dims or []
        if not max_total:
            return self._card(
                title, sub or '', span=span, type_='empty', key=key, dims=dims, dim=dim, link=link,
                message=msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        active = [s for s in series_defs if series_totals.get(s['key'], 0)]

        def action_for(sdef, bucket=None):
            if not sdef.get('clickable', True) or not sdef.get('model'):
                return None
            if bucket is not None:
                base = self._date_field_domain(sdef['model'], sdef.get('date_field'), bucket['from'], bucket['to'])
                domain = dom_and(base, sdef.get('base_domain') or [], sdef.get('extra_domain') or [])
            else:
                domain = dom_and(sdef.get('range_domain') or [], sdef.get('extra_domain') or [])
            return self._list_action(sdef['model'], domain)

        series_out = []
        for sdef in active:
            item = {
                'key': sdef['key'], 'label': sdef['label'], 'color': sdef.get('color') or NEUTRAL_COLOR,
                'value': series_totals.get(sdef['key'], 0),
                'display': self._short_money(series_totals.get(sdef['key'], 0)) if money else series_totals.get(sdef['key'], 0),
                'action': action_for(sdef),
            }
            series_out.append(item)
        models = {s.get('model') for s in active}
        date_fields = {s.get('date_field') for s in active}
        col_clickable = len(models) == 1 and len(date_fields) == 1 and all(
            s.get('clickable', True) for s in active
        )
        first = active[0] if active else {}
        common_base = list(first.get('base_domain') or [])
        if any(list(s.get('base_domain') or []) != common_base for s in active):
            common_base = []
        columns = []
        for i, bucket in enumerate(buckets):
            total = totals[i]
            segments, col_action = [], None
            if total:
                for sdef in active:
                    value = cells.get((i, sdef['key']), 0.0)
                    if not value:
                        continue
                    segments.append({
                        'key': sdef['key'], 'label': sdef['label'], 'value': value,
                        'display': self._short_money(value) if money else value,
                        'pct': round(value * 100 / total, 1),
                        'color': sdef.get('color') or NEUTRAL_COLOR,
                        'action': action_for(sdef, bucket),
                    })
                if col_clickable and first.get('model') and first.get('date_field'):
                    base = self._date_field_domain(first['model'], first.get('date_field'), bucket['from'], bucket['to'])
                    col_action = self._list_action(first['model'], dom_and(base, common_base))
            columns.append({
                'label': bucket['label'], 'total': total,
                'display_total': self._short_money(total) if money else total,
                'pct': round(total * 100 / max_total, 1) if total else 0,
                'segments': segments, 'action': col_action,
            })
        if sub is None:
            sub = '· Tổng %s' % (self._short_money(sum(totals)) if money else sum(totals))
        return self._card(
            title, sub, span=span, type_='stacked', series=series_out, columns=columns,
            axis=axis, key=key, dims=dims, dim=dim, footer=footer, link=link,
        )

    @api.model
    def _stacked_dim_card(self, key, title, model, domain, f, dim_def, day_fn, *,
                          date_field=None, cat_domain=None, range_domain=None,
                          value_fn=None, series_limit=6, span=8, money=False,
                          sub=None, msg=None, footer=None, link=None,
                          dims=None, dim=None, empty_msg=None, extra_fields=None):
        """Tiện ích: đọc dữ liệu rồi dựng thẻ stacked theo một chiều danh mục."""
        top = (dim_def.get('path') or dim_def['key']).split('.')[0]
        read_fields = list(extra_fields or []) + [top]
        if isinstance(day_fn, str):
            read_fields.append(day_fn)
        records = self._read(model, domain, read_fields)
        if not records:
            dims = dims or []
            return self._card(
                title, sub or '', span=span, type_='empty', key=key, dims=dims, dim=dim, link=link,
                message=empty_msg or msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        series, entries = self._dim_series_data(
            model, records, dim_def, day_fn, date_field=date_field, cat_domain=cat_domain,
            range_domain=range_domain, value_fn=value_fn, limit=series_limit,
        )
        return self._stacked_card(
            key, title, series, entries, f, span=span, money=money, sub=sub, msg=empty_msg or msg,
            footer=footer, link=link, dims=dims, dim=dim,
        )

    @api.model
    def _dim_options(self, dims):
        return [{'key': d['key'], 'label': d['label']} for d in dims if d]

    @api.model
    def _pick_dim(self, f, key, dims):
        dims = [d for d in dims if d]
        active = self._dim_choice(f, key)
        dim = next((d for d in dims if d['key'] == active), None) or dims[0]
        options = self._dim_options(dims) if len(dims) > 1 else []
        return dim, options

