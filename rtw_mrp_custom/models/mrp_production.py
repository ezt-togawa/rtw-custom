# -*- coding: utf-8 -*-
from odoo import models, fields, _, api
from odoo.exceptions import UserError
from odoo.tools import float_is_zero
from dateutil.parser import parse
from datetime import datetime

class MrpProductionCus(models.Model):
    _inherit = 'mrp.production'
    _cache = {}

    revised_edition_ids = fields.One2many(
        comodel_name="mrp.revised_edition",
        inverse_name="mrp_id",
        string="revised edition")
    tag_ids = fields.Many2many('mrp.production.tag', string='製造タグ', context={'active_test': False})
    prod_parts_arrival_schedule = fields.Char(string="製造部材入荷予定", store=True)
    is_drag_drop_calendar = fields.Boolean()
    mrp_ship_address_id = fields.Many2one(comodel_name='mrp.ship.address', string="最終配送先")
    combined_shipment = fields.Char(string='同梱',compute = "_combined_shipment_compute")
    working_notes = fields.Char(string='作業メモ')
    address_ship = fields.Selection([ ('倉庫', '倉庫'),
    ('直送', '直送'),
    ('デポ１', 'デポ１'),
    ('デポ２', 'デポ２')], string="送付先")
    waypoint_option = fields.Text(compute="_compute_waypoint_option")
    storehouse_id = fields.Many2one(comodel_name='stock.warehouse', string="倉庫")
    duration = fields.Float('Duration', help="Track duration in hours.")
    color = fields.Integer(string='Event Color', default=1)
    sales_order = fields.Char(string='販売オーダー', compute="_compute_sales_order")
    sale_line_product_type = fields.Selection(related='origin_sale_line_id.p_type', string='製品タイプ')
    calendar_display_name = fields.Text(compute="_compute_display_name_calendar", store=True)
    shipping = fields.Char(compute="_compute_shipping", compute_sudo=True, string="送付先")
    
    days_remaining = fields.Integer(string='Days Remaining', compute='_compute_days_remaining')
    # 製造開始予定日再計算フラグ＆製造画面変更マーククリアのトリガー
    is_calc_planned_start = fields.Boolean(default=False, store=True)
    can_edit_date_planned_start = fields.Boolean(compute='_compute_can_edit_date_planned_start')

    has_started_workorder = fields.Boolean(compute='_compute_workorder_started')
    workorder_progress_text = fields.Char(compute='_compute_workorder_started')

    @api.depends('workorder_ids.state', 'state')
    def _compute_workorder_started(self):
        for production in self:
            workorders = production.workorder_ids.filtered(lambda w: w.state != 'cancel')
            in_progress = len(workorders.filtered(lambda w: w.state == 'progress'))
            done = len(workorders.filtered(lambda w: w.state == 'done'))
            production.has_started_workorder = bool(in_progress or done)
            show = production.has_started_workorder and production.state in ('confirmed', 'progress', 'to_close')
            production.workorder_progress_text = \
                '作業着手済み：作業オーダー 進行中%s・完了%s／全%s' % (in_progress, done, len(workorders)) if show else False

    @api.depends_context('uid')
    def _compute_can_edit_date_planned_start(self):
        can_edit = self.env.user.has_group('rtw_mrp_custom.group_mrp_production_done')
        for record in self:
            record.can_edit_date_planned_start = can_edit

    @api.depends('date_planned_start')
    def _compute_days_remaining(self):
        today = datetime.today().date()
        for record in self:
            if record.date_planned_start:
                days_remaining = (record.date_planned_start.date() - today).days
                record.days_remaining = days_remaining
            else:
                record.days_remaining = 999

    def _combined_shipment_compute(self):
        for line in self:
            if line.sale_reference:
                sale_order = self.env['sale.order'].search([('name', '=', line.sale_reference)], limit=1)
                if sale_order:
                    sale_order_line = self.env['sale.order.line'].search([
                    ("order_id", "=", sale_order.id),
                    ("product_id", "=", line.product_id.id)
                ], limit=1)
                    if sale_order_line:
                        for order_line in sale_order_line:
                            if order_line.combined_shipment:
                                line.combined_shipment = order_line.combined_shipment.name
                            else:
                                line.combined_shipment = False
                    else:
                        line.combined_shipment = False
                else:
                    line.combined_shipment = False
            else:
                line.combined_shipment = False

    @api.depends('address_ship')
    def _compute_waypoint_option(self):
        sale_order = self.env['sale.order'].search([('name', '=', self.sale_reference)], limit=1)
        if self.address_ship == "デポ１":
            self.waypoint_option = sale_order.waypoint.name
        elif self.address_ship == "デポ２":
            self.waypoint_option = sale_order.waypoint_2.name
        else:
            self.waypoint_option = ""        

    @api.depends('address_ship', 'storehouse_id.name', 'sale_reference')
    @api.depends_context('lang')
    def _compute_shipping(self):
        labels = dict(self._fields['address_ship']._description_selection(self.env))
        for line in self:
            name = False
            if line.address_ship == "倉庫":
                name = line.storehouse_id.name
            elif line.address_ship in ("デポ１", "デポ２"):
                sale_order = self.env['sale.order'].search([('name', '=', line.sale_reference)], limit=1)
                depot = sale_order.waypoint if line.address_ship == "デポ１" else sale_order.waypoint_2
                name = depot.name
            line.shipping = name or labels.get(line.address_ship, "")
            
    def _compute_sales_order(self):
        for line in self:
            order_no = ''
            if line.origin:
                if '/MO/' not in line.origin:
                    order_no = line.origin
                else:
                    source_mo = self.env['mrp.production'].search([('name', '=', line.origin)], limit=1)
                    while source_mo and source_mo.origin and '/MO/' in source_mo.origin:
                        source_mo = self.env['mrp.production'].search([('name', '=', source_mo.origin)], limit=1)

                    if source_mo:
                        order_no = source_mo.origin
                    else:
                        order_no = line.origin

            line.sales_order = order_no

    @api.model
    def create(self, vals):
        record = super(MrpProductionCus, self).create(vals)
        if 'address_ship' not in vals:
            if record.is_child_mo:
                record.address_ship = '倉庫'
                record._onchange_address_ship()
            else:
                sale_order = self.env['sale.order'].search([('name', '=', record.sale_reference)], limit=1)
                warehouse_name = record.picking_type_id.warehouse_id.name
                if warehouse_name in ["糸島工場","日東木工","アサヒ", "酒見椅子", "ベストリビング"]:
                    if sale_order.sipping_to:
                        if sale_order.sipping_to == 'direct':
                            record.address_ship = '直送' 
                        else:
                            record.address_ship = '倉庫'
                        record._onchange_address_ship()
                    else:
                        record.address_ship = '倉庫'
                    record._onchange_address_ship()
                else:
                    if sale_order.sipping_to:
                        if sale_order.sipping_to == 'direct':
                            record.address_ship = '直送' 
                        else:
                            record.address_ship = 'デポ１'
                        record._onchange_address_ship()
                    else:
                        record.address_ship = 'デポ１'
                    record._onchange_address_ship()
        return record

    @api.onchange('address_ship')
    def _onchange_address_ship(self):
        for record in self:
            warehouse = False
            if record.is_child_mo and record.address_ship == '倉庫':
                source_mo = self.env["mrp.production"].search([('name', '=', record.origin)], limit=1)
                if source_mo and source_mo.move_raw_ids:
                    for move in source_mo.move_raw_ids:
                        if move.product_id.id == record.product_id.id:
                            biggest_move_id = self.env['stock.move'].search(
                                [('origin', '=', source_mo.name), ('product_id', '=', move.product_id.id)],
                                order='id desc', limit=1)
                            if biggest_move_id:
                                warehouse = self.env["stock.warehouse"].search(
                                    [('lot_stock_id', '=', biggest_move_id.location_dest_id.id)], limit=1)
            # source mo
            elif record.address_ship == '倉庫':
                shiratani = self.env["stock.warehouse"].search([('name', '=', '白谷運輸')], limit=1)
                warehouse= shiratani.id or False
            record.storehouse_id = warehouse

    def create_revised_edition(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.revised_edition',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_mrp_id': self.id,
                'default_owner_id': self.env.user.id,
            }
        }

    @api.depends('is_drag_drop_calendar', 'itoshima_shipping_date', 'sale_reference')
    def _compute_display_name_calendar(self):
        for record in self:
            display_name = ''
            if record.is_drag_drop_calendar:
                display_name = '[✔] '

            order_no = record.sale_reference or ''
            product_no = ''
            date_planned = ''

            if record.product_id and record.product_id.product_no:
                product_no = record.product_id.product_no
            elif record.product_id and not record.product_id.product_no and record.product_id.name:
                product_no = record.product_id.name
            if record.itoshima_shipping_date:
                date_planned = str(record.itoshima_shipping_date)

            if order_no:
                if product_no and date_planned:
                    display_name += f'{order_no}/{product_no}/{date_planned}'
                elif product_no:
                    display_name += f'{order_no}/{product_no}'
                elif date_planned:
                    display_name += f'{order_no}/{date_planned}'
                else:
                    display_name += order_no
            elif product_no:
                if date_planned:
                    display_name += f'{product_no}/{date_planned}'
                else:
                    display_name += product_no
            elif date_planned:
                display_name += date_planned

            record.calendar_display_name = display_name


    @api.depends(lambda self: (self._rec_name,) if self._rec_name else ())
    def _compute_display_name(self):
        # カレンダー/製造オーダー画面表示にCallされてタイトルの変更マークの判定を行う
        for record in self:
            if record.is_calc_planned_start:
                # 製造開始予定日が自動再計算された場合は除外（編集扱いにしない）
                record.color = 1
                record.is_drag_drop_calendar = False
                record.is_calc_planned_start = False

            elif record.is_drag_drop_calendar and record.color != 4:
                record.color = 4

            record.display_name = record.calendar_display_name

    def _check_can_change_date_planned_start(self, vals):
        ctx = self.env.context
        if self.env.su or ctx.get('rtw_auto_calc_date_planned_start') or ctx.get('force_date') \
                or ctx.get('import_file'):
            return
        if self.env.user.has_group('rtw_mrp_custom.group_mrp_production_done'):
            return
        new_date = fields.Datetime.to_datetime(vals.get('date_planned_start'))
        if any(record.date_planned_start != new_date for record in self):
            raise UserError(_("製造開始予定日を変更する権限がありません。"))

    def _write_with_started_workorders(self, vals):
        if 'date_planned_start' not in vals or self.env.context.get('force_date'):
            return super(MrpProductionCus, self).write(vals)
        started = self.filtered(
            lambda p: p.is_planned and any(w.state in ('progress', 'done') for w in p.workorder_ids))
        if not started:
            return super(MrpProductionCus, self).write(vals)

        for production in started:
            if production.state in ('done', 'cancel'):
                raise UserError(_('You cannot move a manufacturing order once it is cancelled or done.'))

        res = True
        others = self - started
        if others:
            res = super(MrpProductionCus, others).write(vals)
        # force_date：全作業オーダーの計画解除を避け、未着手分だけ後段で解除する
        res = super(MrpProductionCus, started.with_context(force_date=True)).write(vals) and res
        for production in started:
            not_started = production.workorder_ids.filtered(lambda w: w.state in ('pending', 'ready'))
            not_started.leave_id.unlink()
            not_started.write({'date_planned_start': False, 'date_planned_finished': False})
            move_vals = production._get_move_finished_values(
                production.product_id, production.product_uom_qty, production.product_uom_id)
            production.move_finished_ids.write({'date': move_vals['date']})
        return res

    def _compute_state(self):
        super(MrpProductionCus, self)._compute_state()
        # 作業オーダーの状態は製造オーダーの状態に反映しない（完成数量・消費数量の入力による「進行中」は標準どおり）
        for production in self.filtered(lambda p: p.workorder_ids and p.state in ('progress', 'to_close')):
            has_input = not float_is_zero(production.qty_producing, precision_rounding=production.product_uom_id.rounding) \
                or any(not float_is_zero(move.quantity_done, precision_rounding=move.product_uom.rounding or move.product_id.uom_id.rounding)
                       for move in production.move_raw_ids)
            production.state = 'progress' if has_input else 'confirmed'

    def _plan_workorders(self, replan=False):
        # 製造開始予定日と実作業は切り離す（再計画しても製造開始予定日は変えない）
        return super(MrpProductionCus, self.with_context(rtw_keep_planned_start=True))._plan_workorders(replan=replan)

    def write(self, vals):
        ctx = self.env.context
        if 'date_planned_start' in vals and ctx.get('force_date') \
                and (ctx.get('rtw_skip_mo_start_sync') or ctx.get('rtw_keep_planned_start')):
            vals = {key: value for key, value in vals.items() if key != 'date_planned_start'}
            if not vals:
                return True

        # 実績開始日時は最初の作業オーダーの開始時だけ記録する
        if 'date_start' in vals and ctx.get('rtw_workorder_start') and all(self.mapped('date_start')):
            vals = {key: value for key, value in vals.items() if key != 'date_start'}
            if not vals:
                return True

        if 'date_planned_start' in vals:
            self._check_can_change_date_planned_start(vals)

        old_date_planned_start = {record.id: record.date_planned_start for record in self}

        res = self._write_with_started_workorders(vals)
        for record in self:
            if 'date_planned_start' in vals:
                old_date_planned = old_date_planned_start.get(record.id)
                new_date_planned = vals['date_planned_start']
                if isinstance(new_date_planned, str):
                    new_date_planned = parse(new_date_planned)

                # dragging date_planned_start ( mrp_calendar or mrp_form)
                if new_date_planned and old_date_planned:
                    # 更新時と販売からの更新契機ではない場合のみドラッグor製造画面での製造開始予定の更新と判断する
                    if (record.create_date != record.write_date) and not record.is_calc_planned_start:
                        record.is_drag_drop_calendar = True

                    if new_date_planned < old_date_planned:
                        po = self.env["purchase.order"].search([('origin', 'ilike', record.name)])
                        if po:
                            for p in po:
                                p.check_schedule_boolean = True

                        mo_child = self.env["mrp.production"].search([('mrp_reference', 'ilike', record.name)])
                        if mo_child:
                            for mo in mo_child:
                                po_child = self.env["purchase.order"].search([('origin', 'ilike', mo.name)])
                                if po_child:
                                    for po in po_child:
                                        po.check_schedule_boolean = True
        return res

    def is_calc_date(self, sale_order_line=None):
        """
        製造オーダーの製造開始日の再計算判定
        　↓再計算実施:True
            1.新規作成時：無条件で確認ボタン押下時に計算実施（sale.order.calc_date_planned_start）、この関数通らない
            2.販売の発送予定日or白谷到着日 どちらかの更新、都合2回Callされる（2回目がis_calc_planned_start=True、表示名のマークはクリア）
        　↓再計算しない:False
            1.製造オーダーで製造開始予定日を直修正（is_drag_drop_calendar情報がある、表示名にマークが付く）
            2.製造カレンダーでドラッグして製造開始予定日を修正（is_drag_drop_calendar情報がある、表示名にマークが付く）
            3.配送で白谷到着日を修正（is_drag_drop_calendar情報がなし＆is_calc_planned_start=False）
            　→製造/運送/配送 は更新されるが販売は更新されない、白谷到着日は販売とはズレたまま保持
        """
        calc = False
        if sale_order_line: # 販売明細がある場合は販売側更新契機
            if self.shiratani_date != sale_order_line.shiratani_date:
                self.shiratani_date = sale_order_line.shiratani_date
                calc = True
            if self.estimated_shipping_date != sale_order_line.order_id.estimated_shipping_date:
                self.estimated_shipping_date = sale_order_line.order_id.estimated_shipping_date
                calc = True
            return calc

        if self.is_calc_planned_start: # 販売更新契機の時にTrueになる
            calc = True
        elif self.is_drag_drop_calendar:
            # ドラッグorMRP更新情報があった時点で製造の更新起因が確定
            calc = False
        return calc

class SaleOrder(models.Model):
    _inherit = "sale.order"

    def action_confirm(self):
        result = super(SaleOrder, self).action_confirm()
        if self.estimated_shipping_date:
            mrp_production = self.env['mrp.production'].search(
                [('sale_reference', '=', self.name)])
            if mrp_production:
                for mrp in mrp_production:
                    mrp.write({"estimated_shipping_date": self.estimated_shipping_date})
        return result

    def action_view_mrp_production(self):
        self.ensure_one()
        procurement_groups = self.env['procurement.group'].search([('sale_id', 'in', self.ids)])
        mrp_production_ids = set(
            procurement_groups.stock_move_ids.created_production_id.procurement_group_id.mrp_production_ids.ids) | \
                             set(procurement_groups.mrp_production_ids.ids)
        action = {
            'res_model': 'mrp.production',
            'type': 'ir.actions.act_window',
        }
        if len(mrp_production_ids) == 1:
            action.update({
                'view_mode': 'form',
                'res_id': mrp_production_ids.pop(),
            })
        else:
            tree_view_id = self.env.ref('rtw_mrp_custom.sale_to_mrp_list_view_tree').id
            action.update({
                'name': _("Manufacturing Orders Generated by %s", self.name),
                'domain': [('id', 'in', list(mrp_production_ids))],
                'view_mode': 'tree,form',
                'views': [(tree_view_id, 'tree'), (False, 'form')]
            })
        return action