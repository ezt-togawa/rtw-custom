# Copyright 2018-2019 Tecnativa - Ernesto Tejeda
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models, _
import math
from datetime import datetime
import base64
from PIL import Image as PILImage
from io import BytesIO
import io
import json
from PIL import Image
from markupsafe import Markup, escape
from .report_line_blocks import build_report_line_blocks
from .report_bank import get_invoice_bank_lines


class SaleOrder(models.Model):
    _inherit = 'sale.order'
    so_title = fields.Char(string="title")
    report_bank_name = fields.Char(compute="_compute_report_bank")
    report_bank_branch = fields.Char(compute="_compute_report_bank")
    report_bank_account = fields.Char(compute="_compute_report_bank")
    calculate_planned_date = fields.Date(string="planned date" , compute="_compute_calculate_planned_date")
    so_work_days = fields.Char(string="planned date" , compute="_compute_so_work_days")
    hr_employee_company = fields.Char(string="hr employee company" , compute="_compute_hr_employee")
    hr_employee_department = fields.Char(string="hr employee department" , compute="_compute_hr_employee")
    hr_employee_zip = fields.Char(string="hr employee zip" , compute="_compute_hr_employee")
    hr_employee_info = fields.Char(string="hr employee info" , compute="_compute_hr_employee")
    hr_employee_address1 = fields.Char(string="hr employee address1" , compute="_compute_hr_employee")
    hr_employee_address2= fields.Char(string="hr employee address2" , compute="_compute_hr_employee")
    hr_employee_country = fields.Char(string="hr employee country" , compute="_compute_hr_employee")
    hr_employee_tel = fields.Char(string="hr employee tel" , compute="_compute_hr_employee")
    hr_employee_fax = fields.Char(string="hr employee fax" , compute="_compute_hr_employee")
    hr_employee_printer = fields.Char(string="hr employee printer" , compute="_compute_hr_employee")
    send_to_company_invoice_sale = fields.Char(string="send to company invoice sale" , compute="_send_to_company_invoice_sale")
    send_to_people_invoice_sale = fields.Char(string="send to company invoice sale" , compute="_send_to_company_invoice_sale")
    dear_to_invoice_sale = fields.Char(string="send to company invoice sale" , compute="_send_to_company_invoice_sale")
    send_to_company = fields.Char(string="send to company" , compute="_compute_send_to")
    send_to_people = fields.Char(string="send to people" , compute="_compute_send_to")
    dear_to = fields.Char(string="send to people" , compute="_compute_send_to")
    sale_order_discount = fields.Char(string="sale order discount" , compute="_compute_sale_order_discount")
    registration_number = fields.Char(string="registration number" , compute="_compute_registration_number")
    current_print = fields.Char(compute="_compute_current_print")
    payment_details = fields.Char(string="payment details" , compute="_compute_payment_details")

    def _compute_payment_details(self):
        for so in self:
            if so.transactions and so.transaction_condition_1:
                so.payment_details = so.transactions.name + ' / ' + so.transaction_condition_1
            elif so.transactions:
                so.payment_details = so.transactions.name
            elif so.transaction_condition_1:
                so.payment_details = so.transaction_condition_1
            else:
                so.payment_details = None

    def _compute_current_print(self):
        for so in self:
            so.current_print = datetime.now().strftime('%Y-%m-%dT%H%M%S')
            
    def _compute_send_to(self):
        for so in self:
            partner_name = ''
            company_name = ''
            if so.partner_id:
                res_partner= self.env['res.partner'].with_context({'lang':self.lang_code}).search([('id', '=', so.partner_id.id)])
                if res_partner:
                    for line in res_partner:
                        if so.lang_code == 'en_US':
                            if line.company_type == 'company':
                                company_name = "Dear " + line.name if line.name else ''
                            elif line.parent_id:
                                if line.dummy and line.last_name:
                                    partner_name = 'Mr./Mrs. ' + line.last_name
                                else:
                                    company_name = "Dear " + line.parent_id.name + ' Co., Ltd.' if line.parent_id.name else ''
                                    partner_name = 'Mr./Mrs. ' + line.last_name if line.last_name else ''
                            else:
                                partner_name = 'Mr./Mrs. ' + line.last_name if line.last_name else ''
                        else:   
                            if line.company_type == 'company':
                                company_name = line.name + _(" 御中") if line.name else ''
                            elif line.parent_id :
                                if line.dummy and line.last_name:
                                    partner_name = line.last_name + _(' 様')
                                else:
                                    company_name = line.parent_id.name if line.parent_id.name else ''
                                    partner_name = line.last_name + _(' 様') if line.last_name else ''
                            else:
                                partner_name = line.last_name + _(' 様') if line.last_name else ''
            send = ""   
            if company_name and partner_name:
                send += company_name + '\n' + partner_name  
            elif company_name:
                send += company_name
            elif partner_name:
                send += partner_name
                
            so.send_to_company = company_name
            so.send_to_people = partner_name
            so.dear_to = send

    def _send_to_company_invoice_sale(self):
        for so in self:
            partner_name = ''
            company_name = ''
            if so.partner_invoice_id:
                res_partner= self.env['res.partner'].with_context({'lang':self.lang_code}).search([('id', '=', so.partner_invoice_id.id)])
                if res_partner:
                    for line in res_partner:
                        if so.lang_code == 'en_US':
                            if line.company_type == 'company':
                                company_name = "Dear " + line.name if line.name else ''
                            elif line.parent_id:
                                if line.dummy and line.last_name:
                                    partner_name = 'Mr./Mrs. ' + line.last_name
                                else:
                                    company_name = "Dear " + line.parent_id.name + ' Co., Ltd.' if line.parent_id.name else ''
                                    partner_name = 'Mr./Mrs. ' + line.last_name if line.last_name else ''
                            else:
                                partner_name = 'Mr./Mrs. ' + line.last_name if line.last_name else ''
                        else:   
                            if line.company_type == 'company':
                                company_name = line.name + _(' 御中') if line.name else ''
                            elif line.parent_id :
                                if line.dummy and line.last_name:
                                    partner_name = line.last_name + _(' 様')
                                else:
                                    company_name = line.parent_id.name if line.parent_id.name else ''
                                    partner_name = line.last_name + _(' 様') if line.last_name else ''
                            else:
                                partner_name = line.last_name + _(' 様') if line.last_name else ''
            send = ""   
            if company_name and partner_name:
                send += company_name + '\n' + partner_name  
            elif company_name:
                send += company_name
            elif partner_name:
                send += partner_name
                
            so.send_to_company_invoice_sale = company_name
            so.send_to_people_invoice_sale = partner_name
            so.dear_to_invoice_sale = send

    def _compute_calculate_planned_date(self):
        max_planned_date = ''
        for line in self.order_line:
            if max_planned_date == '':
                max_planned_date = line.date_planned
            elif line.date_planned and line.date_planned > max_planned_date:
                max_planned_date = line.date_planned
        self.calculate_planned_date = max_planned_date
        
    def _compute_so_work_days(self):
        for line in self:
            if line.lang_code == "en_US":
                workdays_map = {
                    "発注後約 4週以内": "About 4 weeks or less after ordering",
                    "発注後約 5-6週間": "About 5-6 weeks after ordering",
                    "発注後約 6-7週間": "About 6-7 weeks after ordering",
                    "発注後約 7-8週間": "About 7-8 weeks after ordering",
                    "発注後約 8-10週間": "About 8-10 weeks after ordering",
                    "発注後約 10-12週間": "About 10-12 weeks after ordering",
                    "発注後約 12以上": "About 12 weeks or more after ordering"
                }
                line.so_work_days = workdays_map.get(line.workdays, False)    
            else:
                line.so_work_days = line.workdays
        
    def _compute_hr_employee(self):
        for so in self:
            hr_defaults = {
                'hr_employee_company': _("株式会社リッツウェル"),
                'hr_employee_department': _("大阪オフィス"),
                'hr_employee_zip': _("〒542-0081"),
                'hr_employee_info': _("大阪市中央区南船場4-7-6 B1F"),
                'hr_employee_address1': _("大阪市中央区"),
                'hr_employee_address2': _("南船場4-7-6 B1F"),
                'hr_employee_tel': _("tel.06-4963-8777"),
                'hr_employee_fax': _("fax.06-4963-8778"),
                'hr_employee_printer': so.sale_order_printing_staff
            }

            if so.opportunity_id:
                crm_lead = self.env['crm.lead'].search([('id','=',so.opportunity_id.id)])
                for crm in crm_lead:
                    if crm.user_id:
                        hr_employee = self.env['hr.employee'].with_context({'lang':self.lang_code}).search([('user_id','=',crm.user_id.id)])
                        if hr_employee:
                            for employee in hr_employee:
                                if employee.address_id :
                                    res = employee.address_id
                                    if res.company_type == 'company':
                                        so.hr_employee_company =  res.name if res.name else ''
                                    else:
                                        if res.parent_id :
                                            so.hr_employee_company   =  res.parent_id.name if res.parent_id.name else ''
                                        else:
                                            so.hr_employee_company =  ''
                                            
                                    if res.site:
                                        if so.lang_code == 'ja_JP':
                                            so.hr_employee_department = (res.site)
                                        else:
                                            so.hr_employee_department = (res.site)
                                    else:
                                        so.hr_employee_department = ''
                                    
                                    so.hr_employee_zip = ("〒" + res.zip) if res.zip else ''
                                    
                                    if so.lang_code == 'ja_JP':
                                        so.hr_employee_info = f"{res.state_id.name or ''}  {res.city or ''} {res.street or ''} {res.street2 or ''}"
                                        so.hr_employee_address1 = f"{res.state_id.name or ''}  {res.city or ''}"
                                        so.hr_employee_address2 = f"{res.street or ''} {res.street2 or ''}"
                                    else:
                                        so.hr_employee_info = f"{res.street or ''} {res.street2 or ''} {res.city or ''} {res.state_id.name or ''}"
                                        so.hr_employee_address1 = f"{res.street or ''} {res.street2 or ''}"
                                        so.hr_employee_address2 = f"{res.city or ''}  {res.state_id.name or ''}  "
                                        
                                    so.hr_employee_tel = ("tel." + res.phone) if res.phone != False else ''
                                    so.hr_employee_fax = ("fax." + res.fax) if res.fax != False else ''
                                    
                                    so.hr_employee_printer = employee.name  if employee.name  else ''
                                else:
                                    so.update(hr_defaults)
                        else:
                            so.update(hr_defaults)
                    else:
                        so.update(hr_defaults)
            elif so.user_id:
                hr_employee = self.env['hr.employee'].with_context({'lang':self.lang_code}).search([('user_id','=',so.user_id.id)])
                if hr_employee:
                    for employee in hr_employee:
                        if employee.address_id :
                            res = employee.address_id
                            if res.company_type == 'company':
                                so.hr_employee_company =  res.name if res.name else ''
                            else:
                                if res.parent_id :
                                    so.hr_employee_company   =  res.parent_id.name if res.parent_id.name else ''
                                else:
                                    so.hr_employee_company =  ''
                                            
                            if res.site:
                                if so.lang_code == 'ja_JP':
                                    so.hr_employee_department = (res.site)
                                else:
                                    so.hr_employee_department = (res.site)
                            else:
                                so.hr_employee_department = ''
                                    
                            so.hr_employee_zip = ("〒" + res.zip) if res.zip else ''
                                    
                            if so.lang_code == 'ja_JP':
                                so.hr_employee_info = f"{res.state_id.name or ''}  {res.city or ''} {res.street or ''} {res.street2 or ''}"
                                so.hr_employee_address1 = f"{res.state_id.name or ''}  {res.city or ''}"
                                so.hr_employee_address2 = f"{res.street or ''} {res.street2 or ''}"
                            else:
                                so.hr_employee_info = f"{res.street or ''} {res.street2 or ''} {res.city or ''} {res.state_id.name or ''}"
                                so.hr_employee_address1 = f"{res.street or ''} {res.street2 or ''}"
                                so.hr_employee_address2 = f"{res.city or ''}  {res.state_id.name or ''}  "
                                        
                            so.hr_employee_tel = ("tel." + res.phone) if res.phone != False else ''
                            so.hr_employee_fax = ("fax." + res.fax) if res.fax != False else ''
                                    
                            so.hr_employee_printer = employee.name  if employee.name  else ''
                        else:
                            so.update(hr_defaults)
                else:
                    so.update(hr_defaults)
            elif so.partner_id and so.partner_id.user_id:
                hr_employee = self.env['hr.employee'].with_context({'lang':self.lang_code}).search([('user_id','=',so.partner_id.user_id.id)])
                if hr_employee:
                    for employee in hr_employee:
                        if employee.address_id :
                            res = employee.address_id
                            if res.company_type == 'company':
                                so.hr_employee_company =  res.name if res.name else ''
                            else:
                                if res.parent_id :
                                    so.hr_employee_company   =  res.parent_id.name if res.parent_id.name else ''
                                else:
                                    so.hr_employee_company =  ''
                                            
                            if res.site:
                                if so.lang_code == 'ja_JP':
                                    so.hr_employee_department = (res.site)
                                else:
                                    so.hr_employee_department = (res.site)
                            else:
                                so.hr_employee_department = ''
                                    
                            so.hr_employee_zip = ("〒" + res.zip) if res.zip else ''
                                    
                            if so.lang_code == 'ja_JP':
                                so.hr_employee_info = f"{res.state_id.name or ''}  {res.city or ''} {res.street or ''} {res.street2 or ''}"
                                so.hr_employee_address1 = f"{res.state_id.name or ''}  {res.city or ''}"
                                so.hr_employee_address2 = f"{res.street or ''} {res.street2 or ''}"
                            else:
                                so.hr_employee_info = f"{res.street or ''} {res.street2 or ''} {res.city or ''} {res.state_id.name or ''}"
                                so.hr_employee_address1 = f"{res.street or ''} {res.street2 or ''}"
                                so.hr_employee_address2 = f"{res.city or ''}  {res.state_id.name or ''}  "
                                        
                            so.hr_employee_tel = ("tel." + res.phone) if res.phone != False else ''
                            so.hr_employee_fax = ("fax." + res.fax) if res.fax != False else ''
                                    
                            so.hr_employee_printer = employee.name  if employee.name  else ''
                        else:
                            so.update(hr_defaults)
                else:
                    so.update(hr_defaults)
            else:
                so.update(hr_defaults)

    def _compute_registration_number(self):
        if self.env.user.lang == 'en_US':
            self.registration_number = 'Registration number: T4290001017449'
        else:
            self.registration_number = _('登録番号:T4290001017449')

    def _zenkaku_width(self, text):
        """全角文字=1.0、半角文字=0.5として表示幅を概算する(縮小要否の判定のみに使用)"""
        if not text:
            return 0.0
        width = 0.0
        for ch in text:
            code = ord(ch)
            if (0x1100 <= code <= 0x115F) or (0x2E80 <= code <= 0xA4CF) or \
               (0xAC00 <= code <= 0xD7A3) or (0xF900 <= code <= 0xFAFF) or \
               (0xFF00 <= code <= 0xFF60) or (0xFFE0 <= code <= 0xFFE6):
                width += 1.0
            else:
                width += 0.5
        return width

    def render_fit_text(self, text, target_width_px, font_size=22, underline=False, fixed_width=False):
        """Excelの「縮小して全体を表示する」相当。
        長さの判定はフォント依存の概算だが、実際にはみ出す場合はSVGのtextLengthで
        指定幅ぴったりに収める(フォントの実測幅に依存しないので確実)。
        収まる見込みの場合はSVGを使わず通常のテキストとして表示する(短い文字列を
        不要に引き伸ばさないため)。
        underline=Trueで下線を付ける。SVGを使う場合はCSSのborder-bottomではなく
        SVG内部の<line>で描画する(divでSVGを囲んでborder-bottomを付けても表示
        されない環境があるため)。
        fixed_width=Trueの場合、縮小が不要な短い文字列でも下線の長さをtarget_width_px
        に固定する(担当者名・件名向け)。Falseの場合は文字の実際の長さなりの下線に
        なる(担当者名がない場合の会社名向け)。"""
        text = text or ''
        if not text:
            return Markup('')
        escaped = escape(text)
        estimated_px = self._zenkaku_width(text) * font_size
        if estimated_px <= target_width_px:
            if fixed_width:
                style = (
                    'display:inline-block; width:%dpx; white-space:nowrap;'
                ) % target_width_px
                if underline:
                    style += ' border-bottom:1px solid black;'
                return Markup('<span style="%s">%s</span>') % (style, escaped)
            if underline:
                return Markup(
                    '<span class="border-bottom2" style="white-space:nowrap;">%s</span>'
                ) % escaped
            return Markup('<span style="white-space:nowrap;">%s</span>') % escaped
        svg_height = int(font_size * 1.3)
        baseline_y = int(font_size * 0.95)
        line_svg = Markup('')
        if underline:
            line_y = svg_height - 2
            line_svg = Markup(
                '<line x1="0" y1="%d" x2="%d" y2="%d" stroke="black" stroke-width="1"/>'
            ) % (line_y, target_width_px, line_y)
        return Markup(
            '<svg width="%(width)dpx" height="%(height)dpx" '
            'style="display:inline-block; vertical-align:bottom;">'
            '<text x="0" y="%(baseline)d" font-size="%(font_size)dpx" '
            'textLength="%(width)d" lengthAdjust="spacingAndGlyphs">%(text)s</text>'
            '%(line)s'
            '</svg>'
        ) % {
            'width': target_width_px,
            'height': svg_height,
            'baseline': baseline_y,
            'font_size': font_size,
            'text': escaped,
            'line': line_svg,
        }

    def report_line_blocks(self, lines):
        return build_report_line_blocks(lines)

    @api.depends('user_id', 'opportunity_id.user_id')
    def _compute_report_bank(self):
        for so in self:
            user = so.opportunity_id.user_id or so.user_id
            so.report_bank_name, so.report_bank_branch, so.report_bank_account = get_invoice_bank_lines(user)


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    show_subtotal = fields.Boolean(
        string="Show subtotal",
        default=True)
    calculate_packages = fields.Integer(   
        string="Calculate packages",
        compute="_compute_calculate_packages"
    )

    product_img_pdf = fields.Binary(compute="_compute_image_pdf")
    attach_img_pdf = fields.Binary(compute="_compute_image_pdf")

    child_attr_imgs_pdf = fields.Text(compute='_compute_child_attr_imgs_pdf')
    child_attr_names = fields.Text(compute='_compute_child_attr_imgs_pdf')

        
    sale_order_line_product_uom_qty = fields.Char(string="sale order product uom qty" , compute="_compute_sale_order_product_uom_qty")
    
    def _compute_calculate_packages(self):
        for line in self:
            if line.product_id.two_legs_scale:
                line.calculate_packages = math.ceil(line.product_uom_qty * line.product_id.two_legs_scale)
            else:
                line.calculate_packages = line.product_uom_qty
                
    def _compute_sale_order_product_uom_qty(self):
        for line in self:
            if line.display_type =='line_note' or line.display_type =='line_section' :
                line.sale_order_line_product_uom_qty = ""
                return
            float_product_uom_qty = float(line.product_uom_qty)
            integer_part = int(line.product_uom_qty)
            decimal_part = round(float_product_uom_qty - integer_part,2)  
            decimal_part_after_dot = int(str(decimal_part).split('.')[1])
            if str(decimal_part).split('.')[1] == "00" or str(decimal_part).split('.')[1] == "0" :
                line.sale_order_line_product_uom_qty = integer_part 
            else:
                while decimal_part_after_dot % 10 == 0:
                    decimal_part_after_dot = decimal_part_after_dot / 10
                line.sale_order_line_product_uom_qty =  integer_part + float('0.' + str(decimal_part_after_dot))


    def resize_image_for_pdf(self, image_base64, frame_w, frame_h, margin=5):
        if not image_base64:
            return False
        if isinstance(image_base64, bytes):
            image_base64 = image_base64.decode('utf-8')
        try:
            img_bytes = base64.b64decode(image_base64)
        except Exception:
            return False
        try:
            img = PILImage.open(io.BytesIO(img_bytes))
        except Exception:
            return False

        if img.mode in ("RGBA", "LA"):
            background = PILImage.new("RGBA", img.size, (255, 255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background.convert("RGB")
        else:
            img = img.convert("RGB")
        w, h = img.size
        if w == 0 or h == 0:
            return False

        inner_frame_w = frame_w - (margin * 2)
        inner_frame_h = frame_h - (margin * 2)

        ratio = min(inner_frame_w / w, inner_frame_h / h)
        new_w = max(1, int(w * ratio))
        new_h = max(1, int(h * ratio))
        img = img.resize((new_w, new_h), PILImage.LANCZOS)

        background = PILImage.new('RGB', (frame_w, frame_h), (255, 255, 255))
        paste_x = (frame_w - new_w) // 2
        paste_y = (frame_h - new_h) // 2
        background.paste(img, (paste_x, paste_y))

        output = io.BytesIO()
        background.save(output, format='PNG')
        return base64.b64encode(output.getvalue()).decode('utf-8')


    def _compute_image_pdf(self):
        frame_w, frame_h = 250, 120
        for line in self:
            product_image = line.product_id.image_256
            if product_image:
                product_image = self._fix_transparent_background(product_image)
                line.product_img_pdf = self.resize_image_for_pdf(product_image, frame_w, frame_h)
            else:
                line.product_img_pdf = False

            attach_file = line.item_sale_attach_ids[0].attach_file if line.item_sale_attach_ids else False
            if attach_file:
                attach_file = self._fix_transparent_background(attach_file)
                line.attach_img_pdf = self.resize_image_for_pdf(attach_file, frame_w, frame_h)
            else:
                line.attach_img_pdf = False


    def _fix_transparent_background(self, base64_image):
        if not base64_image:
            return base64_image
        if isinstance(base64_image, bytes):
            base64_image = base64_image.decode('utf-8')
        try:
            image_data = base64.b64decode(base64_image)
        except Exception:
            return base64_image
        try:
            image = Image.open(BytesIO(image_data))
        except Exception:
            return base64_image

        if image.mode in ('RGBA', 'LA'):
            background = Image.new('RGBA', image.size, (255, 255, 255, 255))
            background.paste(image, (0, 0), image)
            image = background.convert('RGB')
        else:
            image = image.convert('RGB')
        output = BytesIO()
        image.save(output, format='PNG')
        return base64.b64encode(output.getvalue()).decode('utf-8')
                    

    def resize_image_to_square(self, image_base64, size):
        if not image_base64:
            return False
        if isinstance(image_base64, bytes):
            image_base64 = image_base64.decode('utf-8')

        img_bytes = base64.b64decode(image_base64)
        img = PILImage.open(io.BytesIO(img_bytes))

        if img.mode in ('RGBA', 'LA'):
            background = PILImage.new("RGBA", img.size, (255, 255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background.convert('RGB')
        else:
            img = img.convert('RGB')

        w, h = img.size
        if w == 0 or h == 0:
            return False
        min_dimension = min(w, h)
        left = (w - min_dimension) // 2
        top = (h - min_dimension) // 2
        right = left + min_dimension
        bottom = top + min_dimension
        img = img.crop((left, top, right, bottom))
        img = img.resize((size, size), PILImage.LANCZOS)
        output = io.BytesIO()
        img.save(output, format='PNG')
        return base64.b64encode(output.getvalue()).decode('utf-8')



    def _compute_child_attr_imgs_pdf(self):
        square_size = 80
        for line in self:
            imgs = []
            names = []
            attrs = line.product_id.product_template_attribute_value_ids.mapped('product_attribute_value_id')
            attr_child_ids = set()
            count = 0
            for parent_attr in attrs:
                if count >= 4:
                    break
                if (parent_attr.id not in attr_child_ids and parent_attr.image and
                    all(attr not in attrs for attr in parent_attr.child_attribute_ids.mapped('child_attribute_id'))):
                    imgs.append(self.resize_image_to_square(parent_attr.image, square_size))
                    names.append(f"{parent_attr.attribute_id.name}: {parent_attr.name}")
                    count += 1
                else:
                    for child_attr in parent_attr.child_attribute_ids:
                        if count >= 4:
                            break
                        if (child_attr.image and child_attr.child_attribute_id.id in attrs.ids and
                            child_attr.child_attribute_id.id not in attr_child_ids):
                            imgs.append(self.resize_image_to_square(child_attr.image, square_size))
                            names.append(f"{child_attr.child_attribute_id.attribute_id.name}: {child_attr.child_attribute_id.name}")
                            attr_child_ids.add(child_attr.child_attribute_id.id)
                            count += 1
            while count < 4:
                imgs.append(False)
                names.append("")
                count += 1
            line.child_attr_imgs_pdf = json.dumps(imgs)
            line.child_attr_names = json.dumps(names)
        