# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ContractLine(models.Model):
    _inherit = "contract.line"

    def _is_one_time_locked(self):
        # Once invoiced, the line is closed: a section no longer changes it.
        self.ensure_one()
        return bool(self.last_date_invoiced)

    def _is_one_time_line(self):
        self.ensure_one()
        return self.is_one_time and not self.display_type

    def _is_one_time_end_line(self):
        self.ensure_one()
        return self._is_one_time_line() and self.one_time_invoice_timing == "end"

    def _is_one_time_end_pending(self):
        """An end line that has its end date but has not been invoiced yet."""
        self.ensure_one()
        return (
            self._is_one_time_end_line()
            and not self.is_canceled
            and bool(self.date_end)
            and not self.last_date_invoiced
        )

    def _get_one_time_date(self):
        """Date the one-time charge is invoiced for.

        With line recurrence, the line is due at the start of its next period,
        its start date. With contract recurrence, it goes with the invoice the
        contract is creating.
        """
        self.ensure_one()
        if self._is_one_time_end_line():
            return self.date_end
        dates = [self.next_period_date_start or self.date_start]
        if not self.contract_id.line_recurrence:
            dates.append(
                self.env.context.get("one_time_invoice_date")
                or self.recurring_next_date
            )
        dates = [date for date in dates if date]
        return max(dates) if dates else fields.Date.context_today(self)

    @api.depends("is_one_time", "one_time_invoice_timing")
    def _compute_recurring_next_date(self):
        res = super()._compute_recurring_next_date()
        for line in self:
            if line._is_one_time_end_line():
                # Due on its end date. With contract recurrence the contract
                # keeps its own dates and picks the line up when it is due
                # (see contract.contract), so the line holds no date then.
                line.recurring_next_date = (
                    line.date_end
                    if line._is_one_time_end_pending()
                    and line.contract_id.line_recurrence
                    else False
                )
            elif line._is_one_time_line() and line.contract_id.line_recurrence:
                # Due on its start date, whatever the invoicing type: a
                # post-paid one-time charge is not delayed by one period.
                line.recurring_next_date = line.next_period_date_start
        return res

    @api.constrains("recurring_next_date")
    def _check_recurring_next_date_recurring_invoices(self):
        # An "at the end" line has no date of next invoice until it gets an
        # end date, and none with contract recurrence.
        return super(
            ContractLine,
            self.filtered(lambda line: not line._is_one_time_end_line()),
        )._check_recurring_next_date_recurring_invoices()

    def _can_be_invoiced(self, date_ref):
        if self._is_one_time_end_line():
            return self._is_one_time_end_pending() and self.date_end <= date_ref
        return super()._can_be_invoiced(date_ref)

    def _get_period_to_invoice(
        self, last_date_invoiced, recurring_next_date, stop_at_date_end=True
    ):
        if not self._is_one_time_line() or not (
            recurring_next_date or self._is_one_time_end_line()
        ):
            return super()._get_period_to_invoice(
                last_date_invoiced,
                recurring_next_date,
                stop_at_date_end=stop_at_date_end,
            )
        one_time_date = self._get_one_time_date()
        return one_time_date, one_time_date, recurring_next_date

    def _update_last_date_invoiced(self):
        one_time_lines = self.filtered(lambda line: line._is_one_time_line())
        res = super(ContractLine, self - one_time_lines)._update_last_date_invoiced()
        for line in one_time_lines:
            # Close the line on the invoiced date: it has no next period and
            # no next invoice date any more, and the contract moves on to its
            # other lines.
            one_time_date = line._get_one_time_date()
            line.write({"last_date_invoiced": one_time_date, "date_end": one_time_date})
            if line._is_one_time_end_line():
                line.recurring_next_date = False
        return res

    @api.depends("is_one_time")
    def _compute_monthly_recurring(self):
        res = super()._compute_monthly_recurring()
        for line in self:
            if line.is_one_time:
                line.monthly_recurring = 0.0
        return res
