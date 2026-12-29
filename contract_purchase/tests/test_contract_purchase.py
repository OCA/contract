# Copyright 2026 Kenta Nakayama
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestPurchaseContract(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.user_purchase = cls.env["res.users"].create(
            {
                "name": "Purchase User",
                "login": "test_purchase_user",
                "email": "purchase_user@example.com",
                "groups_id": [(6, 0, [cls.env.ref("purchase.group_purchase_user").id])],
            }
        )
        cls.user_purchase_other = cls.env["res.users"].create(
            {
                "name": "Purchase User 2",
                "login": "test_purchase_user_2",
                "email": "purchase_user_2@example.com",
                "groups_id": [(6, 0, [cls.env.ref("purchase.group_purchase_user").id])],
            }
        )
        cls.user_purchase_manager = cls.env["res.users"].create(
            {
                "name": "Purchase Manager",
                "login": "test_purchase_manager",
                "email": "purchase_manager@example.com",
                "groups_id": [
                    (6, 0, [cls.env.ref("purchase.group_purchase_manager").id])
                ],
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test contract supplier",
                "supplier_rank": 1,
            }
        )

    def _create_contract(self, user, name="Test Contract"):
        return (
            self.env["contract.contract"]
            .with_user(user)
            .create(
                {
                    "name": name,
                    "partner_id": self.partner.id,
                    "line_recurrence": False,
                    "contract_type": "purchase",
                    "recurring_interval": 1,
                    "recurring_rule_type": "monthly",
                    "date_start": "2018-02-15",
                    "contract_line_ids": [],
                }
            )
        )

    def test_01_create_contract_with_purchase_perm_not_acc(self):
        self._create_contract(self.user_purchase)
        contracts = (
            self.env["contract.contract"].with_user(self.user_purchase).search([])
        )
        self.assertEqual(len(contracts), 1)

    def test_02_see_all_contracts_with_purchase_user(self):
        self._create_contract(self.user_purchase, "Contract 1")
        self._create_contract(self.user_purchase, "Contract 2")
        self._create_contract(self.user_purchase_other, "Contract 3")
        self._create_contract(self.user_purchase_manager, "Contract 4")

        contracts = (
            self.env["contract.contract"].with_user(self.user_purchase).search([])
        )
        self.assertEqual(len(contracts), 4)

    def test_03_edit_existing_contract(self):
        self._create_contract(self.user_purchase_other)
        contract_modify = (
            self.env["contract.contract"].with_user(self.user_purchase).search([])
        )
        self.assertEqual(len(contract_modify), 1)
        self.assertEqual(contract_modify.name, "Test Contract")

        contract_modify.write({"name": "Test_contract_to_modify"})
        contract_after = (
            self.env["contract.contract"].with_user(self.user_purchase).search([])
        )
        self.assertEqual(contract_after.name, "Test_contract_to_modify")

    def test_04_unlink_permissions(self):
        contract = self._create_contract(self.user_purchase)
        with self.assertRaises(AccessError):
            contract.with_user(self.user_purchase).unlink()
        with self.assertRaises(AccessError):
            contract.with_user(self.user_purchase_manager).unlink()

    def test_05_partner_contract_count_and_menu(self):
        self._create_contract(self.user_purchase)
        partner_as_user = self.partner.with_user(self.user_purchase)
        self.assertEqual(partner_as_user.purchase_contract_count, 1)

        menu = self.env.ref("contract_purchase.menu_contract_purchase")
        self.assertEqual(
            menu.parent_id, self.env.ref("purchase.menu_procurement_management")
        )
        self.assertEqual(menu.action, self.env.ref("contract.action_supplier_contract"))
        self.assertIn(self.env.ref("purchase.group_purchase_user"), menu.groups_id)
