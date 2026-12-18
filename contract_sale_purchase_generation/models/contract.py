# Copyright 2026 Kenta Nakayama
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import models


class ContractContract(models.Model):
    _inherit = "contract.contract"

    def _compute_sale_count(self):
        if not self.env["sale.order.line"].check_access_rights(
            "read", raise_exception=False
        ):
            self.sale_count = 0
            return
        return super()._compute_sale_count()

    def _compute_purchase_count(self):
        if not self.env["purchase.order.line"].check_access_rights(
            "read", raise_exception=False
        ):
            self.purchase_count = 0
            return
        return super()._compute_purchase_count()
