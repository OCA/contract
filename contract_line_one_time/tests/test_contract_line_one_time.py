# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.fields import Date

from odoo.addons.base.tests.common import BaseCommon


class TestContractLineOneTime(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "One-time partner"})
        cls.product_monthly = cls.env["product.product"].create(
            {"name": "Monthly service", "type": "service", "list_price": 50}
        )
        cls.product_setup = cls.env["product.product"].create(
            {"name": "Setup fee", "type": "service", "list_price": 200}
        )

    def _line_vals(self, product, **kw):
        vals = {
            "product_id": product.id,
            "name": product.name,
            "quantity": 1,
            "uom_id": product.uom_id.id,
            "price_unit": product.list_price,
            "recurring_rule_type": "monthly",
            "recurring_interval": 1,
            "date_start": "2026-01-01",
        }
        vals.update(kw)
        return vals

    def _create_contract(self, lines, **kw):
        vals = {
            "name": "One-time contract",
            "partner_id": self.partner.id,
            "line_recurrence": True,
            "contract_line_ids": [Command.create(vals) for vals in lines],
        }
        vals.update(kw)
        return self.env["contract.contract"].create(vals)

    def _invoice(self, contract, date_ref):
        return contract._recurring_create_invoice(Date.to_date(date_ref))

    def test_line_recurrence_pre_paid(self):
        contract = self._create_contract(
            [
                self._line_vals(self.product_monthly),
                self._line_vals(self.product_setup, is_one_time=True),
            ]
        )
        monthly, setup = contract.contract_line_ids
        self.assertEqual(setup.recurring_next_date, Date.to_date("2026-01-01"))
        self.assertEqual(setup.monthly_recurring, 0.0)
        self.assertEqual(monthly.monthly_recurring, 50.0)

        invoice = self._invoice(contract, "2026-01-01")
        self.assertEqual(
            invoice.invoice_line_ids.product_id,
            self.product_monthly | self.product_setup,
        )
        self.assertEqual(setup.last_date_invoiced, Date.to_date("2026-01-01"))
        self.assertEqual(setup.date_end, Date.to_date("2026-01-01"))
        self.assertFalse(setup.recurring_next_date)
        self.assertEqual(contract.recurring_next_date, Date.to_date("2026-02-01"))

        invoice = self._invoice(contract, "2026-02-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)

    def test_line_recurrence_post_paid(self):
        contract = self._create_contract(
            [
                self._line_vals(
                    self.product_monthly, recurring_invoicing_type="post-paid"
                ),
                self._line_vals(
                    self.product_setup,
                    is_one_time=True,
                    recurring_invoicing_type="post-paid",
                ),
            ]
        )
        monthly, setup = contract.contract_line_ids
        # Not delayed to the end of the first period.
        self.assertEqual(setup.recurring_next_date, Date.to_date("2026-01-01"))
        self.assertEqual(monthly.recurring_next_date, Date.to_date("2026-02-01"))

        invoice = self._invoice(contract, "2026-01-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_setup)
        self.assertEqual(setup.last_date_invoiced, Date.to_date("2026-01-01"))
        self.assertEqual(setup.date_end, Date.to_date("2026-01-01"))
        self.assertFalse(setup.recurring_next_date)
        self.assertEqual(contract.recurring_next_date, Date.to_date("2026-02-01"))

        invoice = self._invoice(contract, "2026-02-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)

    def test_contract_recurrence(self):
        contract = self._create_contract(
            [self._line_vals(self.product_monthly)],
            line_recurrence=False,
            recurring_rule_type="monthly",
            recurring_interval=1,
            date_start="2026-01-01",
        )
        self._invoice(contract, "2026-01-01")
        self.assertEqual(contract.recurring_next_date, Date.to_date("2026-02-01"))
        contract.contract_line_ids = [
            Command.create(self._line_vals(self.product_setup, is_one_time=True))
        ]
        setup = contract.contract_line_ids.filtered("is_one_time")

        invoice = self._invoice(contract, "2026-02-01")
        self.assertEqual(
            invoice.invoice_line_ids.product_id,
            self.product_monthly | self.product_setup,
        )
        # Closed on the date it was invoiced with.
        self.assertEqual(setup.last_date_invoiced, Date.to_date("2026-02-01"))
        self.assertEqual(setup.date_end, Date.to_date("2026-02-01"))

        invoice = self._invoice(contract, "2026-03-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)

    def _end_line_vals(self, **kw):
        return self._line_vals(
            self.product_setup,
            name="Pickup fee",
            is_one_time=True,
            one_time_invoice_timing="end",
            **kw,
        )

    def test_end_line_recurrence(self):
        contract = self._create_contract(
            [self._line_vals(self.product_monthly), self._end_line_vals()]
        )
        monthly, pickup = contract.contract_line_ids
        # No end date yet: nothing to invoice.
        self.assertFalse(pickup.recurring_next_date)
        invoice = self._invoice(contract, "2026-01-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)
        self.assertFalse(pickup.last_date_invoiced)

        # Stopping the contract gives the lines their end date.
        (monthly | pickup).write({"date_end": "2026-03-31"})
        self.assertEqual(pickup.recurring_next_date, Date.to_date("2026-03-31"))
        invoice = self._invoice(contract, "2026-02-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)
        invoice = self._invoice(contract, "2026-03-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)
        self.assertEqual(contract.recurring_next_date, Date.to_date("2026-03-31"))

        invoice = self._invoice(contract, "2026-03-31")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_setup)
        self.assertEqual(pickup.last_date_invoiced, Date.to_date("2026-03-31"))
        self.assertFalse(pickup.recurring_next_date)
        self.assertFalse(contract.recurring_next_date)

    def test_end_contract_recurrence_pre_paid(self):
        contract = self._create_contract(
            [self._line_vals(self.product_monthly), self._end_line_vals()],
            line_recurrence=False,
            recurring_rule_type="monthly",
            recurring_interval=1,
            date_start="2026-01-01",
        )
        monthly, pickup = contract.contract_line_ids
        invoice = self._invoice(contract, "2026-01-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)

        (monthly | pickup).write({"date_end": "2026-02-28"})
        self.assertEqual(contract.recurring_next_date, Date.to_date("2026-02-01"))
        invoice = self._invoice(contract, "2026-02-01")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_monthly)
        # The monthly line is done, the contract stays due for the pickup.
        self.assertEqual(contract.recurring_next_date, Date.to_date("2026-02-28"))

        invoice = self._invoice(contract, "2026-02-28")
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product_setup)
        self.assertEqual(pickup.last_date_invoiced, Date.to_date("2026-02-28"))
        # Nothing left to invoice.
        self.assertFalse(self._invoice(contract, "2026-03-31"))

    def test_invoice_line_period(self):
        contract = self._create_contract(
            [
                self._line_vals(
                    self.product_setup,
                    is_one_time=True,
                    name="Setup on #START# - #END#",
                    date_start="2026-01-15",
                )
            ]
        )
        invoice = self._invoice(contract, "2026-01-15")
        date = Date.to_date("2026-01-15").strftime("%m/%d/%Y")
        self.assertEqual(invoice.invoice_line_ids.name, f"Setup on {date} - {date}")

    def test_section_shown_once(self):
        contract = self._create_contract(
            [
                {"display_type": "line_section", "name": "Setup", "is_one_time": True},
                self._line_vals(self.product_setup),
                {"display_type": "line_note", "name": "Paid once"},
                {"display_type": "line_section", "name": "Monthly"},
                self._line_vals(self.product_monthly),
            ]
        )
        invoice = self._invoice(contract, "2026-01-01")
        self.assertEqual(
            invoice.invoice_line_ids.mapped("name"),
            ["Setup", "Setup fee", "Paid once", "Monthly", "Monthly service"],
        )
        invoice = self._invoice(contract, "2026-02-01")
        self.assertEqual(
            invoice.invoice_line_ids.mapped("name"), ["Monthly", "Monthly service"]
        )

    def test_section_sync(self):
        lines = [
            {"display_type": "line_section", "name": "Setup", "is_one_time": True},
            self._line_vals(self.product_setup),
            self._line_vals(self.product_setup, is_one_time=False),
            {"display_type": "line_note", "name": "A note"},
            {"display_type": "line_section", "name": "Monthly"},
            self._line_vals(self.product_monthly),
        ]
        for sequence, vals in enumerate(lines):
            vals["sequence"] = sequence * 10
        contract = self._create_contract(lines)
        section, setup, setup_explicit, note, _section2, monthly = (
            contract.contract_line_ids
        )
        self.assertTrue(setup.is_one_time)
        # A value given on creation wins over the section.
        self.assertFalse(setup_explicit.is_one_time)
        self.assertFalse(note.is_one_time)
        self.assertFalse(monthly.is_one_time)

        # A line added under a one-time section follows it.
        contract.contract_line_ids = [
            Command.create(
                self._line_vals(self.product_setup, sequence=setup.sequence + 1)
            )
        ]
        added = contract.contract_line_ids - (
            section | setup | setup_explicit | note | _section2 | monthly
        )
        self.assertTrue(added.is_one_time)

        # Changing the section changes every line below it.
        section.is_one_time = False
        self.assertFalse(any((setup | setup_explicit | added).mapped("is_one_time")))
        section.is_one_time = True
        self.assertTrue(all((setup | setup_explicit | added).mapped("is_one_time")))
        self.assertFalse(monthly.is_one_time)

        # Moving a line out of the section keeps its own flag.
        setup.sequence = monthly.sequence + 1
        self.assertTrue(setup.is_one_time)

    def test_section_sync_skips_invoiced_lines(self):
        contract = self._create_contract(
            [
                {"display_type": "line_section", "name": "Setup"},
                self._line_vals(self.product_setup),
            ]
        )
        section, setup = contract.contract_line_ids
        self._invoice(contract, "2026-01-01")
        self.assertTrue(setup.last_date_invoiced)
        section.is_one_time = True
        self.assertFalse(setup.is_one_time)

    def test_template(self):
        template = self.env["contract.template"].create(
            {
                "name": "One-time template",
                "contract_line_ids": [
                    Command.create({"display_type": "line_section", "name": "Setup"}),
                    Command.create(self._line_vals(self.product_setup)),
                    Command.create(self._line_vals(self.product_monthly)),
                ],
            }
        )
        section, setup, monthly = template.contract_line_ids
        section.is_one_time = True
        self.assertTrue(setup.is_one_time)
        self.assertTrue(monthly.is_one_time)
        monthly.is_one_time = False
        setup.one_time_invoice_timing = "end"

        contract = self.env["contract.contract"].create(
            {"name": "From template", "partner_id": self.partner.id}
        )
        contract.contract_template_id = template
        contract._onchange_contract_template_id()
        lines = contract.contract_line_ids
        self.assertEqual(lines.mapped("is_one_time"), [True, True, False])
        self.assertEqual(lines[1].one_time_invoice_timing, "end")
