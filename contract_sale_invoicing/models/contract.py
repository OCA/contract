# Copyright 2018 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ContractContract(models.Model):
    _inherit = "contract.contract"

    invoicing_sales = fields.Boolean(
        string="Invoice Pending Sales Orders",
        help="If checked include sales with same analytic account to invoice "
        "in contract invoice creation.",
    )
    invoicing_sales_into_contract = fields.Boolean(
        help="If checked, include the sales order lines "
        "in the contract invoice instead of creating separate invoices.",
    )

    def _recurring_create_invoice(self, date_ref=False):
        invoices = super()._recurring_create_invoice(date_ref)
        invoice_by_contract = {
            contract.id: invoice
            for invoice in invoices
            for contract in invoice.invoice_line_ids.mapped(
                "contract_line_id.contract_id"
            )
        }
        for contract in self:
            if not contract.invoicing_sales or not contract.recurring_next_date:
                continue
            sales = self.env["sale.order"].search(
                [
                    (
                        "order_line.distribution_analytic_account_ids",
                        "in",
                        contract.group_id.ids,
                    ),
                    (
                        "partner_invoice_id",
                        "child_of",
                        contract.partner_id.commercial_partner_id.ids,
                    ),
                    ("invoice_status", "=", "to invoice"),
                    (
                        "date_order",
                        "<=",
                        f"{contract.recurring_next_date} 23:59:59",
                    ),
                ]
            )
            sales = sales.with_context(filter_on_analytic_account=contract.group_id.id)
            sale_lines_to_invoice = sales._get_invoiceable_lines()
            if not sale_lines_to_invoice:
                continue
            # Add sales lines to existing invoice
            sales = sale_lines_to_invoice.order_id
            invoice = invoice_by_contract.get(contract.id)
            if contract.invoicing_sales_into_contract and invoice:
                next_sequence = (
                    max(invoice.invoice_line_ids.mapped("sequence"), default=0) + 1
                )
                invoice_line_vals_list = [
                    {
                        **sale_line._prepare_invoice_line(sequence=sequence),
                        "move_id": invoice.id,
                    }
                    for sequence, sale_line in enumerate(
                        sale_lines_to_invoice, start=next_sequence
                    )
                ]
                self.env["account.move.line"].create(invoice_line_vals_list)
            else:
                # Create separate invoices for sales
                invoices |= sales._create_invoices()
        return invoices
