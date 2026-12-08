# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models


class ContractContract(models.Model):
    _inherit = "contract.contract"

    def _prepare_recurring_invoices_values(self, date_ref=False):
        # Pass the invoice date down to the lines, so that a one-time line is
        # closed on the date it was invoiced with.
        invoices_values = []
        for contract in self:
            invoices_values += super(
                ContractContract,
                contract.with_context(
                    one_time_invoice_date=date_ref or contract.recurring_next_date
                ),
            )._prepare_recurring_invoices_values(date_ref=date_ref)
        return invoices_values

    @api.depends(
        "contract_line_ids.date_end",
        "contract_line_ids.last_date_invoiced",
        "contract_line_ids.is_one_time",
        "contract_line_ids.one_time_invoice_timing",
    )
    def _compute_recurring_next_date(self):
        res = super()._compute_recurring_next_date()
        for contract in self.filtered(lambda c: not c.line_recurrence):
            # With contract recurrence, an "at the end" line goes with the
            # first invoice made on or after its end date. Once the other lines
            # are invoiced up to their end, the contract stays due for it.
            lines = contract.contract_line_ids
            end_dates = [
                line.date_end for line in lines if line._is_one_time_end_pending()
            ]
            if end_dates and all(
                line.is_canceled
                or (
                    line.date_end
                    and line.last_date_invoiced
                    and line.last_date_invoiced >= line.date_end
                )
                for line in lines
                if not line.display_type and not line._is_one_time_end_line()
            ):
                contract.recurring_next_date = min(end_dates)
        return res
