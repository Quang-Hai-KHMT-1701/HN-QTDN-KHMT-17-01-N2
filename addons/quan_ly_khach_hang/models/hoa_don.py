from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class QlkhHoaDon(models.Model):
    _name = 'qlkh.hoa_don'
    _description = 'Hóa đơn khách hàng'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'ttdn.audit.mixin']
    _order = 'ngay_lap desc, id desc'

    name = fields.Char('Số hóa đơn', required=True, copy=False,
                       default=lambda self: self.env['ir.sequence'].next_by_code('qlkh.hoa_don') or 'HĐ')
    customer_id = fields.Many2one('qlkh.customer', 'Khách hàng', required=True)
    contract_id = fields.Many2one('qlkh.contract', 'Hợp đồng')
    ngay_lap = fields.Date('Ngày lập', required=True, default=fields.Date.context_today)
    ngay_den_han = fields.Date('Ngày đến hạn', required=True,
                              default=lambda self: fields.Date.today() + timedelta(days=30))
    so_tien = fields.Float('Số tiền')
    da_thanh_toan = fields.Float('Đã thanh toán')
    con_lai = fields.Float('Còn lại', compute='_compute_con_lai', store=True)
    state = fields.Selection([
        ('nhap', 'Nháp'),
        ('da_gui', 'Đã gửi'),
        ('da_thanh_toan', 'Đã thanh toán'),
        ('huy', 'Đã hủy'),
    ], string='Trạng thái', default='nhap', tracking=True)
    ngay_thanh_toan = fields.Date('Ngày thanh toán')
    ghi_chu = fields.Text('Ghi chú')
    is_overdue = fields.Boolean('Quá hạn', compute='_compute_con_lai', store=True)

    @api.depends('so_tien', 'da_thanh_toan', 'ngay_den_han', 'state')
    def _compute_con_lai(self):
        today = fields.Date.today()
        for rec in self:
            rec.con_lai = (rec.so_tien or 0.0) - (rec.da_thanh_toan or 0.0)
            rec.is_overdue = bool(
                rec.state not in ('da_thanh_toan', 'huy')
                and rec.ngay_den_han
                and rec.ngay_den_han < today
            )

    def action_send(self):
        self.write({'state': 'da_gui'})

    def action_pay(self):
        for rec in self:
            if rec.state == 'huy':
                raise UserError('Hóa đơn đã hủy.')
            rec.write({
                'state': 'da_thanh_toan',
                'da_thanh_toan': rec.so_tien,
                'ngay_thanh_toan': fields.Date.today(),
            })

    def action_cancel(self):
        self.write({'state': 'huy'})

    @api.model
    def _cron_remind_overdue(self):
        """Nhắc hóa đơn quá hạn qua activity cho nhân viên phụ trách."""
        invoices = self.search([
            ('state', '=', 'da_gui'),
            ('ngay_den_han', '<', fields.Date.today()),
        ])
        Activity = self.env['mail.activity']
        for invoice in invoices:
            user = invoice.customer_id.nhan_vien_phu_trach_id.user_id
            if not user:
                continue
            existing = Activity.search([
                ('res_model', '=', invoice._name),
                ('res_id', '=', invoice.id),
                ('user_id', '=', user.id),
                ('summary', '=', 'Hóa đơn quá hạn'),
            ], limit=1)
            if existing:
                continue
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type:
                invoice.activity_schedule(
                    act_type_xmlid='mail.mail_activity_data_todo',
                    user_id=user.id,
                    summary='Hóa đơn quá hạn',
                    note=f'Hóa đơn {invoice.name} của {invoice.customer_id.name} quá hạn từ {invoice.ngay_den_han}.',
                )
