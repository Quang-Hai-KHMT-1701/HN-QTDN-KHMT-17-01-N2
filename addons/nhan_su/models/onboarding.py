from odoo import api, fields, models
from odoo.exceptions import UserError

DEFAULT_TASKS = {
    'vao': [
        ('Ký hợp đồng thử việc', 'giay_to'),
        ('Tạo tài khoản người dùng', 'tai_khoan'),
        ('Cấp thẻ nhân viên', 'tai_khoan'),
        ('Bàn giao thiết bị làm việc', 'ban_giao'),
        ('Phổ biến nội quy lao động', 'dao_tao'),
        ('Đào tạo hội nhập', 'dao_tao'),
    ],
    'ra': [
        ('Nhận đơn từ chức / quyết định', 'giay_to'),
        ('Bàn giao công việc', 'ban_giao'),
        ('Thu hồi tài sản, thiết bị', 'ban_giao'),
        ('Khóa tài khoản người dùng', 'tai_khoan'),
        ('Quyết toán lương, phép còn lại', 'khac'),
        ('Chốt sổ BHXH', 'khac'),
    ],
}


class NhanSuOnboarding(models.Model):
    _name = 'nhan_su.onboarding'
    _description = 'Quy trình hội nhập / rời đi'
    _inherit = ['mail.thread', 'ttdn.audit.mixin']
    _order = 'date desc, id desc'

    name = fields.Char('Tên', compute='_compute_name', store=True)
    nhan_vien_id = fields.Many2one('hr.employee', 'Nhân viên', required=True, ondelete='cascade')
    loai = fields.Selection([
        ('vao', 'Hội nhập'),
        ('ra', 'Rời đi'),
    ], string='Loại', required=True, default='vao')
    date = fields.Date('Ngày bắt đầu', default=fields.Date.context_today)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn tất'),
    ], string='Trạng thái', default='draft', tracking=True)
    task_ids = fields.One2many('nhan_su.onboarding.task', 'onboarding_id', string='Công việc')
    progress = fields.Float('Tiến độ (%)', compute='_compute_progress')
    note = fields.Text('Ghi chú')

    @api.depends('nhan_vien_id', 'loai')
    def _compute_name(self):
        for rec in self:
            label = dict(rec._fields['loai'].selection).get(rec.loai, '')
            rec.name = f'{label} - {rec.nhan_vien_id.name or ""}'.strip(' -')

    @api.depends('task_ids.done')
    def _compute_progress(self):
        for rec in self:
            tasks = rec.task_ids
            rec.progress = (len(tasks.filtered('done')) / len(tasks) * 100.0) if tasks else 0.0

    def action_start(self):
        for rec in self:
            if not rec.task_ids:
                rec.task_ids = [
                    (0, 0, {'name': name, 'category': category})
                    for name, category in DEFAULT_TASKS.get(rec.loai, [])
                ]
            rec.state = 'in_progress'

    def action_done(self):
        for rec in self:
            if rec.task_ids.filtered(lambda task: not task.done):
                raise UserError('Còn công việc chưa hoàn thành.')
            rec.state = 'done'


class NhanSuOnboardingTask(models.Model):
    _name = 'nhan_su.onboarding.task'
    _description = 'Công việc hội nhập / rời đi'
    _order = 'id'

    onboarding_id = fields.Many2one('nhan_su.onboarding', required=True, ondelete='cascade')
    name = fields.Char('Công việc', required=True)
    category = fields.Selection([
        ('giay_to', 'Giấy tờ'),
        ('tai_khoan', 'Tài khoản / thẻ'),
        ('ban_giao', 'Bàn giao'),
        ('dao_tao', 'Đào tạo'),
        ('khac', 'Khác'),
    ], string='Nhóm', default='khac')
    responsible_id = fields.Many2one('hr.employee', string='Người phụ trách')
    deadline = fields.Date('Hạn')
    done = fields.Boolean('Đã xong')
    note = fields.Text('Ghi chú')
