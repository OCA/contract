# Copyright 2026 Kenta Nakayama
# License AGPL-3 - See http://www.gnu.org/licenses/agpl.html

from odoo import fields, models


class ContractAbstractContract(models.AbstractModel):
    _inherit = "contract.abstract.contract"

    purchase_autoconfirm = fields.Boolean()
    generation_type = fields.Selection(
        selection_add=[("purchase", "Purchase")],
    )
