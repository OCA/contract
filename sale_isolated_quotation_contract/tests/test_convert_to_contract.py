# Copyright 2026 KMEE
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import ast

from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase, tagged


class ConvertToContractCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(
            context=dict(
                cls.env.context, tracking_disable=True, test_queue_job_no_delay=True
            )
        )
        chart_template = cls.env["account.chart.template"]._guess_chart_template(
            cls.env.company.country_id
        )
        cls.env["account.chart.template"].try_loading(
            chart_template, company=cls.env.company, install_demo=False
        )
        cls.payment_term = cls.env.ref("account.account_payment_term_30days")
        cls.partner = cls.env["res.partner"].create({"name": "Contract Customer"})
        cls.product_1 = cls.env["product.product"].create(
            {"name": "Monthly service", "type": "service", "list_price": 100.0}
        )
        cls.product_2 = cls.env["product.product"].create(
            {"name": "Support hours", "type": "service", "list_price": 50.0}
        )
        cls.quotation = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_sequence": False,
                "payment_term_id": cls.payment_term.id,
                "note": "<p>Terms of the proposal</p>",
                "order_line": [
                    Command.create({"display_type": "line_section", "name": "Plan"}),
                    Command.create(
                        {
                            "product_id": cls.product_1.id,
                            "product_uom_qty": 2.0,
                            "price_unit": 120.0,
                            "discount": 10.0,
                        }
                    ),
                    Command.create(
                        {
                            "product_id": cls.product_2.id,
                            "product_uom_qty": 5.0,
                            "price_unit": 40.0,
                        }
                    ),
                    Command.create({"display_type": "line_note", "name": "A note"}),
                ],
            }
        )

    def _wizard(self, quotation=None, **values):
        quotation = quotation or self.quotation
        return self.env["sale.quotation.convert.contract"].create(
            dict(sale_id=quotation.id, **values)
        )

    def _has_sale_generation(self):
        return "sale" in dict(
            self.env["contract.template"]._fields["generation_type"].selection
        )


@tagged("post_install", "-at_install")
class TestConvertToContract(ConvertToContractCommon):
    def test_convert_basic(self):
        wizard = self._wizard()
        action = wizard.action_convert_to_contract()
        contract = self.quotation.contract_id
        self.assertEqual(action["res_model"], "contract.contract")
        self.assertEqual(action["res_id"], contract.id)
        self.assertEqual(contract.partner_id, self.partner)
        self.assertEqual(contract.company_id, self.quotation.company_id)
        self.assertEqual(contract.pricelist_id, self.quotation.pricelist_id)
        self.assertEqual(contract.currency_id, self.quotation.currency_id)
        self.assertEqual(contract.payment_term_id, self.payment_term)
        self.assertEqual(contract.user_id, self.quotation.user_id)
        self.assertEqual(contract.note, "Terms of the proposal")
        self.assertEqual(contract.code, self.quotation.name)
        self.assertIn(self.quotation.name, contract.name)
        self.assertEqual(contract.date_start, fields.Date.context_today(contract))
        self.assertEqual(contract.recurring_rule_type, "monthly")
        self.assertEqual(contract.recurring_interval, 1)
        self.assertEqual(contract.recurring_invoicing_type, "pre-paid")
        lines = contract.contract_line_ids.sorted("sequence")
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[0].display_type, "line_section")
        self.assertEqual(lines[0].name, "Plan")
        self.assertEqual(lines[3].display_type, "line_note")
        line_1, line_2 = lines[1], lines[2]
        self.assertEqual(line_1.product_id, self.product_1)
        self.assertEqual(line_1.quantity, 2.0)
        self.assertEqual(line_1.uom_id, self.product_1.uom_id)
        self.assertEqual(line_1.price_unit, 120.0)
        self.assertFalse(line_1.automatic_price)
        self.assertEqual(line_1.discount, 10.0)
        self.assertEqual(line_2.product_id, self.product_2)
        self.assertEqual(line_2.quantity, 5.0)
        self.assertEqual(line_2.price_unit, 40.0)

    def test_generation_type_default(self):
        wizard = self._wizard()
        expected = "sale" if self._has_sale_generation() else "invoice"
        self.assertEqual(wizard.generation_type, expected)
        self.assertFalse(wizard.sale_autoconfirm)
        wizard.action_convert_to_contract()
        contract = self.quotation.contract_id
        self.assertEqual(contract.generation_type, expected)
        if "sale_autoconfirm" in contract._fields:
            self.assertFalse(contract.sale_autoconfirm)

    def test_generation_type_invoice(self):
        self._wizard(generation_type="invoice").action_convert_to_contract()
        self.assertEqual(self.quotation.contract_id.generation_type, "invoice")

    def test_template_defaults_and_overrides(self):
        template = self.env["contract.template"].create(
            {
                "name": "Yearly template",
                "recurring_rule_type": "yearly",
                "recurring_interval": 2,
                "recurring_invoicing_type": "post-paid",
                "generation_type": "invoice",
            }
        )
        wizard = self._wizard(contract_template_id=template.id)
        self.assertEqual(wizard.recurring_rule_type, "yearly")
        self.assertEqual(wizard.recurring_interval, 2)
        self.assertEqual(wizard.recurring_invoicing_type, "post-paid")
        wizard.action_convert_to_contract()
        contract = self.quotation.contract_id
        self.assertEqual(contract.contract_template_id, template)
        self.assertEqual(contract.recurring_rule_type, "yearly")
        self.assertEqual(contract.recurring_interval, 2)
        self.assertEqual(contract.recurring_invoicing_type, "post-paid")

    def test_wizard_form_onchange_template(self):
        template = self.env["contract.template"].create(
            {
                "name": "Quarterly template",
                "recurring_rule_type": "quarterly",
                "recurring_interval": 1,
            }
        )
        form = Form(
            self.env["sale.quotation.convert.contract"].with_context(
                default_sale_id=self.quotation.id
            )
        )
        form.contract_template_id = template
        self.assertEqual(form.recurring_rule_type, "quarterly")
        form.recurring_interval = 3
        form.recurring_invoicing_type = "post-paid"
        form.save().action_convert_to_contract()
        contract = self.quotation.contract_id
        self.assertEqual(contract.recurring_rule_type, "quarterly")
        self.assertEqual(contract.recurring_interval, 3)
        self.assertEqual(contract.recurring_invoicing_type, "post-paid")

    def test_custom_start_date(self):
        self._wizard(date_start="2027-02-01").action_convert_to_contract()
        self.assertEqual(
            self.quotation.contract_id.date_start, fields.Date.to_date("2027-02-01")
        )

    # Lock and links

    def test_quotation_locked_and_linked(self):
        self.quotation.action_convert_to_contract()
        self._wizard().action_convert_to_contract()
        contract = self.quotation.contract_id
        self.assertTrue(self.quotation.locked)
        self.assertEqual(self.quotation.quotation_state, "done")
        self.assertFalse(self.quotation.order_id)
        self.assertEqual(contract.sale_quotation_id, self.quotation)
        action = self.quotation.action_view_contract()
        self.assertEqual(action["res_id"], contract.id)
        action = contract.action_show_sale_quotation()
        self.assertEqual(action["res_id"], self.quotation.id)
        self.assertFalse(action["context"]["order_sequence"])

    def test_sent_quotation_is_converted(self):
        self.quotation.state = "sent"
        self._wizard().action_convert_to_contract()
        self.assertEqual(self.quotation.quotation_state, "done")

    def test_copy_does_not_copy_contract(self):
        self._wizard().action_convert_to_contract()
        self.assertFalse(self.quotation.copy().contract_id)

    # No double conversion

    def test_not_converted_twice(self):
        self._wizard().action_convert_to_contract()
        with self.assertRaises(UserError):
            self.quotation.action_convert_to_contract()
        with self.assertRaises(UserError):
            self._wizard().action_convert_to_contract()
        with self.assertRaises(UserError):
            self.quotation.action_convert_to_order()
        self.assertEqual(
            self.env["contract.contract"].search_count(
                [("sale_quotation_id", "=", self.quotation.id)]
            ),
            1,
        )

    def test_converted_to_order_not_converted_to_contract(self):
        self.quotation.action_convert_to_order()
        with self.assertRaises(UserError):
            self.quotation.action_convert_to_contract()
        with self.assertRaises(UserError):
            self._wizard().action_convert_to_contract()
        self.assertFalse(self.quotation.contract_id)

    def test_order_cannot_be_converted_to_contract(self):
        self.quotation.action_convert_to_order()
        with self.assertRaises(UserError):
            self.quotation.order_id.action_convert_to_contract()

    def test_cancelled_quotation_not_converted(self):
        self.quotation._action_cancel()
        with self.assertRaises(UserError):
            self.quotation.action_convert_to_contract()

    # Hooks

    def test_hooks_are_extensible(self):
        wizard = self._wizard()
        values = wizard._prepare_contract_values()
        self.assertEqual(values["sale_quotation_id"], self.quotation.id)
        self.assertEqual(len(values["contract_line_ids"]), 4)
        line = self.quotation.order_line.filtered("product_id")[:1]
        line_values = wizard._prepare_contract_line_values(line)
        self.assertEqual(line_values["product_id"], line.product_id.id)

    # The contract generates the sale order (contract_sale_generation)

    def test_contract_generates_sale_order(self):
        if not self._has_sale_generation():
            self.skipTest("contract_sale_generation is not installed")
        self._wizard().action_convert_to_contract()
        contract = self.quotation.contract_id
        self.assertEqual(contract.generation_type, "sale")
        orders = contract._recurring_create_sale()
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders.partner_id, self.partner)
        self.assertEqual(orders.state, "draft")
        order_lines = orders.order_line.filtered("product_id")
        self.assertEqual(
            sorted(order_lines.product_id.ids),
            sorted([self.product_1.id, self.product_2.id]),
        )
        line_1 = order_lines.filtered(lambda line: line.product_id == self.product_1)
        self.assertEqual(line_1.price_unit, 120.0)
        self.assertEqual(line_1.discount, 10.0)
        for product in (self.product_1, self.product_2):
            # no product is marked as "contract": the same products are
            # sold as a plain order or through the contract
            if "is_contract" in product._fields:
                self.assertFalse(product.is_contract)
        # the order generated by the contract is not a quotation of a contract
        self.assertFalse(orders.contract_id)

    def test_generated_order_is_an_order_not_a_quotation(self):
        if not self._has_sale_generation():
            self.skipTest("contract_sale_generation is not installed")
        self._wizard().action_convert_to_contract()
        orders = self.quotation.contract_id._recurring_create_sale()
        self.assertTrue(orders.order_sequence)
        self.assertEqual(orders.quotation_state, "draft")
        order_prefix = self.env["ir.sequence"].search(
            [("code", "=", "sale.order")], limit=1
        ).prefix
        self.assertTrue(orders.name.startswith(order_prefix))
        quotation_prefix = self.env["ir.sequence"].search(
            [("code", "=", "sale.quotation")], limit=1
        ).prefix
        self.assertFalse(orders.name.startswith(quotation_prefix))
        orders_action = self.env.ref("sale.action_orders")
        quotations_action = self.env.ref("sale.action_quotations_with_onboarding")
        self.assertIn(
            orders,
            self.env["sale.order"].search(ast.literal_eval(orders_action.domain)),
        )
        self.assertNotIn(
            orders,
            self.env["sale.order"].search(ast.literal_eval(quotations_action.domain)),
        )

    def test_sale_order_with_contract_line_is_an_order(self):
        """Orders with lines created by a contract are real orders."""
        vals = {
            "partner_id": self.partner.id,
            "order_line": [Command.create({"product_id": self.product_1.id})],
        }
        self.assertFalse(self.env["sale.order"]._is_generated_by_contract(vals))
        vals["order_line"][0][2]["contract_line_id"] = 1
        self.assertTrue(self.env["sale.order"]._is_generated_by_contract(vals))

    # Sales user (not superuser)

    def test_salesman_converts_end_to_end(self):
        user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Salesman",
                    "login": "salesman_convert_contract",
                    "email": "salesman@example.com",
                    "groups_id": [
                        Command.set([self.env.ref("sales_team.group_sale_salesman").id])
                    ],
                }
            )
        )
        quotation = (
            self.env["sale.order"]
            .with_user(user)
            .create(
                {
                    "partner_id": self.partner.id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": self.product_1.id,
                                "product_uom_qty": 3.0,
                                "price_unit": 80.0,
                            }
                        )
                    ],
                }
            )
        )
        action = quotation.action_convert_to_contract()
        wizard_form = Form(
            self.env[action["res_model"]]
            .with_user(user)
            .with_context(**action["context"])
        )
        wizard_form.recurring_interval = 2
        wizard = wizard_form.save()
        wizard.action_convert_to_contract()
        contract = quotation.contract_id
        self.assertTrue(contract)
        self.assertEqual(contract.recurring_interval, 2)
        self.assertEqual(contract.contract_line_ids.price_unit, 80.0)
        self.assertEqual(quotation.quotation_state, "done")
        self.assertTrue(quotation.locked)


@tagged("post_install", "-at_install")
class TestConvertToContractPack(ConvertToContractCommon):
    """Components of a product pack are not copied to the contract."""

    def _add_component_line(self, **extra):
        pack_line = self.quotation.order_line.filtered(
            lambda line: line.product_id == self.product_1
        )
        return self.env["sale.order.line"].create(
            {
                "order_id": self.quotation.id,
                "product_id": self.product_2.id,
                "product_uom_qty": 1.0,
                "price_unit": 0.0,
                "name": "Component",
                **extra,
                **(
                    {"pack_parent_line_id": pack_line.id}
                    if "pack_parent_line_id" in self.env["sale.order.line"]._fields
                    else {}
                ),
            }
        )

    def _assert_component_not_copied(self, component):
        self.assertIn(component, self.quotation.order_line)
        self._wizard().action_convert_to_contract()
        lines = self.quotation.contract_id.contract_line_ids
        # sections and note + the two products: the component is not duplicated
        self.assertEqual(len(lines), 4)
        self.assertEqual(
            sorted(lines.mapped("product_id").ids),
            sorted([self.product_1.id, self.product_2.id]),
        )
        self.assertEqual(
            len(lines.filtered(lambda line: line.product_id == self.product_2)), 1
        )

    def test_pack_components_are_not_copied_simulated(self):
        """The field of sale_product_pack is simulated by patching the check."""
        component = self._add_component_line()
        line_model = type(self.env["sale.order.line"])
        with patch.object(
            line_model,
            "_is_pack_component",
            lambda line: line.name == "Component",
        ):
            self._assert_component_not_copied(component)

    def test_pack_components_are_not_copied(self):
        if "pack_parent_line_id" not in self.env["sale.order.line"]._fields:
            self.skipTest("sale_product_pack is not installed")
        self._assert_component_not_copied(self._add_component_line())
