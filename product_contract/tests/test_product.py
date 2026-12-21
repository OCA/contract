# Copyright 2017 LasLabs Inc.
# Copyright 2018 ACSONE SA/NV.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import Command
from odoo.exceptions import ValidationError

from odoo.addons.base.tests.common import BaseCommon


class TestProductTemplate(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.service_product = cls.env["product.product"].create(
            {"name": "Test Service", "type": "service"}
        )
        cls.consu_product = cls.env["product.product"].create(
            {"name": "Test Consumable", "type": "consu"}
        )
        cls.contract = cls.env["contract.template"].create({"name": "Test"})

    def test_change_is_contract(self):
        """It should verify that the property_contract_template_id
        field value is removed for all the companies when
        is_contract is set to False"""
        self.service_product.is_contract = True
        self.service_product.property_contract_template_id = self.contract.id
        self.service_product.is_contract = False
        self.assertEqual(len(self.service_product.property_contract_template_id), 0)

    def test_check_contract_product_type(self):
        """
        It should raise ValidationError on change of is_contract to True
        for consu product
        """
        with self.assertRaises(ValidationError):
            self.consu_product.is_contract = True

    def test_check_recurrence_number_is_strictly_positive(self):
        """
        It should raise ValidationError if recurrence_number is not strictly positive
        for a contract product
        """
        self.service_product.is_contract = True
        self.service_product.property_contract_template_id = self.contract.id
        with self.assertRaises(ValidationError):
            self.service_product.recurrence_number = -1
        with self.assertRaises(ValidationError):
            self.service_product.recurrence_number = 0
        self.service_product.recurrence_number = 1

    def test_check_recurring_interval_is_strictly_positive(self):
        """
        It should raise ValidationError if recurring_interval is not strictly positive
        for a contract product
        """
        self.service_product.is_contract = True
        self.service_product.property_contract_template_id = self.contract.id
        with self.assertRaises(ValidationError):
            self.service_product.recurring_interval = -1
        with self.assertRaises(ValidationError):
            self.service_product.recurring_interval = 0
        self.service_product.recurring_interval = 1

    def test_check_auto_renew_interval_is_strictly_positive(self):
        """
        It should raise ValidationError if auto_renew_interval is not strictly positive
        for a contract product
        """
        self.service_product.is_contract = True
        self.service_product.is_auto_renew = True
        self.service_product.property_contract_template_id = self.contract.id
        with self.assertRaises(ValidationError):
            self.service_product.auto_renew_interval = -1
        with self.assertRaises(ValidationError):
            self.service_product.auto_renew_interval = 0
        self.service_product.auto_renew_interval = 1

    def test_check_termination_notice_interval_is_positive(self):
        """
        It should raise ValidationError if termination_notice_interval is not positive
        for a contract product
        """
        self.service_product.is_contract = True
        self.service_product.is_auto_renew = True
        self.service_product.property_contract_template_id = self.contract.id
        with self.assertRaises(ValidationError):
            self.service_product.termination_notice_interval = -1
        self.service_product.termination_notice_interval = 0

    def test_confirm_multiple_orders(self):
        """Each order should create its own contract when confirmed in batch."""
        self.service_product.write(
            {"property_contract_template_id": False, "is_contract": True}
        )
        partner_2 = self.env["res.partner"].create({"name": "Test Partner 2"})
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner,
                "order_line": [Command.create({"product_id": self.service_product.id})],
            }
        )
        sale_order_2 = sale_order.copy()
        sale_order_2.partner_id = partner_2
        orders = sale_order | sale_order_2
        orders.action_confirm()
        contracts = orders.order_line.mapped("contract_id")
        self.assertEqual(len(contracts), 2)
        for order in orders:
            contract = order.order_line.mapped("contract_id")
            self.assertEqual(len(contract), 1)
            self.assertEqual(
                contract.contract_line_ids.mapped("sale_order_line_id"),
                order.order_line,
            )
