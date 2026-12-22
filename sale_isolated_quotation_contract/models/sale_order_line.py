# Copyright 2026 KMEE
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _is_pack_component(self):
        """Tell if the line is a component of a product pack.

        The field comes from sale_product_pack, which is not a dependency.
        """
        self.ensure_one()
        return "pack_parent_line_id" in self._fields and bool(self.pack_parent_line_id)
