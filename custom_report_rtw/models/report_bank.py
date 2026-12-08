def get_invoice_bank_lines(user):
    # 振込先は販売担当者のデフォルト会社の口座保持者に登録した先頭の銀行口座。支店名は銀行識別コード欄から取る
    accounts = user.sudo().company_id.partner_id.bank_ids.filtered('active')
    if not accounts:
        return '', '', ''
    account = accounts[0]
    return account.bank_id.name or '', account.bank_id.bic or '', account.acc_number or ''
