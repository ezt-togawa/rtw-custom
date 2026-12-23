def get_invoice_bank_lines(user):
    # 振込先は販売担当者のデフォルト会社の口座保持者に登録した先頭の銀行口座。支店名は銀行識別コード欄から取る
    accounts = user.sudo().company_id.partner_id.bank_ids.filtered('active')
    if not accounts:
        return '', '', ''
    account = accounts[0]
    return account.bank_id.name or '', account.bank_id.bic or '', account.acc_number or ''


def get_report_salesperson(order):
    # 販売担当者が空のときだけ、商談の担当者、取引先の担当営業の順で補う
    lead_user = order.opportunity_id.user_id if 'opportunity_id' in order._fields else order.env['res.users']
    return order.user_id or lead_user or order.partner_id.user_id
