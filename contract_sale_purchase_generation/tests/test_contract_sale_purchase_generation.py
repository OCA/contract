# Copyright 2026 Kenta Nakayama
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0.html)

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestContractSalePurchaseGeneration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Partner"})
        cls.user_purchase_only = cls.env["res.users"].create(
            {
                "name": "Purchase Only User",
                "login": "test_purchase_only_cspg",
                "email": "purchase_only@example.com",
                "groups_id": [(6, 0, [cls.env.ref("purchase.group_purchase_user").id])],
            }
        )
        cls.user_sale_only = cls.env["res.users"].create(
            {
                "name": "Sale Only User",
                "login": "test_sale_only_cspg",
                "email": "sale_only@example.com",
                "groups_id": [
                    (6, 0, [cls.env.ref("sales_team.group_sale_salesman").id])
                ],
            }
        )

    def test_01_fields_get_selection_filtering(self):
        """Test generation_type selection filtering via context."""
        res_sale = (
            self.env["contract.contract"]
            .with_context(default_contract_type="sale")
            .fields_get(["generation_type"])
        )
        sale_keys = [opt[0] for opt in res_sale["generation_type"]["selection"]]
        self.assertNotIn("purchase", sale_keys)

        res_purchase = (
            self.env["contract.contract"]
            .with_context(default_contract_type="purchase")
            .fields_get(["generation_type"])
        )
        purchase_keys = [opt[0] for opt in res_purchase["generation_type"]["selection"]]
        self.assertNotIn("sale", purchase_keys)

    def test_02_onchange_contract_type_generation_type(self):
        """Test onchange resets incompatible generation_type to invoice."""
        contract = self.env["contract.contract"].new(
            {
                "name": "Test Onchange Purchase",
                "partner_id": self.partner.id,
                "contract_type": "purchase",
                "generation_type": "sale",
            }
        )
        contract._onchange_contract_type_generation_type()
        self.assertEqual(contract.generation_type, "invoice")

        contract.contract_type = "sale"
        contract.generation_type = "purchase"
        contract._onchange_contract_type_generation_type()
        self.assertEqual(contract.generation_type, "invoice")

        contract.contract_type = "purchase"
        contract.generation_type = "purchase"
        contract._onchange_contract_type_generation_type()
        self.assertEqual(contract.generation_type, "purchase")

        contract.contract_type = "sale"
        contract.generation_type = "sale"
        contract._onchange_contract_type_generation_type()
        self.assertEqual(contract.generation_type, "sale")

    def test_03_constraints_contract_type_generation_type(self):
        """Test validation error for incompatible contract_type/generation_type."""
        with self.assertRaises(ValidationError):
            self.env["contract.contract"].create(
                {
                    "name": "Invalid Purchase Contract",
                    "partner_id": self.partner.id,
                    "contract_type": "purchase",
                    "generation_type": "sale",
                }
            )
        with self.assertRaises(ValidationError):
            self.env["contract.contract"].create(
                {
                    "name": "Invalid Sale Contract",
                    "partner_id": self.partner.id,
                    "contract_type": "sale",
                    "generation_type": "purchase",
                }
            )

    def test_04_compute_counts_without_access_rights(self):
        """Test sale_count and purchase_count default to 0 without read access."""
        contract = self.env["contract.contract"].create(
            {
                "name": "Access Check Contract",
                "partner_id": self.partner.id,
                "contract_type": "purchase",
                "generation_type": "purchase",
            }
        )
        self.assertEqual(contract.with_user(self.user_purchase_only).sale_count, 0)
        self.assertEqual(contract.with_user(self.user_sale_only).purchase_count, 0)
