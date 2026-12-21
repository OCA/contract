# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command, fields
from odoo.tests import common


class TestContractLinesToInvoice(common.TransactionCase):
    """Tests for which sections and notes are carried over to the invoices."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.date_ref = fields.Date.to_date("2024-03-01")
        cls.partner = cls.env["res.partner"].create({"name": "Test partner"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test product", "type": "service"}
        )

    def _create_contract(self, lines_vals):
        return self.env["contract.contract"].create(
            {
                "name": "Test contract",
                "partner_id": self.partner.id,
                "line_recurrence": True,
                "contract_line_ids": [
                    Command.create(vals) for vals in self._with_sequences(lines_vals)
                ],
            }
        )

    def _with_sequences(self, lines_vals):
        for sequence, vals in enumerate(lines_vals, start=1):
            yield dict(vals, sequence=sequence * 10)

    def _product_line_vals(
        self, date_start="2024-01-01", recurring_rule_type="monthly"
    ):
        return {
            "product_id": self.product.id,
            "name": "Test product line",
            "quantity": 1,
            "uom_id": self.product.uom_id.id,
            "price_unit": 100,
            "date_start": date_start,
            "recurring_rule_type": recurring_rule_type,
            "recurring_interval": 1,
            "recurring_invoicing_type": "pre-paid",
        }

    def _section_vals(self, name):
        return {"display_type": "line_section", "name": name}

    def _note_vals(self, name, note_invoicing_mode="with_previous_line"):
        return {
            "display_type": "line_note",
            "name": name,
            "note_invoicing_mode": note_invoicing_mode,
        }

    def _lines_to_invoice(self, contract):
        return contract._get_lines_to_invoice(self.date_ref).mapped("name")

    def test_note_under_section_header_invoiced_with_next_line(self):
        # The note has no line above it to be invoiced with, so it goes along
        # with the first invoiceable line of its section.
        contract = self._create_contract(
            [
                self._section_vals("S"),
                self._note_vals("N"),
                self._product_line_vals(),
            ]
        )
        self.assertEqual(
            self._lines_to_invoice(contract), ["S", "N", "Test product line"]
        )

    def test_note_as_first_line_invoiced_with_next_line(self):
        contract = self._create_contract(
            [
                self._note_vals("N"),
                self._product_line_vals(),
            ]
        )
        self.assertEqual(self._lines_to_invoice(contract), ["N", "Test product line"])

    def test_consecutive_notes_under_section_header_all_invoiced(self):
        contract = self._create_contract(
            [
                self._section_vals("S"),
                self._note_vals("N1"),
                self._note_vals("N2"),
                self._product_line_vals(),
            ]
        )
        self.assertEqual(
            self._lines_to_invoice(contract),
            ["S", "N1", "N2", "Test product line"],
        )

    def test_note_with_previous_line_follows_an_invoiced_line(self):
        contract = self._create_contract(
            [
                self._product_line_vals(),
                self._note_vals("N"),
            ]
        )
        self.assertEqual(self._lines_to_invoice(contract), ["Test product line", "N"])

    def test_note_with_previous_line_not_moved_to_another_line(self):
        # The yearly line the note documents is not due yet, so the note is not
        # invoiced either, even though the line below it is due.
        contract = self._create_contract(
            [
                self._product_line_vals(
                    date_start="2024-06-01", recurring_rule_type="yearly"
                ),
                self._note_vals("N"),
                self._product_line_vals(),
            ]
        )
        self.assertEqual(self._lines_to_invoice(contract), ["Test product line"])

    def test_pending_note_dropped_at_section_boundary(self):
        # The note waits for a line of its own section, which has none due, so
        # it must not leak into the next section.
        contract = self._create_contract(
            [
                self._section_vals("S1"),
                self._note_vals("N", note_invoicing_mode="with_next_line"),
                self._product_line_vals(
                    date_start="2024-06-01", recurring_rule_type="yearly"
                ),
                self._section_vals("S2"),
                self._product_line_vals(),
            ]
        )
        self.assertEqual(self._lines_to_invoice(contract), ["S2", "Test product line"])

    def test_trailing_note_without_invoiceable_line_not_invoiced(self):
        contract = self._create_contract(
            [
                self._product_line_vals(
                    date_start="2024-06-01", recurring_rule_type="yearly"
                ),
                self._note_vals("N", note_invoicing_mode="with_next_line"),
            ]
        )
        self.assertFalse(self._lines_to_invoice(contract))
