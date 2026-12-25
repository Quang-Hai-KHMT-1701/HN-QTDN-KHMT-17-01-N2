# -*- coding: utf-8 -*-
"""Dữ liệu và biểu đồ cho các dashboard TTDN.

Mọi phương thức trả về dict thuần (JSON) để OWL component hiển thị.
Dữ liệu luôn lấy từ bản ghi thật; mỗi dashboard nhận bộ lọc
``filters`` gồm: granularity (day/month/year), date_from, date_to,
category (theo phân hệ) và dims (chiều nhóm theo từng thẻ).
Khi phân hệ chưa có dữ liệu hoặc khoảng lọc rỗng, biểu đồ hiển thị
trạng thái rỗng thay vì số liệu giả.
"""
from collections import OrderedDict
from datetime import datetime, timedelta

from odoo import api, fields, models

from .chart_engine import (
    NEUTRAL_COLOR,
    ChartEngineMixin,
    dom_and,
)

WEEKDAYS_VI = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']

DOC_TYPES = ['bao_gia', 'hop_dong', 'phu_luc', 'phap_ly', 'khac']

LEAD_STAGES = ['moi', 'lien_he', 'du_dieu_kien', 'bao_gia', 'dam_phan', 'thang', 'thua']


class TtdnOverviewHelper(ChartEngineMixin, models.AbstractModel):
    _name = 'ttdn.overview.helper'
    _description = 'Dữ liệu tổng hợp cho giao diện TTDN'

    # ------------------------------------------------------------------
    # Tiện ích chung
    # ------------------------------------------------------------------
    @api.model
    def _count(self, model, domain=None):
        try:
            return self.env[model].sudo().search_count(domain or [])
        except Exception:
            return 0

    @api.model
    def _labels(self, model, field_name):
        try:
            return dict(self.env[model]._fields[field_name].selection or [])
        except Exception:
            return {}

    @api.model
    def _tone(self, value):
        from .chart_engine import STATUS_TONES
        return STATUS_TONES.get(value or '', 'muted')

    @api.model
    def _money(self, amount):
        return self._short_money(amount)

    @api.model
    def _initials(self, name):
        words = [word for word in (name or '').split() if word]
        if not words:
            return '?'
        if len(words) == 1:
            return words[0][:2].upper()
        return (words[0][0] + words[-1][0]).upper()

    @api.model
    def _weekday_vi(self, day):
        return WEEKDAYS_VI[day.weekday()]

    @api.model
    def _kpi(self, label, value, delta=None, tone='flat', spark=None, color='#2563EB'):
        return {
            'label': label,
            'value': value,
            'delta': delta,
            'tone': tone,
            'spark': spark or [],
            'sparkColor': color,
        }

    @api.model
    def _card(self, title, sub='', span=4, type_='empty', **kwargs):
        card = {'title': title, 'sub': sub, 'span': span, 'type': type_}
        card.update(kwargs)
        return card

    @api.model
    def _tag_cards(self, cards, domain):
        for card in cards:
            card['domain'] = domain
        return cards

    @api.model
    def _m2o_id(self, value):
        if isinstance(value, (list, tuple)):
            return value[0] if value else False
        return value or False

    @api.model
    def _spark(self, f, pairs):
        return [value for _bucket, value in self._time_points(f, pairs)]

    @api.model
    def _rate(self, part, whole):
        """Phần trăm (0–100) đã làm tròn, tránh chia cho 0."""
        if not whole:
            return 0
        return round(part * 100 / whole)

    # ------------------------------------------------------------------
    # Từ khóa danh mục dùng chung
    # ------------------------------------------------------------------
    @api.model
    def _vb_loai_cat_domain(self, model, f):
        value = self._choice(self._cat(f, 'loai_vb'))
        if value is None:
            return []
        if model in ('van_ban.document', 'van_ban_den', 'van_ban_di'):
            return [('loai_van_ban_id', '=', value)]
        if model in ('van_ban.approval', 'van_ban.routing'):
            return [('document_id.loai_van_ban_id', '=', value)]
        return []

    @api.model
    def _crm_cat_domain(self, model, f):
        domain = []
        ctype = self._choice(self._cat(f, 'customer_type'))
        area = self._choice(self._cat(f, 'area'))
        prefix = '' if model == 'qlkh.customer' else 'customer_id.'
        if ctype is not None:
            domain.append((prefix + 'customer_type', '=', ctype))
        if area is not None:
            domain.append((prefix + 'area', '=', area))
        return domain

    @api.model
    def _hr_cat_domain(self, model, f):
        don_vi = self._choice(self._cat(f, 'don_vi'))
        if don_vi is None:
            return []
        field = 'don_vi_id' if model == 'hr.employee' else 'nhan_vien_id.don_vi_id'
        return [(field, '=', don_vi)]

    # Các bộ danh mục cho thanh bộ lọc
    @api.model
    def _vb_filter_cats(self, f):
        return [{
            'key': 'loai_vb', 'label': 'Loại văn bản',
            'options': self._m2o_options('loai_van_ban', 'Tất cả loại văn bản', none_label='Chưa phân loại'),
        }]

    @api.model
    def _crm_filter_cats(self, f):
        return [
            {'key': 'customer_type', 'label': 'Loại khách hàng',
             'options': self._selection_options('qlkh.customer', 'customer_type', 'Tất cả loại khách hàng')},
            {'key': 'area', 'label': 'Khu vực',
             'options': self._char_options('qlkh.customer', 'area', 'Tất cả khu vực')},
        ]

    @api.model
    def _hr_filter_cats(self, f):
        return [{
            'key': 'don_vi', 'label': 'Đơn vị',
            'options': self._m2o_options('don_vi', 'Tất cả đơn vị'),
        }]

    # ------------------------------------------------------------------
    # Dòng bảng văn bản
    # ------------------------------------------------------------------
    @api.model
    def _document_row(self, record):
        type_label = ''
        try:
            type_label = record.loai_van_ban_id.ten_loai_van_ban or ''
        except Exception:
            type_label = ''
        if not type_label:
            type_label = self._labels('van_ban.document', 'doc_type').get(record.doc_type, 'Văn bản')
        status_label = self._labels('van_ban.document', 'status').get(record.status, record.status or '')
        mat_label = self._labels('van_ban.document', 'do_mat').get(record.do_mat, 'Thường')
        day = record.ngay_ban_hanh or record.date
        sub = ''
        if record.nguoi_ky:
            sub = 'Người ký: %s' % record.nguoi_ky
        return {
            'model': 'van_ban.document',
            'resId': record.id,
            'cells': [
                {'value': record.so_ky_hieu or record.code or record.name, 'bold': True},
                {'value': record.name or '', 'sub': sub},
                {'value': type_label},
                {'badge': status_label, 'tone': self._tone(record.status)},
                {'badge': mat_label, 'tone': 'secret' if record.do_mat and record.do_mat != 'thuong' else 'muted'},
                {'value': day.strftime('%d/%m') if day else '', 'num': True},
            ],
        }

    @api.model
    def _incoming_row(self, record, model, label):
        if model == 'van_ban_den':
            code = record.so_hieu_van_ban or record.so_van_ban_den or record.name
            sub = record.noi_gui_den or ''
            day = record.ngay_den
        else:
            code = record.so_hieu_van_ban or record.so_van_ban_di or record.name
            sub = record.noi_nhan or ''
            day = record.ngay_di
        type_label = ''
        try:
            type_label = record.loai_van_ban_id.ten_loai_van_ban or ''
        except Exception:
            type_label = ''
        status_label = self._labels(model, 'trang_thai').get(record.trang_thai, record.trang_thai or '')
        mat_label = 'Thường'
        if 'do_mat' in record._fields:
            mat_label = self._labels(model, 'do_mat').get(record.do_mat, 'Thường')
        return {
            'model': model,
            'resId': record.id,
            'cells': [
                {'value': code, 'bold': True},
                {'value': record.ten_van_ban or '', 'sub': sub or label},
                {'value': type_label or label},
                {'badge': status_label, 'tone': self._tone(record.trang_thai)},
                {'badge': mat_label, 'tone': 'secret' if mat_label != 'Thường' else 'muted'},
                {'value': day.strftime('%d/%m') if day else '', 'num': True},
            ],
        }

    @api.model
    def _recent_document_rows(self, limit=6, folder_id=False, domain=None, model='van_ban.document'):
        """Dòng bảng của văn bản điện tử (hoặc văn bản đến/đi) theo bộ lọc."""
        rows = []
        date_field = 'date' if model == 'van_ban.document' else ('ngay_den' if model == 'van_ban_den' else 'ngay_di')
        try:
            records = self.env[model].sudo().search(
                domain or [], order='%s desc, id desc' % date_field, limit=limit,
            )
        except Exception:
            records = []
        for record in records:
            if model == 'van_ban.document':
                rows.append(self._document_row(record))
            elif model == 'van_ban_den':
                rows.append(self._incoming_row(record, model, 'Văn bản đến'))
            else:
                rows.append(self._incoming_row(record, model, 'Văn bản đi'))
        return rows

    @api.model
    def _document_columns(self):
        return [
            {'label': 'Số / Ký hiệu'},
            {'label': 'Tiêu đề'},
            {'label': 'Loại'},
            {'label': 'Trạng thái'},
            {'label': 'Độ mật'},
            {'label': 'Ngày', 'num': True},
        ]

    # ------------------------------------------------------------------
    # Thẻ hoạt động hôm nay (dùng chung bởi Tổng quan)
    # ------------------------------------------------------------------
    @api.model
    def _today_card(self, today):
        items = []
        start = datetime.combine(today, datetime.min.time())
        end = start + timedelta(days=1)
        try:
            for event in self.env['calendar.event'].sudo().search(
                [('start', '>=', start), ('start', '<', end)], order='start', limit=6
            ):
                items.append({
                    'time': event.start.strftime('%H:%M'),
                    'title': event.name or '',
                    'sub': event.location or '',
                })
        except Exception:
            pass
        try:
            for appointment in self.env['qlkh.appointment'].sudo().search(
                [('appointment_date', '>=', start), ('appointment_date', '<', end)],
                order='appointment_date', limit=6,
            ):
                items.append({
                    'time': appointment.appointment_date.strftime('%H:%M'),
                    'title': appointment.name or 'Lịch hẹn',
                    'sub': appointment.customer_id.name or '',
                })
        except Exception:
            pass
        items.sort(key=lambda item: item['time'])
        if not items:
            return self._card(
                'Hoạt động hôm nay', '· %s' % today.strftime('%d/%m'), span=4, type_='empty',
                message='Không có hoạt động nào hôm nay.', key='ov_today',
            )
        return self._card(
            'Hoạt động hôm nay', '· %s' % today.strftime('%d/%m'), span=4, type_='timeline',
            items=items, key='ov_today',
        )

    # ------------------------------------------------------------------
    # Tiện ích tính toán & KPI
    # ------------------------------------------------------------------
    @api.model
    def _prev_dates(self, f):
        span = (f['date_to'] - f['date_from']).days + 1
        return f['date_from'] - timedelta(days=span), f['date_from'] - timedelta(days=1)

    @api.model
    def _delta_text(self, current, previous):
        """So sánh kỳ hiện tại với kỳ liền trước (cùng độ dài)."""
        try:
            current = float(current or 0)
            previous = float(previous or 0)
        except Exception:
            return '', 'flat'
        if not previous:
            return ('Mới' if current else ''), 'flat'
        diff = current - previous
        if abs(diff) < 1e-9:
            return '0%', 'flat'
        pct = diff * 100.0 / abs(previous)
        if abs(pct) >= 1000:
            text = '%s%.0f%%' % ('+' if diff > 0 else '', pct)
        else:
            text = '%s%s%%' % ('+' if diff > 0 else '', ('%.1f' % pct).rstrip('0').rstrip('.').replace('.', ','))
        return text, ('up' if diff > 0 else 'down')

    @api.model
    def _read_domain(self, model, field_name, dfrom, dto, extra=None, fields_list=None):
        domain = dom_and(self._date_field_domain(model, field_name, dfrom, dto), extra or [])
        return self._read(model, domain, list(fields_list or [field_name]))

    @api.model
    def _kpi_standard(self, label, model, date_field, f, extra=None, *,
                      value_fn=None, read_fields=None, money=False, color='#2563EB'):
        """KPI cho model có trường ngày chuẩn (Date hoặc Datetime)."""
        names = list(read_fields or [])
        if date_field not in names:
            names.append(date_field)
        cur_recs = self._read_domain(model, date_field, f['date_from'], f['date_to'], extra, names)
        pfrom, pto = self._prev_dates(f)
        prev_recs = self._read_domain(model, date_field, pfrom, pto, extra, names)

        def val(rec):
            return float(value_fn(rec) or 0) if value_fn else 1.0

        current = sum(val(rec) for rec in cur_recs)
        previous = sum(val(rec) for rec in prev_recs)
        if money:
            display = self._short_money(current)
        elif value_fn:
            display = int(round(current)) if abs(current - round(current)) < 1e-9 else self._trim_num('%.1f' % current)
        else:
            display = int(current)
        delta, tone = self._delta_text(current, previous)
        spark = self._spark(f, [(self._as_date(rec.get(date_field)), val(rec)) for rec in cur_recs])
        return self._kpi(label, display, delta=delta, tone=tone, spark=spark, color=color)

    @api.model
    def _kpi_derived(self, label, recs, value_fn=None, money=False, color='#2563EB', prev_recs=None, spark_pairs=None):
        def val(rec):
            return float(value_fn(rec) or 0) if value_fn else 1.0
        current = sum(val(rec) for rec in recs or [])
        previous = sum(val(rec) for rec in prev_recs or [])
        if money:
            display = self._short_money(current)
        elif value_fn:
            display = int(round(current)) if abs(current - round(current)) < 1e-9 else self._trim_num('%.1f' % current)
        else:
            display = int(current)
        delta, tone = self._delta_text(current, previous)
        return self._kpi(label, display, delta=delta, tone=tone, spark=spark_pairs or [], color=color)

    @api.model
    def _apply_filterbar(self, data, f, categories):
        data['filterbar'] = self._filterbar(f, categories)
        return data

    # ------------------------------------------------------------------
    # Thẻ tổng hợp theo giá trị (không chỉ đếm bản ghi)
    # ------------------------------------------------------------------
    @api.model
    def _sum_bar_card(self, key, title, model, domain, f, dims, *,
                      value_fn=None, value_fields=None, span=4, limit=6, money=False,
                      sub=None, action_fn=None, msg=None, footer=None, link=None,
                      semantic=False, extra_fields=None, default_dim=None):
        dims = [d for d in dims if d]
        active = self._dim_choice(f, key)
        if default_dim and not active:
            active = default_dim
        dim = next((d for d in dims if d['key'] == active), None) or dims[0]
        options = self._dim_options(dims) if len(dims) > 1 else []
        path = dim.get('path') or dim['key']
        top = path.split('.')[0]
        read_fields = [top] + list(extra_fields or []) + list(value_fields or [])
        recs = self._read(model, domain, read_fields)
        if not recs:
            return self._card(
                title, sub or '', span=span, type_='empty', key=key, dims=options, dim=dim['key'],
                link=link, message=msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        pairs = self._dim_pairs(model, recs, path)
        groups = OrderedDict()
        for rec, (tech, label) in zip(recs, pairs):
            label = self._dim_label(dim, tech, label)
            group = groups.get(label)
            if group is None:
                group = groups[label] = {
                    'label': label, 'tech': tech, 'path': path, 'value': 0.0,
                }
            value = float(value_fn(rec) or 0) if value_fn else 1.0
            group['value'] += value
        items = [g for g in groups.values() if g['value']]
        order = dim.get('order')
        if order:
            pos = {str(t): i for i, t in enumerate(order)}
            items.sort(key=lambda g: (pos.get(str(g['tech']), len(pos)), -g['value'], g['label']))
        else:
            items.sort(key=lambda g: (-g['value'], g['label']))
        if limit and len(items) > limit:
            head, tail = items[:limit], items[limit:]
            items = head + [{
                'label': 'Khác (%d)' % len(tail), 'tech': None, 'path': path,
                'value': sum(g['value'] for g in tail), 'is_other': True,
            }]
        rows = []
        for item in items:
            if item.get('is_other'):
                rows.append({
                    'label': item['label'], 'value': item['value'], 'color': NEUTRAL_COLOR,
                    'display': self._short_money(item['value']) if money else item['value'],
                    'action': None,
                })
                continue
            action = action_fn(item, path) if action_fn else self._list_action(
                model, dom_and(domain, [(path, '=', item['tech'])])
            )
            rows.append({
                'label': item['label'],
                'value': item['value'],
                'tech': item['tech'],
                'semantic': semantic or bool(dim.get('semantic')),
                'display': self._short_money(item['value']) if money else (
                    int(round(item['value'])) if abs(item['value'] - round(item['value'])) < 1e-9 else item['value']
                ),
                'action': action,
            })
        total = sum(g['value'] for g in items)
        if sub is None:
            sub = '· Tổng %s' % (self._short_money(total) if money else int(round(total)))
        return self._bars_from_rows(
            key, title, rows, span=span, sub=sub, money=money, msg=msg, footer=footer,
            link=link, dims=options, dim=dim['key'],
        )

    # ------------------------------------------------------------------
    # KPI theo bảng lương / đánh giá (ngày suy ra từ kỳ)
    # ------------------------------------------------------------------
    @api.model
    def _payroll_base_domain(self, f, cat_domain=None, dfrom=None, dto=None):
        dfrom = dfrom or f['date_from']
        dto = dto or f['date_to']
        return dom_and(self._period_domain(dfrom, dto), cat_domain or [])

    @api.model
    def _eval_matching_ids(self, f, cat_domain=None, dfrom=None, dto=None, with_records=False):
        dfrom = dfrom or f['date_from']
        dto = dto or f['date_to']
        recs = self._read(
            'nhan_su.danh_gia', cat_domain or [],
            ['nam', 'ky', 'thang', 'quy', 'ket_qua', 'state', 'nhan_vien_id'],
        )
        matched = []
        for rec in recs:
            day = self._eval_day(rec)
            if day and dfrom <= day <= dto:
                rec['_day'] = day
                matched.append(rec)
        if with_records:
            return matched
        ids = [rec['id'] for rec in matched]
        return ids

    @api.model
    def _eval_base_domain(self, f, cat_domain=None, dfrom=None, dto=None):
        ids = self._eval_matching_ids(f, cat_domain, dfrom, dto)
        return [('id', 'in', ids)]

    # ------------------------------------------------------------------
    # Chuỗi thời gian cho model / bảng lương / đánh giá
    # ------------------------------------------------------------------
    @api.model
    def _standard_trend_card(self, card_type, key, title, model, date_field, f,
                             cat_domain=None, *, span=8, money=False, color='#2563EB',
                             value_fn=None, read_fields=None, sub=None, msg=None):
        range_domain = self._range_domain(model, date_field, f, cat_domain or [])
        names = list(read_fields or [])
        if date_field not in names:
            names.append(date_field)
        recs = self._read(model, range_domain, names)
        pairs = []
        for rec in recs:
            value = value_fn(rec) if value_fn else 1
            pairs.append({'day': self._as_date(rec.get(date_field)), 'value': value or 0})
        action_fn = lambda bucket: self._list_action(
            model,
            dom_and(self._date_field_domain(model, date_field, bucket['from'], bucket['to']), cat_domain or []),
        )
        return self._time_series_card(
            card_type, key, title, pairs, f, span=span, color=color, money=money, sub=sub,
            action_fn=action_fn, msg=msg,
        )

    @api.model
    def _payroll_trend_card(self, card_type, key, title, f, cat_domain=None, *,
                            span=8, money=True, color='#2563EB', sub=None, msg=None):
        domain = self._payroll_base_domain(f, cat_domain)
        recs = self._read('nhan_su.bang_luong', domain, ['nam', 'thang', 'thuc_linh', 'nhan_vien_id', 'state'])
        pairs = [{'day': self._payroll_day(rec), 'value': rec.get('thuc_linh') or 0} for rec in recs]
        action_fn = lambda bucket: self._list_action(
            'nhan_su.bang_luong',
            dom_and(self._period_domain(bucket['from'], bucket['to']), cat_domain or []),
        )
        return self._time_series_card(
            card_type, key, title, pairs, f, span=span, color=color, money=money, sub=sub,
            action_fn=action_fn,
            msg=msg or 'Không có kỳ lương trong khoảng đã chọn (bảng lương gom theo tháng).',
        )

    # ------------------------------------------------------------------
    # Biểu đồ cột xếp chồng cho nhiều nguồn (văn bản / đến / đi)
    # ------------------------------------------------------------------
    @api.model
    def _source_domain(self, model, field_name, loai_value):
        if loai_value is None:
            return []
        return [(field_name, '=', loai_value)]

    @api.model
    def _vb_source_domains(self, f):
        value = self._choice(self._cat(f, 'loai_vb'))
        return {
            'document': [('loai_van_ban_id', '=', value)] if value is not None else [],
            'den': [('loai_van_ban_id', '=', value)] if value is not None else [],
            'di': [('loai_van_ban_id', '=', value)] if value is not None else [],
        }

    @api.model
    def _source_trend_card(self, key, title, f, *, span=8, sub=None):
        cat = self._vb_source_domains(f)
        specs = [
            ('document', 'Văn bản', 'van_ban.document', 'date', '#2563EB', cat['document']),
            ('den', 'Văn bản đến', 'van_ban_den', 'ngay_den', '#16A34A', cat['den']),
            ('di', 'Văn bản đi', 'van_ban_di', 'ngay_di', '#D97706', cat['di']),
        ]
        series_defs, entries = [], []
        for skey, label, model, date_field, color, cat_domain in specs:
            range_domain = self._range_domain(model, date_field, f, cat_domain)
            recs = self._read(model, range_domain, [date_field])
            if not recs:
                continue
            series_defs.append({
                'key': skey, 'label': label, 'color': color, 'clickable': True,
                'model': model, 'date_field': date_field, 'extra_domain': [],
                'base_domain': cat_domain, 'range_domain': range_domain,
            })
            for rec in recs:
                day = self._as_date(rec.get(date_field))
                if day:
                    entries.append({'day': day, 'series': skey, 'value': 1})
        return self._stacked_card(
            key, title, series_defs, entries, f, span=span, sub=sub,
            msg='Không có văn bản nào trong khoảng đã chọn.',
        )

    # ------------------------------------------------------------------
    # Biểu đồ hóa đơn: dòng tiền Đã thu / Còn lại hoặc theo trạng thái
    # ------------------------------------------------------------------
    @api.model
    def _invoice_trend_card(self, key, title, f, cat_domain=None, *, span=8, sub=None):
        cat_domain = cat_domain or []
        dim_choice = self._dim_choice(f, key) or 'payment'
        if dim_choice not in ('payment', 'state'):
            dim_choice = 'payment'
        domain = self._range_domain('qlkh.hoa_don', 'ngay_lap', f, cat_domain)
        recs = self._read(
            'qlkh.hoa_don', domain,
            ['ngay_lap', 'so_tien', 'da_thanh_toan', 'con_lai', 'state', 'customer_id'],
        )
        dims_options = [
            {'key': 'payment', 'label': 'Dòng tiền (Đã thu / Còn lại)'},
            {'key': 'state', 'label': 'Trạng thái hóa đơn'},
        ]
        if not recs:
            return self._card(
                title, sub or '', span=span, type_='empty', key=key, dims=dims_options,
                dim=dim_choice, message='Không có hóa đơn trong khoảng đã chọn.',
            )
        series_defs, entries = [], []
        if dim_choice == 'payment':
            flow_cat = dom_and(cat_domain, [('state', '!=', 'huy')])
            flow_domain = dom_and(domain, [('state', '!=', 'huy')])
            series_defs = [
                {
                    'key': 'paid', 'label': 'Đã thu', 'color': '#16A34A', 'clickable': True,
                    'model': 'qlkh.hoa_don', 'date_field': 'ngay_lap',
                    'extra_domain': [('state', '!=', 'huy'), ('da_thanh_toan', '>', 0)],
                    'base_domain': flow_cat, 'range_domain': flow_domain,
                },
                {
                    'key': 'remaining', 'label': 'Còn lại', 'color': '#D97706', 'clickable': True,
                    'model': 'qlkh.hoa_don', 'date_field': 'ngay_lap',
                    'extra_domain': [('state', '!=', 'huy'), ('con_lai', '>', 0)],
                    'base_domain': flow_cat, 'range_domain': flow_domain,
                },
            ]
            for rec in recs:
                if rec.get('state') == 'huy':
                    continue
                day = self._as_date(rec.get('ngay_lap'))
                paid = rec.get('da_thanh_toan') or 0
                remain = rec.get('con_lai')
                if remain is None:
                    remain = (rec.get('so_tien') or 0) - paid
                if day and paid:
                    entries.append({'day': day, 'series': 'paid', 'value': paid})
                if day and remain:
                    entries.append({'day': day, 'series': 'remaining', 'value': remain})
        else:
            labels = self._labels('qlkh.hoa_don', 'state')
            used = set()
            state_totals = {}
            for rec in recs:
                state_totals[rec.get('state')] = state_totals.get(rec.get('state'), 0) + (rec.get('so_tien') or 0)
            for index, (state, _label) in enumerate(labels.items()):
                if not state_totals.get(state):
                    continue
                color = self._group_color(state, index, True, used)
                series_defs.append({
                    'key': str(state), 'label': labels.get(state, state), 'color': color,
                    'clickable': True, 'model': 'qlkh.hoa_don', 'date_field': 'ngay_lap',
                    'extra_domain': [('state', '=', state)], 'base_domain': cat_domain,
                    'range_domain': domain,
                })
                for rec in recs:
                    if rec.get('state') == state:
                        day = self._as_date(rec.get('ngay_lap'))
                        if day:
                            entries.append({'day': day, 'series': str(state), 'value': rec.get('so_tien') or 0})
        card = self._stacked_card(
            key, title, series_defs, entries, f, span=span, money=True, sub=sub,
            dims=dims_options, dim=dim_choice, msg='Không có hóa đơn trong khoảng đã chọn.',
        )
        return card

    # ------------------------------------------------------------------
    # Kho thư mục văn bản (giữ tương thích folder_explorer.js)
    # ------------------------------------------------------------------
    @api.model
    def _folder_level(self, folder, by_id):
        level = 0
        current = folder
        seen = set()
        while current and current.parent_id and current.id not in seen:
            seen.add(current.id)
            parent = by_id.get(current.parent_id.id)
            if not parent:
                break
            level += 1
            current = parent
        return level

    @api.model
    def get_folder_explorer_data(self, folder_id=False):
        try:
            folder_model = self.env['van_ban.folder'].sudo()
            folders_recs = folder_model.search([], order='id')
            counts = {}
            try:
                for folder, count in self.env['van_ban.document'].sudo()._read_group(
                    [('folder_id', '!=', False)], ['folder_id'], ['__count']
                ):
                    counts[folder.id] = count
            except Exception:
                counts = {}
            by_id = {folder.id: folder for folder in folders_recs}
            folders = [{
                'id': folder.id,
                'name': folder.name or '',
                'level': self._folder_level(folder, by_id),
                'count': counts.get(folder.id, 0),
            } for folder in folders_recs]
            all_count = self._count('van_ban.document', [])
            selected_id = int(folder_id) if folder_id else False
            if selected_id and selected_id in by_id:
                folder = by_id[selected_id]
                selected_name = folder.complete_name or folder.name or 'Thư mục'
                domain = [('folder_id', '=', selected_id)]
            else:
                selected_id = False
                selected_name = 'Tất cả văn bản'
                domain = []
            documents = self._recent_document_rows(limit=300, domain=domain)
            return {
                'folders': folders,
                'selectedId': selected_id,
                'selectedName': selected_name,
                'documents': documents,
                'allCount': all_count,
                'columns': self._document_columns(),
            }
        except Exception as exc:
            _logger = __import__('logging').getLogger(__name__)
            _logger.warning('ttdn folder explorer failed: %s', exc)
            return {
                'folders': [], 'selectedId': False, 'selectedName': 'Tất cả văn bản',
                'documents': [], 'allCount': 0,
            }

    # ------------------------------------------------------------------
    # Thẻ bảng & danh sách chờ duyệt
    # ------------------------------------------------------------------
    @api.model
    def _table_card(self, key, title, sub, columns, rows, *, span=8, empty_msg=None, link=None):
        if not rows:
            return self._card(
                title, sub, span=span, type_='empty', key=key, link=link,
                message=empty_msg or 'Không có dữ liệu trong khoảng đã chọn.',
            )
        return self._card(
            title, sub, span=span, type_='table', key=key, columns=columns, rows=rows, link=link,
        )

    @api.model
    def _pending_approvals_card(self, key, title, f, *, span=4, limit=4, empty_msg=None):
        cat = self._vb_loai_cat_domain('van_ban.approval', f)
        pending_domain = self._range_domain(
            'van_ban.approval', 'create_date', f, dom_and(cat, [('status', '=', 'pending')])
        )
        total = self._count('van_ban.approval', pending_domain)
        recs = []
        try:
            recs = self.env['van_ban.approval'].sudo().search(
                pending_domain, order='create_date desc, id desc', limit=limit,
            )
        except Exception:
            recs = []
        items = []
        for app in recs:
            doc = app.document_id
            approver = ''
            try:
                approver = app.approver_user_id.display_name or ''
            except Exception:
                approver = ''
            if not approver:
                try:
                    approver = app.approver_id.name or ''
                except Exception:
                    approver = ''
            approver = approver or 'Chưa phân công'
            meta_parts = ['Cấp %s' % (app.level or 1), 'Người duyệt: %s' % approver]
            if doc.so_ky_hieu:
                meta_parts.insert(0, doc.so_ky_hieu)
            items.append({
                'initials': self._initials(approver),
                'title': doc.name or doc.so_ky_hieu or doc.code or 'Văn bản',
                'meta': ' · '.join(meta_parts),
                'model': 'van_ban.document',
                'resId': doc.id,
            })
        if not items:
            return self._card(
                title, '· 0 phiếu', span=span, type_='empty', key=key,
                message=empty_msg or 'Không có phiếu chờ duyệt trong khoảng đã chọn.',
            )
        return self._card(
            title, '· %d phiếu chờ duyệt' % total, span=span, type_='approvals',
            key=key, items=items,
        )

    @api.model
    def _stacked_dims_card(self, key, title, model, domain, f, dims, day_fn, date_field,
                           cat_domain=None, *, span=8, money=False, series_limit=6,
                           msg=None, sub=None, extra_fields=None):
        dim, options = self._pick_dim(f, key, dims)
        return self._stacked_dim_card(
            key, title, model, domain, f, dim, day_fn, date_field=date_field,
            cat_domain=cat_domain or [], range_domain=domain, span=span, money=money,
            sub=sub, msg=msg, empty_msg=msg, dims=options, dim=dim['key'],
            series_limit=series_limit, extra_fields=extra_fields,
        )

    # ------------------------------------------------------------------
    # Văn bản: KPI & biểu đồ dùng chung cho dashboard VB và Tổng quan
    # ------------------------------------------------------------------
    @api.model
    def _vb_kpis(self, f):
        cat_doc = self._vb_loai_cat_domain('van_ban.document', f)
        cat_den = self._vb_loai_cat_domain('van_ban_den', f)
        cat_di = self._vb_loai_cat_domain('van_ban_di', f)
        k_total = self._kpi_standard(
            'Tổng văn bản', 'van_ban.document', 'date', f, extra=cat_doc, color='#2563EB',
        )
        k_pending = self._kpi_standard(
            'Chờ duyệt', 'van_ban.document', 'date', f,
            extra=dom_and(cat_doc, [('status', '=', 'to_approve')]), color='#D97706',
        )
        k_published = self._kpi_standard(
            'Đã phát hành', 'van_ban.document', 'date', f,
            extra=dom_and(cat_doc, [('status', '=', 'published')]), color='#16A34A',
        )
        k_den = self._kpi_standard('Văn bản đến', 'van_ban_den', 'ngay_den', f, extra=cat_den, color='#0EA5E9')
        k_di = self._kpi_standard('Văn bản đi', 'van_ban_di', 'ngay_di', f, extra=cat_di, color='#7C3AED')

        def passed_rate(dfrom, dto):
            base = dom_and(self._date_field_domain('van_ban.document', 'date', dfrom, dto), cat_doc)
            total = self._count('van_ban.document', base)
            passed = self._count('van_ban.document', dom_and(base, [('status', 'in', ['approved', 'published'])]))
            return (round(passed * 100.0 / total) if total else 0), total, passed

        rate, total, passed = passed_rate(f['date_from'], f['date_to'])
        pfrom, pto = self._prev_dates(f)
        prev_rate, prev_total, _prev_passed = passed_rate(pfrom, pto)
        delta, tone = self._delta_text(rate, prev_rate) if prev_total else ('', 'flat')
        k_rate = self._kpi(
            'Tỷ lệ đã duyệt', '%d%%' % rate, delta=delta, tone=tone,
            spark=[], color='#16A34A',
        )
        return [k_total, k_pending, k_published, k_den, k_di, k_rate]

    @api.model
    def _vb_cards(self, f):
        cat_doc = self._vb_loai_cat_domain('van_ban.document', f)
        cat_den = self._vb_loai_cat_domain('van_ban_den', f)
        cat_di = self._vb_loai_cat_domain('van_ban_di', f)
        doc_domain = self._range_domain('van_ban.document', 'date', f, cat_doc)
        den_domain = self._range_domain('van_ban_den', 'ngay_den', f, cat_den)
        di_domain = self._range_domain('van_ban_di', 'ngay_di', f, cat_di)

        doc_total = self._count('van_ban.document', doc_domain)
        recent_rows = self._recent_document_rows(limit=8, domain=doc_domain, model='van_ban.document')
        recent_card = self._table_card(
            'vb_recent', 'Văn bản gần đây', '· %d văn bản trong kỳ' % doc_total,
            self._document_columns(), recent_rows, span=8,
            empty_msg='Không có văn bản nào trong khoảng đã chọn.',
        )
        recent_card['link'] = {
            'label': 'Xem tất cả', 'model': 'van_ban.document', 'domain': doc_domain, 'view': 'list',
        }

        doc_structure = self._donut_card(
            'vb_doc_structure', 'Cơ cấu văn bản', 'van_ban.document', doc_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('doc_type', 'Loại văn bản', 'doc_type'),
                self._dim('do_mat', 'Độ mật', 'do_mat'),
                self._dim('do_khan', 'Độ khẩn', 'do_khan'),
                self._dim('source_module', 'Nguồn tạo', 'source_module'),
            ], span=4, limit=6, center_label='văn bản',
            msg='Không có văn bản nào trong khoảng đã chọn.',
        )
        approvals_status = self._donut_card(
            'vb_approvals_status', 'Phiếu phê duyệt theo trạng thái', 'van_ban.approval',
            self._range_domain('van_ban.approval', 'create_date', f, self._vb_loai_cat_domain('van_ban.approval', f)),
            f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('level', 'Cấp duyệt', 'level', labels={'1': 'Cấp 1', '2': 'Cấp 2', '3': 'Cấp 3'}),
            ], span=4, limit=6, center_label='phiếu duyệt',
            msg='Không có phiếu phê duyệt trong khoảng đã chọn.',
        )
        source_trend = self._source_trend_card('vb_trend', 'Xu hướng văn bản theo nguồn', f, span=8)
        doc_trend = self._stacked_dims_card(
            'vb_doc_trend', 'Xu hướng văn bản theo loại', 'van_ban.document', doc_domain, f, [
                self._dim('doc_type', 'Loại văn bản', 'doc_type'),
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('do_mat', 'Độ mật', 'do_mat'),
                self._dim('do_khan', 'Độ khẩn', 'do_khan'),
            ], 'date', 'date', cat_doc, span=8, msg='Không có văn bản nào trong khoảng đã chọn.',
        )
        den_dims = [
            self._dim('trang_thai', 'Trạng thái', 'trang_thai', semantic=True),
            self._dim('loai_van_ban_id', 'Loại văn bản', 'loai_van_ban_id'),
        ]
        di_dims = [
            self._dim('trang_thai', 'Trạng thái', 'trang_thai', semantic=True),
            self._dim('loai_van_ban_id', 'Loại văn bản', 'loai_van_ban_id'),
        ]
        den_trend = self._stacked_dims_card(
            'vb_den_trend', 'Xu hướng văn bản đến', 'van_ban_den', den_domain, f,
            den_dims, 'ngay_den', 'ngay_den', cat_den, span=8,
            msg='Không có văn bản đến trong khoảng đã chọn.',
        )
        den_status = self._bar_card(
            'vb_den_status', 'Văn bản đến theo trạng thái', 'van_ban_den', den_domain, f,
            den_dims, span=4, limit=6,
        )
        di_trend = self._stacked_dims_card(
            'vb_di_trend', 'Xu hướng văn bản đi', 'van_ban_di', di_domain, f,
            di_dims, 'ngay_di', 'ngay_di', cat_di, span=8,
            msg='Không có văn bản đi trong khoảng đã chọn.',
        )
        di_status = self._bar_card(
            'vb_di_status', 'Văn bản đi theo trạng thái', 'van_ban_di', di_domain, f,
            di_dims, span=4, limit=6,
        )

        routing_cat = self._vb_loai_cat_domain('van_ban.routing', f)
        routing_domain = self._range_domain('van_ban.routing', 'create_date', f, routing_cat)
        routing_card = self._bar_card(
            'vb_routing', 'Luồng xử lý theo trạng thái', 'van_ban.routing', routing_domain, f, [
                self._dim('stage', 'Trạng thái', 'stage', semantic=True),
                self._dim('assigned_to', 'Người xử lý', 'assigned_to'),
            ], span=4, limit=6,
        )
        routing_card['link'] = {
            'label': 'Xem luồng', 'model': 'van_ban.routing', 'domain': routing_domain, 'view': 'list',
        }

        approval_cat = self._vb_loai_cat_domain('van_ban.approval', f)
        approval_domain = self._range_domain('van_ban.approval', 'create_date', f, approval_cat)
        approvers_card = self._sum_bar_card(
            'vb_approvers', 'Người duyệt nhiều phiếu nhất', 'van_ban.approval',
            approval_domain, f, [self._dim('approver_user_id', 'Người duyệt', 'approver_user_id')],
            span=4, limit=6, sub='· Theo số phiếu phê duyệt',
            msg='Không có phiếu phê duyệt trong khoảng đã chọn.',
        )
        signers_domain = dom_and(doc_domain, [('nguoi_ky', '!=', False), ('nguoi_ky', '!=', '')])
        signers_card = self._sum_bar_card(
            'vb_signers', 'Người ký nhiều văn bản nhất', 'van_ban.document',
            signers_domain, f, [self._dim('nguoi_ky', 'Người ký', 'nguoi_ky')],
            span=4, limit=6, sub='· Không tính văn bản chưa có người ký',
            msg='Chưa có văn bản nào ghi nhận người ký trong khoảng đã chọn.',
        )
        customer_domain = dom_and(doc_domain, [('customer_id', '!=', False)])
        customer_top = self._sum_bar_card(
            'vb_customer_top', 'Khách hàng có nhiều văn bản nhất', 'van_ban.document',
            customer_domain, f, [self._dim('customer_id', 'Khách hàng', 'customer_id')],
            span=4, limit=6, sub='· Không tính văn bản chưa gắn khách hàng',
            action_fn=lambda item, _path: self._form_action('qlkh.customer', item['tech']) if item.get('tech') else None,
            msg='Chưa có văn bản nào gắn khách hàng trong khoảng đã chọn.',
        )
        cards = [
            recent_card, doc_structure,
            source_trend, approvals_status,
            den_trend, den_status,
            di_trend, di_status,
            doc_trend, routing_card,
            approvers_card, signers_card,
            customer_top,
        ]
        return cards

    @api.model
    def get_van_ban_dashboard_data(self, filters=None):
        cats = self._vb_filter_cats(None)
        f = self._validated_filters(filters, cats)
        data = {
            'title': 'Tổng quan văn bản',
            'subtitle': 'Theo dõi văn bản, phê duyệt, luồng xử lý và liên thông theo thời gian.',
            'kpis': self._vb_kpis(f),
            'cards': self._vb_cards(f),
            'actions': [
                {'label': 'Mở danh sách văn bản', 'action': 'quan_ly_van_ban.action_van_ban_document', 'primary': True},
                {'label': 'Loại văn bản', 'action': 'quan_ly_van_ban.action_loai_van_ban'},
            ],
        }
        return self._apply_filterbar(data, f, cats)

    # ==================================================================
    # NHÂN SỰ
    # ==================================================================
    @api.model
    def _hr_payroll_kpi(self, f, payroll_cat):
        recs = self._read(
            'nhan_su.bang_luong', self._payroll_base_domain(f, payroll_cat),
            ['nam', 'thang', 'thuc_linh'],
        )
        pfrom, pto = self._prev_dates(f)
        prev_recs = self._read(
            'nhan_su.bang_luong', self._payroll_base_domain(f, payroll_cat, dfrom=pfrom, dto=pto),
            ['nam', 'thang', 'thuc_linh'],
        )
        spark = self._spark(
            f, [(self._payroll_day(rec), rec.get('thuc_linh') or 0) for rec in recs],
        )
        return self._kpi_derived(
            'Quỹ lương', recs, value_fn=lambda rec: rec.get('thuc_linh') or 0,
            money=True, color='#7C3AED', prev_recs=prev_recs, spark_pairs=spark,
        )

    @api.model
    def _hr_eval_kpi(self, f, eval_cat):
        recs = self._eval_matching_ids(f, eval_cat, with_records=True)
        pfrom, pto = self._prev_dates(f)
        prev_recs = self._eval_matching_ids(f, eval_cat, dfrom=pfrom, dto=pto, with_records=True)
        spark = self._spark(f, [(rec.get('_day'), 1) for rec in recs])
        return self._kpi_derived(
            'Đánh giá KPI', recs, color='#D97706', prev_recs=prev_recs, spark_pairs=spark,
        )

    @api.model
    def _hr_kpis(self, f):
        emp_cat = self._hr_cat_domain('hr.employee', f)
        hd_cat = self._hr_cat_domain('nhan_su.hop_dong', f)
        payroll_cat = self._hr_cat_domain('nhan_su.bang_luong', f)
        eval_cat = self._hr_cat_domain('nhan_su.danh_gia', f)
        gt_cat = self._hr_cat_domain('nhan_su.giay_to', f)
        hs_cat = self._hr_cat_domain('nhan_su.ho_so_dien_tu', f)
        return [
            self._kpi_standard(
                'Nhân viên trong kỳ', 'hr.employee', 'create_date', f, extra=emp_cat, color='#2563EB',
            ),
            self._kpi_standard(
                'Hợp đồng mới', 'nhan_su.hop_dong', 'date_start', f, extra=hd_cat, color='#16A34A',
            ),
            self._hr_payroll_kpi(f, payroll_cat),
            self._hr_eval_kpi(f, eval_cat),
            self._kpi_standard(
                'Giấy tờ cấp mới', 'nhan_su.giay_to', 'ngay_cap', f, extra=gt_cat, color='#0EA5E9',
            ),
            self._kpi_standard(
                'Hồ sơ điện tử', 'nhan_su.ho_so_dien_tu', 'ngay_dang_tai', f, extra=hs_cat, color='#64748B',
            ),
        ]

    @api.model
    def _hr_age_bars(self, f, emp_domain, span=4):
        recs = self._read('hr.employee', emp_domain, ['tuoi'])
        buckets = [
            ('< 27', 0, 26),
            ('27–34', 27, 34),
            ('35–43', 35, 43),
            ('44–51', 44, 51),
            ('≥ 52', 52, 999),
        ]
        rows = []
        for label, low, high in buckets:
            count = 0
            for rec in recs:
                age = rec.get('tuoi')
                if age is None:
                    continue
                if low <= age <= high:
                    count += 1
            domain = dom_and(emp_domain, [('tuoi', '>=', low), ('tuoi', '<=', high)])
            rows.append({
                'label': label, 'value': count,
                'action': self._list_action('hr.employee', domain) if count else None,
            })
        msg = 'Không có nhân viên nào trong khoảng đã chọn.'
        if not recs:
            return self._bars_from_rows('hr_age_bars', 'Cơ cấu độ tuổi nhân viên', [], span=span, sub='', msg=msg)
        return self._bars_from_rows(
            'hr_age_bars', 'Cơ cấu độ tuổi nhân viên', rows, span=span,
            sub='· %d nhân viên' % len(recs), msg=msg,
        )

    @api.model
    def _hr_recent_table(self, f, emp_domain, span=12):
        total = self._count('hr.employee', emp_domain)
        try:
            recs = self.env['hr.employee'].sudo().search(
                emp_domain, order='create_date desc, id desc', limit=12,
            )
        except Exception:
            recs = []
        rows = []
        for emp in recs:
            created = emp.create_date
            day_text = ''
            if created:
                day_value = created.date() if isinstance(created, datetime) else created
                day_text = day_value.strftime('%d/%m/%Y')
            email = ''
            try:
                email = emp.work_email or ''
            except Exception:
                email = ''
            rows.append({
                'model': 'hr.employee',
                'resId': emp.id,
                'cells': [
                    {'value': emp.ma_dinh_danh or ('NV%03d' % emp.id), 'bold': True},
                    {'value': emp.ho_va_ten or emp.name or '', 'sub': email},
                    {'value': emp.don_vi_id.ten_don_vi if emp.don_vi_id else '—'},
                    {'value': emp.chuc_vu_id.ten_chuc_vu if emp.chuc_vu_id else '—'},
                    {'value': emp.tuoi if emp.tuoi is not None else '—', 'num': True},
                    {'value': day_text, 'num': True},
                ],
            })
        columns = [
            {'label': 'Mã NV'}, {'label': 'Nhân viên'}, {'label': 'Đơn vị'},
            {'label': 'Chức vụ'}, {'label': 'Tuổi', 'num': True}, {'label': 'Ngày tạo', 'num': True},
        ]
        card = self._table_card(
            'hr_recent', 'Nhân viên gần đây', '· %d nhân viên trong kỳ' % total,
            columns, rows, span=span, empty_msg='Không có nhân viên nào trong khoảng đã chọn.',
        )
        card['link'] = {
            'label': 'Xem tất cả', 'model': 'hr.employee', 'domain': emp_domain, 'view': 'list',
        }
        return card

    @api.model
    def _hr_cards(self, f):
        emp_cat = self._hr_cat_domain('hr.employee', f)
        emp_domain = self._range_domain('hr.employee', 'create_date', f, emp_cat)
        hd_cat = self._hr_cat_domain('nhan_su.hop_dong', f)
        hd_domain = self._range_domain('nhan_su.hop_dong', 'date_start', f, hd_cat)
        payroll_cat = self._hr_cat_domain('nhan_su.bang_luong', f)
        payroll_domain = dom_and(
            self._period_domain(f['date_from'], f['date_to']), payroll_cat,
        )
        eval_cat = self._hr_cat_domain('nhan_su.danh_gia', f)
        eval_domain = self._eval_base_domain(f, eval_cat)
        gt_cat = self._hr_cat_domain('nhan_su.giay_to', f)
        gt_domain = self._range_domain('nhan_su.giay_to', 'ngay_cap', f, gt_cat)
        ob_cat = self._hr_cat_domain('nhan_su.onboarding', f)
        ob_domain = self._range_domain('nhan_su.onboarding', 'date', f, ob_cat)
        hs_cat = self._hr_cat_domain('nhan_su.ho_so_dien_tu', f)
        hs_domain = self._range_domain('nhan_su.ho_so_dien_tu', 'ngay_dang_tai', f, hs_cat)
        cc_cat = self._hr_cat_domain('danh_sach_chung_chi_bang_cap', f)
        cc_domain = self._range_domain('danh_sach_chung_chi_bang_cap', 'create_date', f, cc_cat)

        payroll_trend = self._payroll_trend_card(
            'line', 'hr_payroll_trend', 'Xu hướng quỹ lương', f, payroll_cat,
            span=8, money=True, color='#7C3AED',
        )
        headcount = self._donut_card(
            'hr_headcount_donut', 'Cơ cấu nhân viên', 'hr.employee', emp_domain, f, [
                self._dim('don_vi_id', 'Đơn vị', 'don_vi_id'),
                self._dim('chuc_vu_id', 'Chức vụ', 'chuc_vu_id'),
            ], span=4, limit=6, center_label='nhân viên',
            msg='Không có nhân viên nào trong khoảng đã chọn.',
        )
        contract_trend = self._stacked_dims_card(
            'hr_contract_trend', 'Xu hướng hợp đồng lao động', 'nhan_su.hop_dong',
            hd_domain, f, [
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('loai_hop_dong', 'Loại hợp đồng', 'loai_hop_dong'),
            ], 'date_start', 'date_start', hd_cat, span=8,
            msg='Không có hợp đồng lao động trong khoảng đã chọn.',
        )
        contract_type = self._bar_card(
            'hr_contract_type', 'Hợp đồng theo loại', 'nhan_su.hop_dong', hd_domain, f, [
                self._dim('loai_hop_dong', 'Loại hợp đồng', 'loai_hop_dong'),
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('don_vi', 'Đơn vị', 'nhan_vien_id.don_vi_id'),
            ], span=4, limit=6, msg='Không có hợp đồng lao động trong khoảng đã chọn.',
        )
        eval_bars = self._bar_card(
            'hr_eval_bars', 'Kết quả đánh giá KPI', 'nhan_su.danh_gia', eval_domain, f, [
                self._dim('ket_qua', 'Kết quả', 'ket_qua', semantic=True),
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('ky', 'Kỳ đánh giá', 'ky'),
            ], span=4, limit=6, msg='Không có đánh giá KPI trong khoảng đã chọn.',
        )
        payroll_status = self._donut_card(
            'hr_payroll_status', 'Trạng thái bảng lương', 'nhan_su.bang_luong',
            payroll_domain, f, [
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('don_vi_id', 'Đơn vị', 'nhan_vien_id.don_vi_id'),
            ], span=4, limit=6, center_label='phiếu lương',
            msg='Không có kỳ lương trong khoảng đã chọn.',
        )
        payroll_dept = self._sum_bar_card(
            'hr_payroll_dept', 'Quỹ lương theo đơn vị', 'nhan_su.bang_luong',
            payroll_domain, f, [
                self._dim('don_vi_id', 'Đơn vị', 'nhan_vien_id.don_vi_id'),
            ], span=4, limit=6, money=True, value_fn=lambda rec: rec.get('thuc_linh') or 0,
            value_fields=['thuc_linh'], msg='Không có kỳ lương trong khoảng đã chọn.',
        )
        giay_to_bars = self._bar_card(
            'hr_giay_to_bars', 'Giấy tờ theo loại', 'nhan_su.giay_to', gt_domain, f, [
                self._dim('loai', 'Loại giấy tờ', 'loai'),
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('don_vi', 'Đơn vị', 'nhan_vien_id.don_vi_id'),
            ], span=4, limit=6, msg='Không có giấy tờ nào trong khoảng đã chọn.',
        )
        onboarding_trend = self._stacked_dims_card(
            'hr_onboarding_trend', 'Xu hướng hội nhập / rời đi', 'nhan_su.onboarding',
            ob_domain, f, [
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('loai', 'Loại', 'loai'),
            ], 'date', 'date', ob_cat, span=8,
            msg='Không có chương trình hội nhập / rời đi trong khoảng đã chọn.',
        )
        hoso_donut = self._donut_card(
            'hr_hoso_donut', 'Hồ sơ điện tử theo loại', 'nhan_su.ho_so_dien_tu',
            hs_domain, f, [
                self._dim('loai_ho_so', 'Loại hồ sơ', 'loai_ho_so'),
                self._dim('don_vi', 'Đơn vị', 'nhan_vien_id.don_vi_id'),
            ], span=4, limit=6, center_label='hồ sơ',
            msg='Không có hồ sơ điện tử nào trong khoảng đã chọn.',
        )
        certs_bars = self._bar_card(
            'hr_certs_bars', 'Chứng chỉ, bằng cấp theo loại', 'danh_sach_chung_chi_bang_cap',
            cc_domain, f, [
                self._dim('chung_chi_bang_cap_id', 'Chứng chỉ / bằng cấp', 'chung_chi_bang_cap_id'),
            ], span=4, limit=6, msg='Không có chứng chỉ nào được ghi nhận trong khoảng đã chọn.',
        )
        age_bars = self._hr_age_bars(f, emp_domain, span=4)
        recent_table = self._hr_recent_table(f, emp_domain, span=12)
        cards = [
            payroll_trend, headcount,
            contract_trend, contract_type,
            eval_bars, payroll_status, payroll_dept,
            giay_to_bars, onboarding_trend,
            hoso_donut, certs_bars, age_bars,
            recent_table,
        ]
        return self._tag_cards(cards, 'hr')

    @api.model
    def get_hr_dashboard_data(self, filters=None):
        cats = self._hr_filter_cats(None)
        f = self._validated_filters(filters, cats)
        data = {
            'title': 'Tổng quan nhân sự',
            'subtitle': 'Theo dõi nhân viên, hợp đồng, quỹ lương, đánh giá KPI và hồ sơ nhân sự theo thời gian.',
            'kpis': self._hr_kpis(f),
            'cards': self._hr_cards(f),
            'actions': [
                {'label': 'Mở danh sách nhân viên', 'action': 'nhan_su.action_nhan_vien', 'primary': True},
                {'label': 'Hợp đồng lao động', 'action': 'nhan_su.action_nhan_su_hop_dong'},
                {'label': 'Bảng lương', 'action': 'nhan_su.action_nhan_su_bang_luong'},
            ],
        }
        return self._apply_filterbar(data, f, cats)

    # ==================================================================
    # KHÁCH HÀNG (CRM)
    # ==================================================================
    @api.model
    def _crm_kpis(self, f):
        cust_cat = self._crm_cat_domain('qlkh.customer', f)
        lead_cat = self._crm_cat_domain('qlkh.lead', f)
        quot_cat = self._crm_cat_domain('qlkh.quotation', f)
        con_cat = self._crm_cat_domain('qlkh.contract', f)
        ticket_cat = self._crm_cat_domain('qlkh.ticket', f)
        inv_cat = self._crm_cat_domain('qlkh.hoa_don', f)
        return [
            self._kpi_standard(
                'Khách hàng mới', 'qlkh.customer', 'create_date', f, extra=cust_cat, color='#2563EB',
            ),
            self._kpi_standard(
                'Cơ hội', 'qlkh.lead', 'create_date', f, extra=lead_cat, color='#0EA5E9',
            ),
            self._kpi_standard(
                'Báo giá', 'qlkh.quotation', 'date', f, extra=quot_cat, color='#7C3AED',
            ),
            self._kpi_standard(
                'Hợp đồng', 'qlkh.contract', 'date_start', f, extra=con_cat, color='#16A34A',
            ),
            self._kpi_standard(
                'Ticket', 'qlkh.ticket', 'create_date', f, extra=ticket_cat, color='#D97706',
            ),
            self._kpi_standard(
                'Công nợ', 'qlkh.hoa_don', 'ngay_lap', f,
                extra=dom_and(inv_cat, [('state', '!=', 'huy')]),
                value_fn=lambda rec: rec.get('con_lai') or 0, read_fields=['con_lai'],
                money=True, color='#DC2626',
            ),
        ]

    @api.model
    def _crm_cards(self, f):
        cust_cat = self._crm_cat_domain('qlkh.customer', f)
        lead_cat = self._crm_cat_domain('qlkh.lead', f)
        quot_cat = self._crm_cat_domain('qlkh.quotation', f)
        con_cat = self._crm_cat_domain('qlkh.contract', f)
        ticket_cat = self._crm_cat_domain('qlkh.ticket', f)
        inv_cat = self._crm_cat_domain('qlkh.hoa_don', f)
        inter_cat = self._crm_cat_domain('qlkh.customer_interaction', f)

        cust_domain = self._range_domain('qlkh.customer', 'create_date', f, cust_cat)
        lead_domain = self._range_domain('qlkh.lead', 'create_date', f, lead_cat)
        quot_domain = self._range_domain('qlkh.quotation', 'date', f, quot_cat)
        con_domain = self._range_domain('qlkh.contract', 'date_start', f, con_cat)
        ticket_domain = self._range_domain('qlkh.ticket', 'create_date', f, ticket_cat)
        inv_domain = self._range_domain('qlkh.hoa_don', 'ngay_lap', f, inv_cat)
        inter_domain = self._range_domain('qlkh.customer_interaction', 'date', f, inter_cat)

        quotation_value = self._standard_trend_card(
            'columns', 'crm_quotation_value', 'Giá trị báo giá theo thời gian',
            'qlkh.quotation', 'date', f, quot_cat, span=8, money=True, color='#2563EB',
            value_fn=lambda rec: rec.get('quotation_value') or 0, read_fields=['quotation_value'],
            msg='Không có báo giá trong khoảng đã chọn.',
        )
        quotation_status = self._donut_card(
            'crm_quotation_status', 'Báo giá theo trạng thái', 'qlkh.quotation',
            quot_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('source', 'Nguồn báo giá', 'source'),
            ], span=4, limit=6, center_label='báo giá',
            msg='Không có báo giá trong khoảng đã chọn.',
        )
        interaction_trend = self._stacked_dims_card(
            'crm_interaction_trend', 'Tương tác khách hàng theo thời gian',
            'qlkh.customer_interaction', inter_domain, f, [
                self._dim('type', 'Loại tương tác', 'type'),
                self._dim('sentiment_label', 'Cảm xúc', 'sentiment_label', semantic=True),
                self._dim('status', 'Trạng thái', 'status', semantic=True),
            ], 'date', 'date', inter_cat, span=8,
            msg='Không có tương tác khách hàng trong khoảng đã chọn.',
        )
        interaction_sentiment = self._donut_card(
            'crm_interaction_sentiment', 'Cảm xúc tương tác khách hàng',
            'qlkh.customer_interaction', inter_domain, f, [
                self._dim('sentiment_label', 'Cảm xúc', 'sentiment_label', semantic=True),
                self._dim('type', 'Loại tương tác', 'type'),
            ], span=4, limit=6, center_label='tương tác',
            msg='Không có tương tác khách hàng trong khoảng đã chọn.',
        )
        customer_status = self._donut_card(
            'crm_customer_status', 'Khách hàng theo trạng thái', 'qlkh.customer',
            cust_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('customer_type', 'Loại khách hàng', 'customer_type'),
                self._dim('area', 'Khu vực', 'area'),
                self._dim('priority', 'Độ ưu tiên', 'priority', semantic=True),
            ], span=4, limit=6, center_label='khách hàng',
            msg='Không có khách hàng trong khoảng đã chọn.',
        )
        pipeline_card = self._bar_card(
            'crm_pipeline', 'Phễu cơ hội bán hàng', 'qlkh.lead', lead_domain, f, [
                self._dim('stage', 'Giai đoạn', 'stage', semantic=True, order=LEAD_STAGES),
            ], span=4, limit=8, msg='Không có cơ hội bán hàng trong khoảng đã chọn.',
        )
        top_customers = self._sum_bar_card(
            'crm_top_customers', 'Khách hàng có giá trị báo giá cao nhất', 'qlkh.quotation',
            quot_domain, f, [
                self._dim('customer_id', 'Khách hàng', 'customer_id'),
            ], span=4, limit=6, money=True, value_fn=lambda rec: rec.get('quotation_value') or 0,
            value_fields=['quotation_value'],
            action_fn=lambda item, _path: (
                self._form_action('qlkh.customer', item['tech']) if item.get('tech') else None
            ),
            msg='Không có báo giá trong khoảng đã chọn.',
        )
        lead_trend = self._stacked_dims_card(
            'crm_lead_trend', 'Xu hướng cơ hội theo giai đoạn', 'qlkh.lead',
            lead_domain, f, [
                self._dim('stage', 'Giai đoạn', 'stage', semantic=True, order=LEAD_STAGES),
                self._dim('priority', 'Độ ưu tiên', 'priority'),
            ], 'create_date', 'create_date', lead_cat, span=8, series_limit=8,
            msg='Không có cơ hội bán hàng trong khoảng đã chọn.',
        )
        ticket_bars = self._bar_card(
            'crm_ticket_bars', 'Ticket hỗ trợ theo trạng thái', 'qlkh.ticket',
            ticket_domain, f, [
                self._dim('stage', 'Trạng thái', 'stage', semantic=True),
                self._dim('kenh', 'Kênh tiếp nhận', 'kenh'),
                self._dim('uu_tien', 'Ưu tiên', 'uu_tien', semantic=True),
            ], span=4, limit=6, msg='Không có ticket nào trong khoảng đã chọn.',
        )
        contract_trend = self._stacked_dims_card(
            'crm_contract_trend', 'Xu hướng hợp đồng theo trạng thái', 'qlkh.contract',
            con_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('customer_type', 'Loại khách hàng', 'customer_id.customer_type'),
            ], 'date_start', 'date_start', con_cat, span=8,
            msg='Không có hợp đồng trong khoảng đã chọn.',
        )
        contract_status = self._donut_card(
            'crm_contract_status', 'Cơ cấu hợp đồng', 'qlkh.contract', con_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('customer_type', 'Loại khách hàng', 'customer_id.customer_type'),
            ], span=4, limit=6, center_label='hợp đồng',
            msg='Không có hợp đồng trong khoảng đã chọn.',
        )
        invoice_trend = self._invoice_trend_card(
            'crm_invoice_trend', 'Dòng tiền hóa đơn theo thời gian', f, inv_cat, span=8,
        )
        invoice_state = self._donut_card(
            'crm_invoice_state', 'Hóa đơn theo trạng thái', 'qlkh.hoa_don',
            inv_domain, f, [
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('customer_type', 'Loại khách hàng', 'customer_id.customer_type'),
                self._dim('area', 'Khu vực', 'customer_id.area'),
            ], span=4, limit=6, center_label='hóa đơn',
            msg='Không có hóa đơn trong khoảng đã chọn.',
        )
        cards = [
            quotation_value, quotation_status,
            interaction_trend, interaction_sentiment,
            customer_status, pipeline_card, top_customers,
            lead_trend, ticket_bars,
            contract_trend, contract_status,
            invoice_trend, invoice_state,
        ]
        return self._tag_cards(cards, 'crm')

    @api.model
    def get_crm_dashboard_data(self, filters=None):
        cats = self._crm_filter_cats(None)
        f = self._validated_filters(filters, cats)
        data = {
            'title': 'Tổng quan khách hàng',
            'subtitle': 'Theo dõi khách hàng, cơ hội, báo giá, hợp đồng, ticket và dòng tiền theo thời gian.',
            'kpis': self._crm_kpis(f),
            'cards': self._crm_cards(f),
            'actions': [
                {'label': 'Mở danh sách khách hàng', 'action': 'quan_ly_khach_hang.action_customer', 'primary': True},
                {'label': 'Báo giá', 'action': 'quan_ly_khach_hang.action_quotation'},
                {'label': 'Hóa đơn', 'action': 'quan_ly_khach_hang.action_qlkh_hoa_don'},
            ],
        }
        return self._apply_filterbar(data, f, cats)

    # ==================================================================
    # TỔNG QUAN TOÀN HỆ THỐNG
    # ==================================================================
    @api.model
    def _distinct_kpi(self, label, model, field_name, date_field, f, extra=None, color='#2563EB'):
        extra = extra or []
        names = [field_name] if field_name == date_field else [field_name, date_field]

        def extract(rec):
            value = rec.get(field_name)
            if isinstance(value, (list, tuple)):
                value = value[0] if value else False
            return value if value not in (None, False, '') else None

        cur = self._read_domain(model, date_field, f['date_from'], f['date_to'], extra, names)
        pfrom, pto = self._prev_dates(f)
        prev = self._read_domain(model, date_field, pfrom, pto, extra, names)
        current = len({extract(rec) for rec in cur if extract(rec) is not None})
        previous = len({extract(rec) for rec in prev if extract(rec) is not None})
        buckets = self._bucket_list(f)
        gran = f['granularity']
        index = {self._bucket_key(b['start'], gran): i for i, b in enumerate(buckets)}
        bucket_sets = [set() for _ in buckets]
        for rec in cur:
            value = extract(rec)
            day = self._as_date(rec.get(date_field))
            if value is None or not day:
                continue
            pos = index.get(self._bucket_key(day, gran))
            if pos is not None:
                bucket_sets[pos].add(value)
        delta, tone = self._delta_text(current, previous)
        return self._kpi(
            label, current, delta=delta, tone=tone,
            spark=[len(values) for values in bucket_sets], color=color,
        )

    @api.model
    def _sys_kpis(self, f):
        return [
            self._kpi_standard('Hoạt động hệ thống', 'ttdn.audit.log', 'timestamp', f, color='#2563EB'),
            self._distinct_kpi(
                'Người dùng thao tác', 'ttdn.audit.log', 'user_id', 'timestamp', f, color='#7C3AED',
            ),
            self._kpi_standard(
                'Tạo mới', 'ttdn.audit.log', 'timestamp', f,
                extra=[('action', '=', 'create')], color='#16A34A',
            ),
            self._kpi_standard(
                'Cập nhật', 'ttdn.audit.log', 'timestamp', f,
                extra=[('action', '=', 'write')], color='#0EA5E9',
            ),
            self._kpi_standard(
                'Xóa', 'ttdn.audit.log', 'timestamp', f,
                extra=[('action', '=', 'unlink')], color='#DC2626',
            ),
            self._distinct_kpi(
                'Model tác động', 'ttdn.audit.log', 'model_name', 'timestamp', f, color='#64748B',
            ),
        ]

    @api.model
    def _ov_vb_cards(self, f):
        cat_doc = self._vb_loai_cat_domain('van_ban.document', f)
        doc_domain = self._range_domain('van_ban.document', 'date', f, cat_doc)
        approval_cat = self._vb_loai_cat_domain('van_ban.approval', f)
        approval_domain = self._range_domain('van_ban.approval', 'create_date', f, approval_cat)
        routing_cat = self._vb_loai_cat_domain('van_ban.routing', f)
        routing_domain = self._range_domain('van_ban.routing', 'create_date', f, routing_cat)

        doc_total = self._count('van_ban.document', doc_domain)
        recent_rows = self._recent_document_rows(limit=8, domain=doc_domain, model='van_ban.document')
        recent_card = self._table_card(
            'ov_recent', 'Văn bản gần đây', '· %d văn bản trong kỳ' % doc_total,
            self._document_columns(), recent_rows, span=8,
            empty_msg='Không có văn bản nào trong khoảng đã chọn.',
        )
        recent_card['link'] = {
            'label': 'Xem tất cả', 'model': 'van_ban.document', 'domain': doc_domain, 'view': 'list',
        }
        pending = self._pending_approvals_card('ov_pending', 'Phiếu chờ duyệt', f, span=4, limit=4)
        docs_trend = self._source_trend_card(
            'ov_docs_trend', 'Xu hướng văn bản theo nguồn', f, span=8,
        )
        doc_structure = self._donut_card(
            'ov_doc_structure', 'Cơ cấu văn bản', 'van_ban.document', doc_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('doc_type', 'Loại văn bản', 'doc_type'),
                self._dim('do_mat', 'Độ mật', 'do_mat'),
                self._dim('do_khan', 'Độ khẩn', 'do_khan'),
                self._dim('source_module', 'Nguồn tạo', 'source_module'),
            ], span=4, limit=6, center_label='văn bản',
            msg='Không có văn bản nào trong khoảng đã chọn.',
        )
        routing_card = self._bar_card(
            'ov_routing', 'Luồng xử lý văn bản', 'van_ban.routing', routing_domain, f, [
                self._dim('stage', 'Trạng thái', 'stage', semantic=True),
                self._dim('assigned_to', 'Người xử lý', 'assigned_to'),
            ], span=4, limit=6, msg='Không có luồng xử lý nào trong khoảng đã chọn.',
        )
        approvals_status = self._donut_card(
            'ov_approvals_status', 'Phiếu phê duyệt theo trạng thái', 'van_ban.approval',
            approval_domain, f, [
                self._dim('status', 'Trạng thái', 'status', semantic=True),
                self._dim('level', 'Cấp duyệt', 'level', labels={'1': 'Cấp 1', '2': 'Cấp 2', '3': 'Cấp 3'}),
            ], span=4, limit=6, center_label='phiếu duyệt',
            msg='Không có phiếu phê duyệt trong khoảng đã chọn.',
        )
        return self._tag_cards(
            [recent_card, pending, docs_trend, doc_structure, routing_card, approvals_status], 'vb',
        )

    @api.model
    def _ov_crm_cards(self, f):
        lead_cat = self._crm_cat_domain('qlkh.lead', f)
        lead_domain = self._range_domain('qlkh.lead', 'create_date', f, lead_cat)
        quot_cat = self._crm_cat_domain('qlkh.quotation', f)
        inv_cat = self._crm_cat_domain('qlkh.hoa_don', f)
        inv_domain = self._range_domain('qlkh.hoa_don', 'ngay_lap', f, inv_cat)
        pipeline_card = self._bar_card(
            'ov_pipeline', 'Phễu cơ hội bán hàng', 'qlkh.lead', lead_domain, f, [
                self._dim('stage', 'Giai đoạn', 'stage', semantic=True, order=LEAD_STAGES),
            ], span=4, limit=8, msg='Không có cơ hội bán hàng trong khoảng đã chọn.',
        )
        quotation_value = self._standard_trend_card(
            'columns', 'ov_quotation_value', 'Giá trị báo giá theo thời gian',
            'qlkh.quotation', 'date', f, quot_cat, span=8, money=True, color='#2563EB',
            value_fn=lambda rec: rec.get('quotation_value') or 0, read_fields=['quotation_value'],
            msg='Không có báo giá trong khoảng đã chọn.',
        )
        invoice_flow = self._invoice_trend_card(
            'ov_invoice_flow', 'Dòng tiền hóa đơn theo thời gian', f, inv_cat, span=8,
        )
        invoice_status = self._donut_card(
            'ov_invoice_status', 'Hóa đơn theo trạng thái', 'qlkh.hoa_don', inv_domain, f, [
                self._dim('state', 'Trạng thái', 'state', semantic=True),
                self._dim('customer_type', 'Loại khách hàng', 'customer_id.customer_type'),
                self._dim('area', 'Khu vực', 'customer_id.area'),
            ], span=4, limit=6, center_label='hóa đơn',
            msg='Không có hóa đơn trong khoảng đã chọn.',
        )
        return self._tag_cards([pipeline_card, quotation_value, invoice_flow, invoice_status], 'crm')

    @api.model
    def _ov_hr_cards(self, f):
        emp_cat = self._hr_cat_domain('hr.employee', f)
        emp_domain = self._range_domain('hr.employee', 'create_date', f, emp_cat)
        payroll_cat = self._hr_cat_domain('nhan_su.bang_luong', f)
        payroll_trend = self._payroll_trend_card(
            'line', 'ov_payroll_trend', 'Xu hướng quỹ lương', f, payroll_cat,
            span=8, money=True, color='#7C3AED',
        )
        hr_units = self._donut_card(
            'ov_hr_units', 'Cơ cấu nhân viên theo đơn vị', 'hr.employee', emp_domain, f, [
                self._dim('don_vi_id', 'Đơn vị', 'don_vi_id'),
                self._dim('chuc_vu_id', 'Chức vụ', 'chuc_vu_id'),
            ], span=4, limit=6, center_label='nhân viên',
            msg='Không có nhân viên nào trong khoảng đã chọn.',
        )
        return self._tag_cards([payroll_trend, hr_units], 'hr')

    @api.model
    def _ov_sys_cards(self, f):
        audit_domain = self._range_domain('ttdn.audit.log', 'timestamp', f, [])
        activity = self._stacked_dims_card(
            'ov_sys_activity', 'Hoạt động hệ thống theo thời gian', 'ttdn.audit.log',
            audit_domain, f, [
                self._dim('action', 'Hành động', 'action'),
                self._dim('model_name', 'Model', 'model_name'),
            ], 'timestamp', 'timestamp', [], span=8, series_limit=8,
            msg='Không có hoạt động hệ thống trong khoảng đã chọn.',
        )
        breakdown = self._bar_card(
            'ov_sys_breakdown', 'Hoạt động theo model', 'ttdn.audit.log', audit_domain, f, [
                self._dim('model_name', 'Model', 'model_name'),
                self._dim('action', 'Hành động', 'action'),
                self._dim('user_id', 'Người dùng', 'user_id'),
            ], span=4, limit=6, msg='Không có hoạt động hệ thống trong khoảng đã chọn.',
        )
        return self._tag_cards([activity, breakdown], 'he_thong')

    @api.model
    def _overview_filter_cats(self, f):
        return [
            {'key': 'phan_he', 'label': 'Phân hệ', 'options': [
                {'value': 'all', 'label': 'Tất cả phân hệ'},
                {'value': 'vb', 'label': 'Văn bản'},
                {'value': 'crm', 'label': 'Khách hàng'},
                {'value': 'hr', 'label': 'Nhân sự'},
                {'value': 'he_thong', 'label': 'Hệ thống'},
            ]},
        ] + self._vb_filter_cats(f) + self._crm_filter_cats(f) + self._hr_filter_cats(f)

    @api.model
    def get_overview_data(self, filters=None):
        cats = self._overview_filter_cats(None)
        f = self._validated_filters(filters, cats)
        scope = self._cat(f, 'phan_he', 'all')
        if scope not in ('all', 'vb', 'crm', 'hr', 'he_thong'):
            scope = 'all'
        today = self._today()
        if scope == 'vb':
            kpis = self._vb_kpis(f)
            cards = self._ov_vb_cards(f)
            actions = [
                {'label': 'Mở danh sách văn bản', 'action': 'quan_ly_van_ban.action_van_ban_document', 'primary': True},
                {'label': 'Dashboard văn bản', 'action': 'quan_ly_van_ban.action_document_dashboard_client'},
            ]
        elif scope == 'crm':
            kpis = self._crm_kpis(f)
            cards = self._ov_crm_cards(f)
            actions = [
                {'label': 'Mở danh sách khách hàng', 'action': 'quan_ly_khach_hang.action_customer', 'primary': True},
                {'label': 'Dashboard khách hàng', 'action': 'quan_ly_khach_hang.action_crm_dashboard'},
            ]
        elif scope == 'hr':
            kpis = self._hr_kpis(f)
            cards = self._ov_hr_cards(f)
            actions = [
                {'label': 'Mở danh sách nhân viên', 'action': 'nhan_su.action_nhan_vien', 'primary': True},
                {'label': 'Dashboard nhân sự', 'action': 'nhan_su.action_hr_dashboard_new'},
            ]
        elif scope == 'he_thong':
            kpis = self._sys_kpis(f)
            cards = self._ov_sys_cards(f)
            actions = [
                {'label': 'Nhật ký hệ thống', 'action': 'ttdn_security.action_ttdn_audit_log', 'primary': True},
            ]
        else:
            vb_cards = self._ov_vb_cards(f)
            crm_cards = self._ov_crm_cards(f)
            hr_cards = self._ov_hr_cards(f)
            sys_cards = self._ov_sys_cards(f)
            today_card = self._today_card(today)
            today_card['domain'] = 'all'
            cards = [
                today_card, vb_cards[1], vb_cards[4],
                vb_cards[0], vb_cards[3],
                vb_cards[2], vb_cards[5],
                crm_cards[0], crm_cards[1],
                crm_cards[2], crm_cards[3],
                hr_cards[0], hr_cards[1],
                sys_cards[0], sys_cards[1],
            ]
            vb_kpis = self._vb_kpis(f)
            crm_kpis = self._crm_kpis(f)
            hr_kpis = self._hr_kpis(f)
            k_audit = self._kpi_standard(
                'Hoạt động hệ thống', 'ttdn.audit.log', 'timestamp', f, color='#64748B',
            )
            kpis = [vb_kpis[0], vb_kpis[1], crm_kpis[0], crm_kpis[1], hr_kpis[2], k_audit]
            actions = [
                {'label': 'Mở danh sách văn bản', 'action': 'quan_ly_van_ban.action_van_ban_document', 'primary': True},
                {'label': 'Khách hàng', 'action': 'quan_ly_khach_hang.action_customer'},
                {'label': 'Nhân sự', 'action': 'nhan_su.action_nhan_vien'},
            ]
        data = {
            'title': 'Tổng quan toàn hệ thống',
            'subtitle': 'Bức tranh vận hành theo phân hệ: văn bản, khách hàng, nhân sự và hệ thống.',
            'kpis': kpis,
            'cards': cards,
            'actions': actions,
            'scope': scope,
            'today': today.isoformat(),
        }
        return self._apply_filterbar(data, f, cats)

# __END__
