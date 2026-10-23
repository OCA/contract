# Copyright 2022 ForgeFlow - Joan Mateu
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import SUPERUSER_ID, Command

from odoo.addons.base.tests.common import BaseCommon


class TestSaleContract(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.user_sales_all_documents = cls.env["res.users"].create(
            {
                "name": "user rights all documents ",
                "login": "test1",
                "group_ids": [
                    Command.set(
                        cls.env.ref("sales_team.group_sale_salesman_all_leads").ids
                    )
                ],
            }
        )
        cls.user_sales_own_documents = cls.env["res.users"].create(
            {
                "name": "user rights own documents ",
                "login": "test2",
                "group_ids": [
                    Command.set(cls.env.ref("sales_team.group_sale_salesman").ids)
                ],
            }
        )

        cls.pricelist = cls.env["product.pricelist"].create(
            {"name": "pricelist for contract test"}
        )

        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test contract partner",
                "property_product_pricelist": cls.pricelist.id,
            }
        )

    def _create_contract(self, user):
        self.contract = (
            self.env["contract.contract"]
            .with_user(user)
            .create(
                {
                    "name": "Test Contract",
                    "partner_id": self.partner.id,
                    "pricelist_id": self.partner.property_product_pricelist.id,
                    "line_recurrence": False,
                    "contract_type": "sale",
                    "recurring_interval": 1,
                    "recurring_rule_type": "monthly",
                    "date_start": "2018-02-15",
                    "contract_line_ids": [],
                }
            )
        )

    def test_01_create_contract_with_sale_perm_not_acc(self):
        self._create_contract(self.user_sales_all_documents)

        contracts = (
            self.env["contract.contract"]
            .with_user(self.user_sales_all_documents)
            .search([])
        )
        self.assertEqual(len(contracts), 1)

    def test_02_see_just_own_contracts(self):
        self._create_contract(self.user_sales_all_documents)
        self._create_contract(self.user_sales_all_documents)
        self._create_contract(self.user_sales_own_documents)
        self._create_contract(self.user_sales_own_documents)

        contracts = (
            self.env["contract.contract"]
            .with_user(self.user_sales_own_documents)
            .search([])
        )
        self.assertEqual(len(contracts), 2)

    def test_03_see_all_contracts(self):
        self._create_contract(self.user_sales_all_documents)
        self._create_contract(self.user_sales_all_documents)
        self._create_contract(self.user_sales_own_documents)
        self._create_contract(self.user_sales_own_documents)
        contracts = (
            self.env["contract.contract"]
            .with_user(self.user_sales_all_documents)
            .search([])
        )
        self.assertEqual(len(contracts), 4)

    def test_04_edit_existing_contract(self):
        self._create_contract(self.user_sales_own_documents)
        contract_modify = (
            self.env["contract.contract"]
            .with_user(self.user_sales_own_documents)
            .search([])
        )
        self.assertEqual(len(contract_modify), 1)
        self.assertEqual(contract_modify.name, "Test Contract")

        self.env["contract.contract"].with_user(self.user_sales_own_documents).search(
            []
        ).write(
            {
                "name": "Test_contract_to_modify",
            }
        )
        contract_modify = (
            self.env["contract.contract"]
            .with_user(self.user_sales_own_documents)
            .search([])
        )
        self.assertEqual(contract_modify.name, "Test_contract_to_modify")

    def test_05_contract_access_rights_are_loaded_from_csv(self):
        """Sales users get the expected contract access rights."""
        own_access = self.env.ref(
            "contract_sale.contract_contract_own_salesman"
        ).with_user(SUPERUSER_ID)
        all_access = self.env.ref("contract_sale.contract_contract_see_all").with_user(
            SUPERUSER_ID
        )
        contract_model = self.env.ref("contract.model_contract_contract")

        self.assertEqual(own_access.model_id, contract_model)
        self.assertEqual(
            own_access.group_id, self.env.ref("sales_team.group_sale_salesman")
        )
        self.assertEqual(own_access.operation, "cru")
        self.assertTrue(own_access.domain)
        self.assertEqual(all_access.model_id, contract_model)
        self.assertEqual(
            all_access.group_id,
            self.env.ref("sales_team.group_sale_salesman_all_leads"),
        )
        self.assertEqual(all_access.operation, "cru")
        self.assertFalse(all_access.domain)
