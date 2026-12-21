# Copyright 2017 LasLabs Inc.
# Copyright 2018 ACSONE SA/NV.
# Copyright 2020 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import re
import warnings

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# Months equivalent per recurrence unit (to normalise amounts to monthly)
_MONTHS_PER_RULE = {
    "daily": 1.0 / 30.0,
    "weekly": 7.0 / 30.0,
    "monthly": 1.0,
    "monthlylastday": 1.0,
    "quarterly": 3.0,
    "semesterly": 6.0,
    "yearly": 12.0,
}


class ContractLine(models.Model):
    _name = "contract.line"
    _description = "Contract Line"
    _inherit = [
        "contract.template.line",
        "analytic.mixin",
    ]
    _order = "sequence,id"

    sequence = fields.Integer()
    contract_id = fields.Many2one(
        comodel_name="contract.contract",
        string="Contract",
        required=True,
        index=True,
        auto_join=True,
        ondelete="cascade",
    )
    # replace from abstract to add the store=True
    partner_id = fields.Many2one(store=True)
    currency_id = fields.Many2one(related="contract_id.currency_id")
    create_invoice_visibility = fields.Boolean(
        compute="_compute_create_invoice_visibility"
    )
    active = fields.Boolean(
        string="Active",
        related="contract_id.active",
        store=True,
        readonly=True,
    )
    product_id = fields.Many2one(index=True)

    @api.depends("name", "date_start")
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.date_start} - {rec.name}"

    @api.model
    def _compute_first_recurring_next_date(
        self,
        date_start,
        recurring_invoicing_type,
        recurring_rule_type,
        recurring_interval,
    ):
        # deprecated method for backward compatibility
        return self.get_next_invoice_date(
            date_start,
            recurring_invoicing_type,
            self._get_default_recurring_invoicing_offset(
                recurring_invoicing_type, recurring_rule_type
            ),
            recurring_rule_type,
            recurring_interval,
            max_date_end=False,
        )

    def _get_analytic_distribution_arguments(self):
        self.ensure_one()
        partner_categ_ids = self.contract_id.partner_id.category_id.ids
        return {
            "product_id": self.product_id.id,
            "product_categ_id": self.product_id.categ_id.id,
            "partner_id": self.contract_id.partner_id.id,
            "partner_category_id": partner_categ_ids,
            "company_id": self.company_id.id,
        }

    @api.depends("contract_id.partner_id", "product_id")
    def _compute_analytic_distribution(self):
        for line in self:
            if not line.display_type:
                distribution = line.env[
                    "account.analytic.distribution.model"
                ]._get_distribution(line._get_analytic_distribution_arguments())
                line.analytic_distribution = distribution or line.analytic_distribution

    @api.constrains("recurring_next_date", "date_start")
    def _check_recurring_next_date_start_date(self):
        for line in self:
            if (
                line.display_type in ("line_section", "line_note")
                or not line.recurring_next_date
            ):
                continue
            if line.date_start and line.recurring_next_date:
                if line.date_start > line.recurring_next_date - relativedelta(
                    days=line.recurring_invoicing_offset
                ):
                    raise ValidationError(
                        self.env._(
                            "You can't have a date of next invoice anterior "
                            "to the start of the contract line '%s'"
                        )
                        % line.name
                    )

    @api.constrains(
        "date_start", "date_end", "last_date_invoiced", "recurring_next_date"
    )
    def _check_last_date_invoiced(self):
        for rec in self.filtered("last_date_invoiced"):
            if rec.date_end and rec.date_end < rec.last_date_invoiced:
                raise ValidationError(
                    self.env._(
                        "You can't have the end date before the date of last "
                        "invoice for the contract line '%s'"
                    )
                    % rec.name
                )
            if not rec.contract_id.line_recurrence:
                continue
            if rec.date_start and rec.date_start > rec.last_date_invoiced:
                raise ValidationError(
                    self.env._(
                        "You can't have the start date after the date of last "
                        "invoice for the contract line '%s'"
                    )
                    % rec.name
                )
            if (
                rec.recurring_next_date
                and rec.recurring_next_date
                - relativedelta(days=rec.recurring_invoicing_offset)
                <= rec.last_date_invoiced
            ):
                raise ValidationError(
                    self.env._(
                        "You can't have the next invoice date before the date "
                        "of last invoice for the contract line '%s'"
                    )
                    % rec.name
                )

    @api.constrains("recurring_next_date")
    def _check_recurring_next_date_recurring_invoices(self):
        for rec in self:
            if not rec.recurring_next_date and (
                not rec.date_end
                or not rec.last_date_invoiced
                or rec.last_date_invoiced < rec.date_end
            ):
                raise ValidationError(
                    self.env._(
                        "You must supply a date of next invoice for contract "
                        "line '%s'"
                    )
                    % rec.name
                )

    @api.constrains("date_start", "date_end")
    def _check_start_end_dates(self):
        for line in self.filtered("date_end"):
            if line.date_start and line.date_end:
                if line.date_start > line.date_end:
                    raise ValidationError(
                        self.env._(
                            "Contract line '%s' start date can't be later than"
                            " end date"
                        )
                        % line.name
                    )

    @api.depends(
        "display_type",
        "is_recurring_note",
        "recurring_next_date",
        "date_start",
        "date_end",
    )
    def _compute_create_invoice_visibility(self):
        # TODO: depending on the lines, and their order, some sections
        # have no meaning in certain invoices
        today = fields.Date.context_today(self)
        for rec in self:
            if (
                (not rec.display_type or rec.is_recurring_note)
                and rec.date_start
                and today >= rec.date_start
            ):
                rec.create_invoice_visibility = bool(rec.recurring_next_date)
            else:
                rec.create_invoice_visibility = False

    def _prepare_invoice_line(self):
        self.ensure_one()
        dates = self._get_period_to_invoice(
            self.last_date_invoiced, self.recurring_next_date
        )
        name = self._insert_markers(dates[0], dates[1])
        return {
            "quantity": self._get_quantity_to_invoice(*dates),
            "product_uom_id": self.uom_id.id,
            "discount": self.discount,
            "contract_line_id": self.id,
            "analytic_distribution": self.analytic_distribution,
            "sequence": self.sequence,
            "name": name,
            "price_unit": self.price_unit,
            "display_type": self.display_type or "product",
            "product_id": self.product_id.id,
        }

    def _get_period_to_invoice(
        self, last_date_invoiced, recurring_next_date, stop_at_date_end=True
    ):
        # TODO this method can now be removed, since
        # TODO self.next_period_date_start/end have the same values
        self.ensure_one()
        if not recurring_next_date:
            return False, False, False
        first_date_invoiced = (
            last_date_invoiced + relativedelta(days=1)
            if last_date_invoiced
            else self.date_start
        )
        last_date_invoiced = self.get_next_period_date_end(
            first_date_invoiced,
            self.recurring_rule_type,
            self.recurring_interval,
            max_date_end=(self.date_end if stop_at_date_end else False),
            next_invoice_date=recurring_next_date,
            recurring_invoicing_type=self.recurring_invoicing_type,
            recurring_invoicing_offset=self.recurring_invoicing_offset,
        )
        return first_date_invoiced, last_date_invoiced, recurring_next_date

    def _translate_marker_month_name(self, month_name):
        months = {
            "01": self.env._("January"),
            "02": self.env._("February"),
            "03": self.env._("March"),
            "04": self.env._("April"),
            "05": self.env._("May"),
            "06": self.env._("June"),
            "07": self.env._("July"),
            "08": self.env._("August"),
            "09": self.env._("September"),
            "10": self.env._("October"),
            "11": self.env._("November"),
            "12": self.env._("December"),
        }
        return months[month_name]

    def _insert_markers(self, first_date_invoiced, last_date_invoiced):
        self.ensure_one()
        lang_obj = self.env["res.lang"]
        lang = lang_obj.search([("code", "=", self.contract_id.partner_id.lang)])
        date_format = lang.date_format or "%m/%d/%Y"
        name = self.name
        # A line without a period (e.g. no next date) leaves its markers empty
        name = name.replace(
            "#START#",
            first_date_invoiced.strftime(date_format) if first_date_invoiced else "",
        )
        name = name.replace(
            "#END#",
            last_date_invoiced.strftime(date_format) if last_date_invoiced else "",
        )
        month_name = ""
        if first_date_invoiced:
            month_name = self.with_context(lang=lang.code)._translate_marker_month_name(
                first_date_invoiced.strftime("%m")
            )
        name = name.replace("#INVOICEMONTHNAME#", month_name)
        return name

    def _update_recurring_next_date(self):
        warnings.warn(
            "Deprecated _update_recurring_next_date, "
            "use _update_last_date_invoiced instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self._update_last_date_invoiced()

    def _update_last_date_invoiced(self):
        for rec in self:
            last_date_invoiced = rec.next_period_date_end
            rec.write(
                {
                    "last_date_invoiced": last_date_invoiced,
                }
            )

    def _can_be_invoiced(self, date_ref):
        self.ensure_one()
        return (
            not self.is_canceled
            and self.recurring_next_date
            and self.recurring_next_date <= date_ref
            and self.next_period_date_start
        )

    @api.model
    def get_view(self, view_id=None, view_type="form", **options):
        default_contract_type = self.env.context.get("default_contract_type")
        if view_type == "list" and default_contract_type == "purchase":
            view_id = self.env.ref("contract.contract_line_supplier_tree_view").id
        if view_type == "form":
            if default_contract_type == "purchase":
                view_id = self.env.ref("contract.contract_line_supplier_form_view").id
            elif default_contract_type == "sale":
                view_id = self.env.ref("contract.contract_line_customer_form_view").id
        return super().get_view(view_id, view_type, **options)

    monthly_recurring = fields.Monetary(
        compute="_compute_monthly_recurring",
        store=True,
        currency_field="currency_id",
    )

    @api.depends(
        "display_type",
        "price_subtotal",
        "recurring_rule_type",
        "recurring_interval",
    )
    def _compute_monthly_recurring(self):
        for line in self:
            if line.display_type:
                line.monthly_recurring = 0.0
                continue
            months = _MONTHS_PER_RULE.get(line.recurring_rule_type, 1.0) * (
                line.recurring_interval or 1
            )
            line.monthly_recurring = line.price_subtotal / months if months else 0.0

    def _get_quantity_to_invoice(
        self, period_first_date, period_last_date, invoice_date
    ):
        self.ensure_one()
        return self.quantity if not self.display_type else 0.0

    def _get_contract_line_total_value(self):
        """Return the total value of this contract line over its full period.

        Raises UserError if the line has no date_end, since a
        total cannot be computed without a known end date.
        """
        self.ensure_one()
        if not self.date_end:
            raise UserError(
                _(
                    "Cannot compute total value for contract line '%s': "
                    "no end date is set.",
                    self.display_name,
                )
            )

        period_length = self.get_relative_delta(
            self.recurring_rule_type, self.recurring_interval
        )
        currency = (
            self.contract_id.pricelist_id.currency_id
            if self.contract_id.pricelist_id
            else self.currency_id
        )

        current_period_start = self.date_start
        total_amount = 0.0
        while current_period_start <= self.date_end:
            current_period_end = (
                current_period_start + period_length - relativedelta(days=1)
            )
            if current_period_end > self.date_end:
                current_period_end = self.date_end
            qty = self._get_quantity_to_invoice(
                current_period_start,
                current_period_end,
                current_period_start,  # Mock an invoice date at period start
            )
            subtotal = qty * self.price_unit * (1 - (self.discount / 100.0))
            if currency:
                subtotal = currency.round(subtotal)
            total_amount += subtotal
            current_period_start += period_length
        return total_amount

    def _get_portal_placeholders(self):
        """Return the available placeholders and their translated labels.
        Override this method to add custom placeholders.
        """
        return {
            "#START#": self.env._("Start date"),
            "#END#": self.env._("End date"),
            "#INVOICEMONTHNAME#": self.env._("Invoice month"),
        }

    def _get_portal_description_parts(self):
        """Split the contract line description into text and placeholders.
        Return a list of (text, is_placeholder) tuples so that the portal
        can display translated placeholders as badges while preserving
        the original description.
        """
        self.ensure_one()
        placeholders = self._get_portal_placeholders()
        if not placeholders:
            return [(self.name or "", False)]
        pattern = f"({'|'.join(map(re.escape, placeholders))})"
        return [
            (placeholders.get(part, part), part in placeholders)
            for part in re.split(pattern, self.name or "")
            if part
        ]
