# Copyright 2017 Carlos Dauden - Tecnativa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.addons.contract.tests.test_contract import TestContractBase


class TestContractMandate(TestContractBase):
    _test_user_groups = (
        "account.group_account_manager",
        "account_payment_order.group_account_payment",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.payment_method = cls.env["account.payment.method"].create(
            {
                "name": "Test SDD",
                "code": "test_code_sdd",
                "payment_type": "inbound",
                "mandate_required": True,
            }
        )
        cls.payment_method_mandate_not_required = cls.env[
            "account.payment.method"
        ].create(
            {
                "name": "Test",
                "code": "test_code",
                "payment_type": "inbound",
                "mandate_required": False,
            }
        )
        cls.payment_mode = cls.env["account.payment.mode"].create(
            {
                "name": "Test payment mode",
                "bank_account_link": "variable",
                "payment_method_id": cls.payment_method.id,
            }
        )
        cls.payment_mode_mandate_not_required = cls.env["account.payment.mode"].create(
            {
                "name": "Test payment mode mandate not required",
                "bank_account_link": "variable",
                "payment_method_id": cls.payment_method_mandate_not_required.id,
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {"name": "Test Customer", "customer_payment_mode_id": cls.payment_mode.id}
        )
        cls.partner_bank = cls.env["res.partner.bank"].create(
            {"account_number": "1234", "partner_id": cls.partner.id}
        )
        cls.mandate = cls.env["account.banking.mandate"].create(
            {
                "partner_id": cls.partner.id,
                "partner_bank_id": cls.partner_bank.id,
                "signature_date": "2017-01-01",
            }
        )
        cls.contract_with_mandate = cls.contract2.copy(
            {
                "partner_id": cls.partner.id,
                "payment_mode_id": cls.payment_mode.id,
                "mandate_id": cls.mandate.id,
            }
        )

    def test_contract_mandate(self):
        new_invoice = self.contract_with_mandate.recurring_create_invoice()
        self.assertEqual(new_invoice.mandate_id, self.mandate)

    def test_contract_not_mandate(self):
        self.contract_with_mandate.mandate_id = False
        self.mandate2 = self.mandate.copy({"unique_mandate_reference": "BM0000XX2"})
        self.mandate2.validate()
        self.mandate.state = "expired"
        new_invoice = self.contract_with_mandate.recurring_create_invoice()
        self.assertEqual(new_invoice.mandate_id, self.mandate2)

    def test_onchange_payment_mode_id(self):
        self.contract_with_mandate.payment_mode_id = (
            self.payment_mode_mandate_not_required
        )
        self.assertFalse(self.contract_with_mandate.mandate_id)
        self.payment_method.mandate_required = False
        self.contract_with_mandate.payment_mode_id = self.payment_mode
        self.assertFalse(self.contract_with_mandate.mandate_id)

    def test_contract_mandate_default(self):
        self.payment_mode.payment_method_id.mandate_required = False
        self.contract_with_mandate.mandate_id = False
        new_invoice = self.contract_with_mandate.recurring_create_invoice()
        self.assertFalse(new_invoice.mandate_id)
