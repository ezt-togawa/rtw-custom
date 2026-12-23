from odoo import api, fields, models

OVERSEAS_HEADER_INITIAL = (
    ('ritzwell &', (
        "Ritzwell & Co.\n"
        "5-2-9 Itazuke Hakata-ku, Fukuoka 812-0888 Japan\n"
        "Tel: +81 92 584 2240\n"
        "E-mail: info@ritzwell.com\n"
        "VAT NO. NL 826346315B01"
    )),
    ('ritzwell ital', (
        "Ritzwell Italia s.r.l.\n"
        "Via Andegari 4, 20121 Milano Italy\n"
        "C.F. / P.IVA IT03408510133\n"
        "EORI IT03408510133"
    )),
)


class Company(models.Model):
    _inherit = "res.company"

    chop = fields.Binary("Company Chop Image", attachment=True,)
    overseas_report_header = fields.Text(
        string="海外帳票ヘッダ",
        help="海外見積書の右上と2ページ目(MAIN OFFICE)に、1行ずつそのまま出力する。"
             "担当者のデフォルト会社の文面が使われる。",
    )

    @api.model
    def _init_overseas_report_header(self):
        """未入力の会社にだけ初期値を登録する。入力済みの文面は変更しない。"""
        for company in self.sudo().search([]):
            if company.overseas_report_header:
                continue
            name = (company.name or '').strip().lower()
            for prefix, text in OVERSEAS_HEADER_INITIAL:
                if name.startswith(prefix):
                    company.overseas_report_header = text
                    break
