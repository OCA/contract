# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ContractTemplateLine(models.Model):
    _inherit = "contract.template.line"

    is_one_time = fields.Boolean(
        string="Invoice Once",
        help="On a line: the line is invoiced once, as set by its invoice "
        "timing, and then closed.\n"
        "On a section: every line below it, down to the next section, is "
        "invoiced once.",
    )
    one_time_invoice_timing = fields.Selection(
        selection=[
            ("start", "With the next invoice"),
            ("end", "At the end"),
        ],
        string="Invoice Timing",
        default="start",
        required=True,
        help="With the next invoice: the line goes on the next invoice of the "
        "contract.\n"
        "At the end: the line is invoiced on its end date, e.g. a pickup fee. "
        "It waits until an end date is set, by hand or by stopping the "
        "contract.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.context.get("one_time_no_sync"):
            # Only lines created without a value follow their section: a copy
            # or a line from a template keeps the value it comes with. In the
            # web client, the section menu sets the value (see the JS patch).
            records._sync_one_time_sections(
                new_lines=self.browse(
                    rec.id
                    for rec, vals in zip(records, vals_list, strict=True)
                    if not rec.display_type and "is_one_time" not in vals
                )
            )
        return records

    def write(self, vals):
        res = super().write(vals)
        if "is_one_time" in vals and not self.env.context.get("one_time_no_sync"):
            self._sync_one_time_sections(
                sections=self.filtered(lambda line: line.display_type == "line_section")
            )
        return res

    def _is_one_time_locked(self):
        """Whether the flag of this line must no longer follow its section."""
        self.ensure_one()
        return False

    def _sync_one_time_sections(self, sections=None, new_lines=None):
        """Apply the flag of a section to the lines below it.

        The flag of each line is what counts for invoicing: a section only
        sets it, when the section flag changes (``sections``) or when a line
        is added under a one-time section (``new_lines``). Moving a line
        afterwards keeps its own flag.
        """
        sections = sections or self.browse()
        new_lines = new_lines or self.browse()
        to_set = {True: self.browse(), False: self.browse()}
        for parent in (sections | new_lines).contract_id:
            current_section = self.browse()
            for line in parent.contract_line_ids.sorted():
                if line.display_type == "line_section":
                    current_section = line
                    continue
                if line.display_type or not current_section:
                    continue
                if line._is_one_time_locked():
                    continue
                if current_section in sections or (
                    line in new_lines and current_section.is_one_time
                ):
                    flag = current_section.is_one_time
                    if line.is_one_time != flag:
                        to_set[flag] |= line
        for flag, lines in to_set.items():
            if lines:
                lines.with_context(one_time_no_sync=True).is_one_time = flag
