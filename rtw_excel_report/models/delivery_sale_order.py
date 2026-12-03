from odoo import models, _
from odoo.modules.module import get_module_resource
from PIL import Image as PILImage
from io import BytesIO
import ast

class ReportMrpExcel(models.AbstractModel):
    """
        【配送依頼書】Excelレポート出力ロジック
        レポートID: rtw_excel_report.delivery_sale_order_xls
        用途: 販売オーダーより配送依頼書のExcelを作成する
    """
    _name = 'report.rtw_excel_report.delivery_sale_order_xls'
    _inherit = 'report.report_xlsx.abstract'
    
    def generate_xlsx_report(self, workbook, data, so_data):
        self = self.with_context(lang=self.env.user.lang)
        
        # apply default font for workbook
        font_name = 'HGPｺﾞｼｯｸM'
        font_family = workbook.add_format({'font_name': font_name})
        
        def resize_keep_aspect(image_path, target_width):
            img = PILImage.open(image_path).convert('RGB')
            w, h = img.size
            aspect_ratio = h / w
            target_height = int(target_width * aspect_ratio)
            img = img.resize((target_width, target_height), PILImage.LANCZOS)
            return img

        image_logo_R = get_module_resource('rtw_excel_report', 'img', 'R_log.jpg')
        logo_R = resize_keep_aspect(image_logo_R, 86)
        img_io_R = BytesIO()
        logo_R.save(img_io_R, 'PNG')
        img_io_R.seek(0)

        image_logo_ritzwell = get_module_resource('rtw_excel_report', 'img', 'Ritzwell_log.jpg')
        img_ritzwell = resize_keep_aspect(image_logo_ritzwell, 215)
        img_io_ritzwell = BytesIO()
        img_ritzwell.save(img_io_ritzwell, 'PNG')
        img_io_ritzwell.seek(0)
        # different format  width font 
        format_sheet_title = workbook.add_format({ 'align': 'left','valign': 'bottom','font_size':18,'font_name': font_name})
        format_name_company = workbook.add_format({'align': 'right','font_name': font_name,'font_size':14, 'text_wrap':True})
        format_tel_fax = workbook.add_format({'align': 'left','font_name': font_name,'font_size':12})
        format_text = workbook.add_format({'align': 'left','font_name': font_name,'font_size':11})
        format_text_right = workbook.add_format({'align': 'right','font_name': font_name,'font_size':11})
        format_text_12 = workbook.add_format({'align': 'left','font_name': font_name,'font_size':12})
        format_text_12_shrink = workbook.add_format({'align': 'left','font_name': font_name,'font_size':12,'shrink':1})
        format_text_13 = workbook.add_format({'align': 'left','font_name': font_name,'font_size':13})
        format_text_14 = workbook.add_format({'align': 'left','font_name': font_name,'font_size':14})
        format_text_14_shrink = workbook.add_format({'align': 'left','font_name': font_name,'font_size':14,'shrink':1})
        format_note = workbook.add_format({'align': 'left', 'valign': 'top', 'text_wrap':True, 'font_name': font_name, 'font_size':10})
        
        format_address = workbook.add_format({'align': 'left','valign': 'top','text_wrap':True, 'font_name': font_name,'font_size':10.5})
        format_table = workbook.add_format({'align': 'center','valign': 'vcenter','bg_color': '#808080', 'font_name': font_name,'font_size':14,'color':'white','bold':True})
        format_table_left = workbook.add_format({'align': 'left','valign': 'vcenter','bg_color': '#808080', 'font_name': font_name,'font_size':14,'color':'white','bold':True})
    
        format_lines_note = workbook.add_format({'align': 'left','valign': 'vcenter', 'text_wrap':True,'font_name': font_name,'font_size':14,'bottom':1})
        format_lines_section= workbook.add_format({'align': 'left','valign': 'vcenter', 'text_wrap':True,'font_name': font_name,'font_size':14,'bg_color':'#e9ecef','bottom':1})
        
        format_lines_14_left = workbook.add_format({'align': 'left','valign': 'vcenter', 'text_wrap':True,'font_name': font_name,'font_size':14,'bottom':1})
        format_lines_14 = workbook.add_format({'align': 'right','valign': 'vcenter', 'text_wrap':True,'font_name': font_name,'font_size':14,'bottom':1})
        format_lines_no = workbook.add_format({'align': 'center','valign': 'vcenter', 'text_wrap':True,'font_name': font_name,'font_size':14,'bottom':1})

        #create sheet
        for index,so in enumerate(so_data):
            sheet_name = f"{so.name}" 
            sheet= workbook.add_worksheet(sheet_name)
            sheet_data= workbook.add_worksheet("data")
            sheet_data.hide()
            
            sheet.set_paper(9)  #A4
            sheet.set_landscape()
            sheet.hide_gridlines(2)

            margin_header = 0.4 / 2.54
            margin_footer = 0.12
            left_margin = 0.2
            right_margin = 0.2
            top_margin = 0.8 / 2.54
            bottom_margin = 0.2

            sheet.set_margins(left=left_margin, right=right_margin, top=top_margin,bottom= bottom_margin)
            header_parts = []
            if so.name:
                header_parts.append("No. " + so.name)
            if so.sale_order_current_date:
                header_parts.append('\n '+ so.sale_order_current_date)
            header_text = " &R " + " ".join(header_parts)

            sheet.set_header(header_text, margin=margin_header)
            sheet.set_footer(f'{"&"}P/{"&"}N',margin=margin_footer)

            sheet.fit_to_pages(1, 0)
            sheet.center_horizontally()

            sheet.set_column("A:A", width=14, cell_format=font_family)
            sheet.set_column("B:B", width=20, cell_format=font_family)
            sheet.set_column("C:C", width=18, cell_format=font_family)
            sheet.set_column("D:D", width=16, cell_format=font_family)
            sheet.set_column("E:E", width=10, cell_format=font_family)
            sheet.set_column("F:F", width=10, cell_format=font_family)
            sheet.set_column("G:G", width=10, cell_format=font_family)
            sheet.set_column("H:H", width=26, cell_format=font_family)
            sheet.set_column("I:I", width=8, cell_format=font_family)
            sheet.set_column("J:J", width=8, cell_format=font_family)  
            sheet.set_column("K:K", width=8, cell_format=font_family) 
            sheet.set_column("L:L", width=8, cell_format=font_family) 
            sheet.set_column("M:M", width=8, cell_format=font_family) 
            sheet.set_column("N:N", width=8, cell_format=font_family) 
            sheet.set_column("O:O", width=24, cell_format=font_family) 
            sheet.set_column("P:Z", None, cell_format=font_family) 
            
            sheet.set_row(1, 35)
            sheet.set_row(2, 17)
            sheet.set_row(3, 17)
            sheet.set_row(5, 15)
            sheet.set_row(6, 15)
            sheet.set_row(7, 15)
            sheet.set_row(8, 14)
            sheet.set_row(9, 12)
            sheet.set_row(14, 7)
            sheet.set_row(15, 0)
            sheet.set_row(16, 0)
            sheet.set_row(17, 0)
            sheet.set_row(18, 0)
            sheet.set_row(19, 0)
            sheet.set_row(20, 32)
            
            sheet.insert_image(0, 0, "logo", {'image_data': img_io_R})
            sheet.insert_image(1, 13, "logo2", {'image_data': img_io_ritzwell, 'y_offset': 2})
            
            # y,x
            sheet.write(1, 1, _("配送依頼書"), format_sheet_title)
            
            sheet.merge_range(1, 2, 1, 3, so.dear_to_delivery if so.dear_to_delivery else '', format_name_company)
            
            sheet.write(2, 2,  "  " + so.send_to_tel_fax if so.send_to_tel_fax else '', format_tel_fax)
            
            sheet.write(2, 0,  _("発注番号"), format_text)
            sheet.write(2, 1, so.name if so.name else "", format_text_13)
            sheet.write(3, 0, _("入荷日"), format_text)
            sheet.write(3, 1, so.sale_order_warehouse_arrive_date if so.sale_order_warehouse_arrive_date else "", format_text_13)
            
            sheet.write(5, 0, _("搬入設置日"), format_text_12)
            sheet.write(5, 1, so.sale_order_preferred_delivery_date if so.sale_order_preferred_delivery_date else "", format_text_12)
            sheet.write(6, 0, _("時間"), format_text_12)
            sheet.write(6, 1, so.time_text if so.time_text else "", format_text_12)
            
            sheet.write(8, 0, _("お届け先（物件名）"), format_text_12_shrink)
            sheet.write(8, 1, so.title if so.title else "", format_text)
            sheet.write(9, 1, so.sale_order_partner_info  if so.sale_order_partner_info else "", format_text)
            
            sheet.write(11, 0, _("郵便番号："), format_text_14) 
            sheet.write(11, 1, ("〒 " + so.forwarding_address_zip )if so.forwarding_address_zip else "", format_text_14) 

            sheet.write(11, 4, _("備考："), format_text_right)
            sheet.merge_range(11, 5,13, 8,so.sale_order_shipping_notes[:120] if so.sale_order_shipping_notes else "", format_note) 
            
            sheet.write(12, 0, _("住    所："), format_text_14) 
            sheet.merge_range(12, 1, 12, 3, ("〒 " + so.forwarding_address )if so.forwarding_address else "", format_text_14_shrink)
            
            sheet.write(12, 12, _("搬入費用："), format_text_12)
            
            sheet.write(13, 0, _("立 会 人："), format_text_14)
            
            sheet.write(13, 1, so.sale_witness_name_phone if so.sale_witness_name_phone else "", format_text_14)
            
            sheet.merge_range(2, 13, 9, 14, so.sale_order_hr_employee if so.sale_order_hr_employee else '' , format_address) 

            #table title
            sheet.write(20, 0, _("№"), format_table)
            sheet.merge_range(20, 1, 20, 3,  _("品名"), format_table_left)
            sheet.merge_range(20, 4, 20, 8, _("品番・サイズ"), format_table_left)
            sheet.write(20, 9, _("数量"), format_table)
            sheet.write(20, 10, _("個口数"), format_table)
            sheet.write(20, 11, _("才数"), format_table)
            sheet.write(20, 12, _("開梱 "), format_table)
            sheet.write(20, 13, _("組立"), format_table)
            sheet.write(20, 14, _("備考"), format_table)

            sheet.print_area('A1:O21')

            if so.order_line:
                row = 21
                count = 0
                sol = so.order_line.filtered(lambda x: not x.is_pack_outside)
                for ind,line in enumerate(sol):
                    if line.display_type == 'line_note':
                        continue
                    elif line.display_type == 'line_section':
                        continue
                    else:
                        merge_line = 1
                        sheet.set_row(row, 18)
                        sheet.set_row(row + merge_line, 18)
                        sheet.merge_range(row, 0, row + merge_line, 0, line.sale_order_index if line.sale_order_index else '' , format_lines_no)
                        sheet.merge_range(row, 1, row + merge_line, 3, line.sale_order_line_name_excel if line.sale_order_line_name_excel else '', format_lines_14_left) 
                        sheet.merge_range(row, 4, row + merge_line, 8, line.sale_order_number_and_size if line.sale_order_number_and_size else '', format_lines_14_left)
                        if line.is_tax_excluded_product:
                            sheet.merge_range(row, 9, row + merge_line, 9, '', format_lines_14)
                            sheet.merge_range(row, 10, row + merge_line, 10, '', format_lines_14)
                            sheet.merge_range(row, 11, row + merge_line, 11, '', format_lines_14)
                            sheet.merge_range(row, 12, row + merge_line, 12, '', format_lines_14)
                            sheet.merge_range(row, 13, row + merge_line, 13, '', format_lines_14)
                        else:
                            sheet.merge_range(row, 9, row + merge_line, 9, line.sale_order_line_product_uom_qty if line.sale_order_line_product_uom_qty else '', format_lines_14)
                            sheet.merge_range(row, 10, row + merge_line, 10, line.sale_line_calculate_packages if line.sale_line_calculate_packages else '', format_lines_14)
                            sheet.merge_range(row, 11, row + merge_line, 11, line.sale_line_sai if line.sale_line_sai else '', format_lines_14)
                            umu1 = _('有')
                            if line.product_id.is_no_unpacking_product:
                                umu1 = _('無')
                            umu2 = _('有')
                            if line.product_id.is_no_assembly_product:
                                umu2 = _('無')
                            sheet.merge_range(row, 12, row + merge_line, 12, umu1, format_lines_14)
                            sheet.merge_range(row, 13, row + merge_line, 13, umu2, format_lines_14)
                        sheet.merge_range(row, 14, row + merge_line, 14, '', format_lines_14)

                        row += merge_line + 1

                if row > 21:
                    last_content_row = row - 1
                    sheet.print_area(f'A1:O{last_content_row + 1}')
