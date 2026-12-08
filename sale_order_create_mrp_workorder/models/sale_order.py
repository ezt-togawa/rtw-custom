# -*- coding: utf-8 -*-

from odoo import models


class sale_order(models.Model):
    _inherit = "sale.order"

    def action_confirm(self):
        result = super(sale_order, self).action_confirm()
        self.env['mrp.production'].search([
            ('sale_reference', 'in', self.mapped('name')),
            ('state', 'not in', ('cancel', 'done')),
        ])._add_inspection_workorder()
        return result
