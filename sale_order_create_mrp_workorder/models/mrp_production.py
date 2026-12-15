# -*- coding: utf-8 -*-

from odoo import models


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    def _get_inspection_sale_line(self):
        self.ensure_one()
        SaleLine = self.env['sale.order.line']
        moves = self.move_dest_ids
        for _hop in range(10):
            if not moves:
                break
            line = SaleLine.search([('move_ids', 'in', moves.ids)], limit=1)
            if line:
                return line
            moves = moves.move_dest_ids
        return SaleLine

    def _add_inspection_workorder(self):
        """最終製品のMOに検品の作業オーダーを追加する（海外: wk_001、海外以外の特注: wk_002）。同じ作業センターが既にあれば追加しない"""
        for mrp in self:
            line = mrp._get_inspection_sale_line()
            if not line:
                continue
            if line.order_id.overseas:
                workorder_code = 'wk_001'
            elif line.p_type == 'custom':
                workorder_code = 'wk_002'
            else:
                continue
            workcenter = self.env['mrp.workcenter'].search([('code', '=', workorder_code)], limit=1)
            if not workcenter or workcenter in mrp.workorder_ids.workcenter_id:
                continue
            self.env['mrp.workorder'].create({
                'name': workcenter.name,
                'workcenter_id': workcenter.id,
                'production_id': mrp.id,
                'product_uom_id': mrp.product_uom_id.id,
                'consumption': 'flexible',
            })
