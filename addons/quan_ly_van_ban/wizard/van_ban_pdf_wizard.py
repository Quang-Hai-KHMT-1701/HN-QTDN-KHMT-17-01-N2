import io
import logging

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools import BinaryBytes

_logger = logging.getLogger(__name__)

try:
    import PyPDF2
    PdfReader = getattr(PyPDF2, 'PdfReader', None) or getattr(PyPDF2, 'PdfFileReader', None)
    PdfWriter = getattr(PyPDF2, 'PdfWriter', None) or getattr(PyPDF2, 'PdfFileWriter', None)
except ImportError:
    PdfReader = PdfWriter = None


class VanBanPdfWizard(models.TransientModel):
    _name = 'van_ban.pdf.wizard'
    _description = 'Công cụ PDF: gộp, tách, xóa, xoay trang'

    operation = fields.Selection([
        ('merge', 'Gộp nhiều PDF'),
        ('split', 'Tách theo khoảng trang'),
        ('delete', 'Xóa khoảng trang'),
        ('rotate', 'Xoay trang'),
    ], string='Thao tác', required=True, default='merge')
    document_ids = fields.Many2many('van_ban.document', string='Các văn bản (gộp)')
    document_id = fields.Many2one('van_ban.document', string='Văn bản nguồn')
    page_from = fields.Integer('Từ trang', default=1)
    page_to = fields.Integer('Đến trang')
    rotation = fields.Selection([
        ('90', '90°'), ('180', '180°'), ('270', '270°'),
    ], string='Góc xoay', default='90')

    def _check_pdf(self, document):
        if not document.file:
            raise UserError(f'Văn bản "{document.name}" chưa có file.')
        if not (document.file_name or '').lower().endswith('.pdf'):
            raise UserError(f'Văn bản "{document.name}" không phải PDF.')

    def _reader(self, document):
        self._check_pdf(document)
        try:
            return PdfReader(io.BytesIO(bytes(document.file)))
        except Exception as e:  # noqa: BLE001
            raise UserError(f'Không đọc được PDF "{document.name}": {e}') from e

    def _to_bytes(self, pages):
        writer = PdfWriter()
        for page in pages:
            writer.add_page(page)
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()

    def _copy_document(self, source, pdf_bytes, suffix):
        return self.env['van_ban.document'].create({
            'name': f'{source.name} – {suffix}',
            'file': BinaryBytes(pdf_bytes),
            'file_name': f'{suffix}.pdf',
            'loai_van_ban_id': source.loai_van_ban_id.id,
            'customer_id': source.customer_id.id,
            'folder_id': source.folder_id.id,
            'nhan_vien_id': source.nhan_vien_id.id,
            'doc_type': source.doc_type,
        })

    def _write_back(self, document, pdf_bytes, note):
        """Lưu phiên bản cũ rồi ghi đè file mới."""
        self.env['van_ban.version'].create({
            'document_id': document.id,
            'version_no': document.current_version or 'v1',
            'file': document.file,
            'file_name': document.file_name,
            'note': note,
        })
        base_name = (document.file_name or 'document.pdf').rsplit('.', 1)[0]
        document.write({
            'file': BinaryBytes(pdf_bytes),
            'file_name': f'{base_name}-{note}.pdf',
        })

    def action_apply(self):
        self.ensure_one()
        if not PdfReader:
            raise UserError('Chưa cài thư viện PyPDF2.')

        if self.operation == 'merge':
            if len(self.document_ids) < 2:
                raise UserError('Chọn ít nhất 2 văn bản để gộp.')
            pages = []
            for document in self.document_ids:
                pages.extend(self._reader(document).pages)
            new_doc = self._copy_document(
                self.document_ids[0], self._to_bytes(pages),
                f'gộp {len(self.document_ids)} PDF',
            )
        else:
            if not self.document_id:
                raise UserError('Chọn văn bản nguồn.')
            document = self.document_id
            reader = self._reader(document)
            total = len(reader.pages)
            start = max(self.page_from or 1, 1)
            end = min(self.page_to or total, total)
            if start > end:
                raise UserError('Khoảng trang không hợp lệ.')

            if self.operation == 'split':
                pages = [reader.pages[i] for i in range(start - 1, end)]
                new_doc = self._copy_document(
                    document, self._to_bytes(pages), f'trang {start}-{end}',
                )
            elif self.operation == 'delete':
                pages = [reader.pages[i] for i in range(total) if not (start - 1 <= i < end)]
                if not pages:
                    raise UserError('Không thể xóa toàn bộ trang.')
                self._write_back(document, self._to_bytes(pages), f'xoa trang {start}-{end}')
                new_doc = document
            else:  # rotate
                pages = list(reader.pages)
                for i in range(start - 1, end):
                    pages[i].rotate(int(self.rotation))
                self._write_back(document, self._to_bytes(pages), f'xoay {self.rotation}')
                new_doc = document

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'van_ban.document',
            'res_id': new_doc.id,
            'view_mode': 'form',
            'target': 'current',
        }
