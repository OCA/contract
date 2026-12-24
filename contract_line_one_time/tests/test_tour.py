# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestContractLineOneTimeTour(HttpCase):
    def test_section_menu(self):
        partner = self.env["res.partner"].create({"name": "Tour partner"})
        product = self.env["product.product"].create(
            {"name": "Tour setup fee", "type": "service", "list_price": 10}
        )
        contract = self.env["contract.contract"].create(
            {
                "name": "Tour contract",
                "partner_id": partner.id,
                # contract_update_last_date_invoiced makes the list of the
                # contract recurrence read-only, which opens lines in a dialog
                "line_recurrence": True,
                "contract_line_ids": [
                    Command.create(
                        {
                            "display_type": "line_section",
                            "name": "Setup",
                            "sequence": 10,
                        }
                    ),
                    Command.create(
                        {
                            "product_id": product.id,
                            "name": "Existing line",
                            "price_unit": 10,
                            "sequence": 20,
                        }
                    ),
                ],
            }
        )
        section, existing = contract.contract_line_ids
        self.start_tour(
            f"/odoo/action-contract.action_customer_contract/{contract.id}",
            "contract_line_one_time_section",
            login="admin",
        )
        self.assertTrue(section.is_one_time)
        self.assertTrue(existing.is_one_time)
