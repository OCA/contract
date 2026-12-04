# Copyright 2026 KMEE
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class SaleOrderLine(models.Model):
    """Simulate the field added by sale_product_pack."""

    _inherit = "sale.order.line"

    pack_parent_line_id = fields.Many2one(
        comodel_name="sale.order.line", string="Parent Pack", copy=False
    )
