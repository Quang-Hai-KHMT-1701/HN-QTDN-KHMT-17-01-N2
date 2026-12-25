import logging
from datetime import timedelta

from odoo import fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class QuotationExtension(models.Model):
    _inherit = 'qlkh.quotation'

    revision = fields.Integer('Lần sửa', default=1, copy=False)
    chiet_khau_phan_tram = fields.Float('Chiết khấu (%)')
    approval_state = fields.Selection([
        ('khong_can', 'Không cần duyệt'),
        ('cho_duyet', 'Chờ duyệt'),
        ('da_duyet', 'Đã duyệt'),
        ('tu_choi', 'Từ chối'),
    ], string='Trạng thái duyệt', default='khong_can', copy=False)
    nguoi_duyet_id = fields.Many2one('hr.employee', 'Người duyệt', copy=False)
    ngay_duyet = fields.Datetime('Ngày duyệt', copy=False)
    ly_do_tu_choi = fields.Text('Lý do từ chối', copy=False)

    def action_send_approval(self):
        for rec in self:
            rec.approval_state = 'cho_duyet'

    def action_approve_quotation(self):
        employee = self.env.user.employee_id
        self.write({
            'approval_state': 'da_duyet',
            'nguoi_duyet_id': employee.id if employee else False,
            'ngay_duyet': fields.Datetime.now(),
        })

    def action_reject_quotation(self):
        self.write({'approval_state': 'tu_choi'})

    def action_new_revision(self):
        for rec in self:
            rec.revision = (rec.revision or 1) + 1

    def action_send_quotation(self):
        """Gửi báo giá qua email và chuyển trạng thái Đã gửi."""
        for rec in self:
            if rec.approval_state == 'cho_duyet':
                raise UserError('Báo giá đang chờ duyệt, chưa được gửi.')
            if (rec.chiet_khau_phan_tram or 0.0) > 10.0 and rec.approval_state != 'da_duyet':
                raise UserError('Chiết khấu vượt 10% cần được duyệt trước khi gửi.')
            if not rec.customer_id.email:
                raise UserError('Khách hàng chưa có email.')
            attachment = False
            if rec.file:
                attachment = self.env['ir.attachment'].create({
                    'name': rec.file_name or f'{rec.name}.pdf',
                    'raw': rec.file,
                    'res_model': rec._name,
                    'res_id': rec.id,
                })
            mail = self.env['mail.mail'].create({
                'subject': f'Báo giá {rec.name}',
                'email_to': rec.customer_id.email,
                'body_html': (
                    f'<p>Kính gửi {rec.customer_id.name},</p>'
                    f'<p>Đính kèm báo giá {rec.name} trị giá {rec.quotation_value:,.0f} VNĐ.</p>'
                ),
                'attachment_ids': [(4, attachment.id)] if attachment else [],
            })
            try:
                mail.send()
            except Exception:  # noqa: BLE001
                _logger.exception('Không gửi được email báo giá %s', rec.name)
            rec.status = 'da_gui'
        return True

    def action_tao_hop_dong(self):
        self.ensure_one()
        if self.contract_ids:
            raise UserError('Báo giá này đã có hợp đồng.')
        contract = self.env['qlkh.contract'].create({
            'name': f'HĐ-{self.name}',
            'customer_id': self.customer_id.id,
            'date_start': fields.Date.today(),
            'date_end': fields.Date.today() + timedelta(days=365),
            'contract_value': self.quotation_value,
            'quotation_id': self.id,
            'status': 'nhap',
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'qlkh.contract',
            'res_id': contract.id,
            'view_mode': 'form',
            'target': 'current',
        }


class ContractExtension(models.Model):
    _inherit = 'qlkh.contract'

    dieu_khoan_thanh_toan = fields.Text('Điều khoản thanh toán')
    tien_do_thanh_toan = fields.Text('Tiến độ thanh toán')
    bao_hanh_thang = fields.Integer('Bảo hành (tháng)')
    ngay_thanh_ly = fields.Date('Ngày thanh lý', readonly=True)
    is_liquidated = fields.Boolean('Đã thanh lý', readonly=True)

    def action_liquidate(self):
        self.write({
            'is_liquidated': True,
            'ngay_thanh_ly': fields.Date.today(),
            'status': 'het_han',
        })


class CustomerInteractionExtension(models.Model):
    _inherit = 'qlkh.customer_interaction'

    nps_score = fields.Integer('Điểm NPS (0-10)')
    nps_feedback = fields.Text('Phản hồi NPS')
