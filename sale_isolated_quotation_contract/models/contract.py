# Copyright 2026 KMEE
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ContractContract(models.Model):
    _inherit = "contract.contract"

    sale_quotation_id = fields.Many2one(
        comodel_name="sale.order",
        string="Quotation",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index="btree_not_null",
        help="Quotation this contract was created from.",
    )

    def action_show_sale_quotation(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.sale_quotation_id.id,
            "context": {"default_order_sequence": False, "order_sequence": False},
        }
