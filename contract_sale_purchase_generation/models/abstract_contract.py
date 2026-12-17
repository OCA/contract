# Copyright 2026 Kenta Nakayama
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import _, api, models
from odoo.exceptions import ValidationError


class ContractAbstractContract(models.AbstractModel):
    _inherit = "contract.abstract.contract"

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super().fields_get(allfields=allfields, attributes=attributes)
        if "generation_type" in res and "selection" in res["generation_type"]:
            default_type = self.env.context.get("default_contract_type")
            if default_type == "sale":
                res["generation_type"]["selection"] = [
                    opt
                    for opt in res["generation_type"]["selection"]
                    if opt[0] != "purchase"
                ]
            elif default_type == "purchase":
                res["generation_type"]["selection"] = [
                    opt
                    for opt in res["generation_type"]["selection"]
                    if opt[0] != "sale"
                ]
        return res

    @api.onchange("contract_type")
    def _onchange_contract_type_generation_type(self):
        for rec in self:
            if rec.contract_type == "purchase" and rec.generation_type == "sale":
                rec.generation_type = "invoice"
            elif rec.contract_type == "sale" and rec.generation_type == "purchase":
                rec.generation_type = "invoice"

    @api.constrains("contract_type", "generation_type")
    def _check_contract_type_generation_type(self):
        for rec in self:
            if rec.contract_type == "purchase" and rec.generation_type == "sale":
                raise ValidationError(
                    _("For a purchase contract, Generation Type cannot be 'sale'.")
                )
            if rec.contract_type == "sale" and rec.generation_type == "purchase":
                raise ValidationError(
                    _("For a sale contract, Generation Type cannot be 'purchase'.")
                )
