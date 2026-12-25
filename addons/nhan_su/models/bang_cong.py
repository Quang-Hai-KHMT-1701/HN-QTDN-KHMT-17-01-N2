import calendar
from datetime import date, datetime, timedelta

from odoo import api, fields, models


class NhanSuBangCong(models.Model):
    _name = 'nhan_su.bang_cong'
    _description = 'Bảng công tháng'
    _order = 'nam desc, thang desc, nhan_vien_id'

    nhan_vien_id = fields.Many2one('hr.employee', 'Nhân viên', required=True, ondelete='cascade')
    thang = fields.Selection(
        [(str(i), f'Tháng {i}') for i in range(1, 13)],
        string='Tháng', required=True,
        default=lambda self: str(fields.Date.today().month),
    )
    nam = fields.Integer('Năm', required=True, default=lambda self: fields.Date.today().year)
    ngay_cong_chuan = fields.Integer('Ngày công chuẩn', default=26)
    ngay_cong = fields.Integer('Ngày công thực tế', compute='_compute_from_records', store=True)
    gio_lam = fields.Float('Giờ làm', compute='_compute_from_records', store=True)
    gio_tang_ca = fields.Float('Giờ tăng ca', compute='_compute_from_records', store=True)
    ngay_nghi_phep = fields.Float('Ngày nghỉ phép', compute='_compute_from_records', store=True)
    ghi_chu = fields.Text('Ghi chú')

    _unique = models.Constraint(
        'UNIQUE(nhan_vien_id, thang, nam)',
        'Bảng công đã tồn tại cho nhân viên trong tháng!',
    )

    @api.depends('nhan_vien_id', 'thang', 'nam')
    def _compute_from_records(self):
        for rec in self:
            rec.ngay_cong = 0
            rec.gio_lam = 0.0
            rec.gio_tang_ca = 0.0
            rec.ngay_nghi_phep = 0.0
            if not rec.nhan_vien_id or not rec.thang:
                continue
            month, year = int(rec.thang), rec.nam
            first = date(year, month, 1)
            last = date(year, month, calendar.monthrange(year, month)[1])
            start = datetime.combine(first, datetime.min.time())
            end = datetime.combine(last + timedelta(days=1), datetime.min.time())

            attendances = self.env['hr.attendance'].search([
                ('employee_id', '=', rec.nhan_vien_id.id),
                ('check_in', '>=', start),
                ('check_in', '<', end),
            ])
            rec.gio_lam = sum(attendances.mapped('worked_hours'))
            rec.ngay_cong = len({attendance.check_in.date() for attendance in attendances})
            rec.gio_tang_ca = max(0.0, rec.gio_lam - 8.0 * rec.ngay_cong)

            leaves = self.env['hr.leave'].search([
                ('employee_id', '=', rec.nhan_vien_id.id),
                ('state', '=', 'validate'),
                ('date_from', '>=', start),
                ('date_from', '<', end),
            ])
            rec.ngay_nghi_phep = sum(leaves.mapped('number_of_days'))

    def action_recompute(self):
        self._compute_from_records()


class NhanSuBangCongWizard(models.TransientModel):
    _name = 'nhan_su.bang_cong.wizard'
    _description = 'Tổng hợp bảng công tháng'

    thang = fields.Selection(
        [(str(i), f'Tháng {i}') for i in range(1, 13)],
        required=True, default=lambda self: str(fields.Date.today().month),
    )
    nam = fields.Integer('Năm', required=True, default=lambda self: fields.Date.today().year)

    def action_generate(self):
        self.ensure_one()
        BangCong = self.env['nhan_su.bang_cong']
        for employee in self.env['hr.employee'].search([('active', '=', True)]):
            record = BangCong.search([
                ('nhan_vien_id', '=', employee.id),
                ('thang', '=', self.thang),
                ('nam', '=', self.nam),
            ], limit=1)
            if not record:
                record = BangCong.create({
                    'nhan_vien_id': employee.id,
                    'thang': self.thang,
                    'nam': self.nam,
                })
            record._compute_from_records()
        return {'type': 'ir.actions.act_window_close'}
