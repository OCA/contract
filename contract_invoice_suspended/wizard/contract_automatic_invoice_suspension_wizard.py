# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ContractAutomaticInvoiceSuspensionWizard(models.TransientModel):
    _name = "contract.automatic.invoice.suspension.wizard"
    _description = "Contract Automatic Invoice Suspension Wizard"

    contract_id = fields.Many2one(
        string="Contract",
        comodel_name="contract.contract",
        required=True,
        readonly=True,
    )

    reason_id = fields.Many2one(
        string="Suspension Reason",
        comodel_name="contract.automatic.invoice.suspension.reason",
        required=True,
    )

    def action_confirm(self):
        self.ensure_one()
        self.contract_id.write(
            {
                "is_auto_invoice_suspended": True,
                "auto_invoice_suspended_reason_id": self.reason_id.id,
            }
        )
        return {"type": "ir.actions.act_window_close"}
