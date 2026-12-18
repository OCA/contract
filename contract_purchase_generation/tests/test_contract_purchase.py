# Copyright 2026 Kenta Nakayama
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


from .common import ContractPurchaseCommon, to_date


class TestContractPurchase(ContractPurchaseCommon):
    def test_contract(self):
        recurring_next_date = to_date("2020-02-15")
        self.assertAlmostEqual(self.contract_line.price_subtotal, 200.0)
        self.contract_line.price_unit = 100.0
        self.contract.partner_id = self.partner.id
        self.contract.recurring_create_purchase()
        self.purchase_monthly = self.contract._get_related_purchases()
        self.assertTrue(self.purchase_monthly)
        self.assertEqual(self.purchase_monthly.state, "draft")
        self.assertEqual(self.contract_line.recurring_next_date, recurring_next_date)
        self.order_line = self.purchase_monthly.order_line[0]
        self.assertTrue(self.order_line.taxes_id)
        self.assertEqual(self.order_line.product_qty, 2.0)
        self.assertAlmostEqual(self.order_line.price_subtotal, 200.0)
        self.assertEqual(self.contract.user_id, self.purchase_monthly.user_id)

    def test_contract_autoconfirm(self):
        recurring_next_date = to_date("2020-02-15")
        self.contract.purchase_autoconfirm = True
        self.assertAlmostEqual(self.contract_line.price_subtotal, 200.0)
        self.contract_line.price_unit = 100.0
        self.contract.partner_id = self.partner.id
        self.contract.recurring_create_purchase()
        self.purchase_monthly = self.contract._get_related_purchases()
        self.assertTrue(self.purchase_monthly)
        self.assertEqual(self.purchase_monthly.state, "purchase")
        self.assertEqual(self.contract_line.recurring_next_date, recurring_next_date)
        self.order_line = self.purchase_monthly.order_line[0]
        self.assertTrue(self.order_line.taxes_id)
        self.assertEqual(self.order_line.product_qty, 2.0)
        self.assertAlmostEqual(self.order_line.price_subtotal, 200.0)
        self.assertEqual(self.contract.user_id, self.purchase_monthly.user_id)

    def test_onchange_contract_template_id(self):
        """It should change the contract values to match the template."""
        self.contract.contract_template_id = False
        self.contract._onchange_contract_template_id()
        self.contract.contract_template_id = self.template
        self.contract._onchange_contract_template_id()
        res = {
            "contract_type": "purchase",
            "contract_line_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": self.product_1.id,
                        "name": "Test Contract Template",
                        "quantity": 2,
                        "uom_id": self.product_1.uom_po_id.id,
                        "price_unit": 100,
                        "recurring_rule_type": "yearly",
                        "recurring_interval": 1,
                        "display_type": False,
                    },
                )
            ],
        }
        del self.template_vals["name"]
        self.assertDictEqual(res, self.template_vals)

    def test_contract_count_purchase(self):
        self.contract.recurring_create_purchase()
        self.contract.recurring_create_purchase()
        self.contract.recurring_create_purchase()
        self.contract._compute_purchase_count()
        self.assertEqual(self.contract.purchase_count, 3)

    def test_contract_count_purchase_2(self):
        orders = self.env["purchase.order"]
        orders |= self.contract.recurring_create_purchase()
        orders |= self.contract.recurring_create_purchase()
        orders |= self.contract.recurring_create_purchase()
        action = self.contract.action_show_purchases()
        self.assertEqual(set(action["domain"][0][2]), set(orders.ids))

    def test_cron_recurring_create_purchase(self):
        self.contract_line.date_start = "2020-01-01"
        self.contract_line.recurring_invoicing_type = "post-paid"
        self.contract_line.date_end = "2020-03-15"
        self.contract_line._onchange_is_auto_renew()
        recurring_next_date = self.contract_line.recurring_next_date
        self.assertGreaterEqual(recurring_next_date, self.contract_line.date_start)
        contracts = self.contract2
        for _i in range(10):
            contracts |= self.contract.copy({"generation_type": "purchase"})
        self.env["contract.contract"].cron_recurring_create_purchase()
        order_lines = self.env["purchase.order.line"].search(
            [("contract_line_id", "in", contracts.mapped("contract_line_ids").ids)]
        )
        self.assertEqual(
            len(contracts.mapped("contract_line_ids")),
            len(order_lines),
        )

    def test_contract_purchase_payment_term_fiscal_position(self):
        self.contract._onchange_partner_id()
        orders = self.env["purchase.order"].browse()
        orders |= self.contract.recurring_create_purchase()
        self.assertEqual(self.payment_term_id, orders.mapped("payment_term_id"))
        self.assertEqual(self.fiscal_position_id, orders.mapped("fiscal_position_id"))

    def test_recurring_method_retrieval(self):
        self.assertNotEqual(
            self.contract._get_recurring_create_func(create_type="purchase"),
            self.contract._get_recurring_create_func(create_type="invoice"),
        )

    def test__prepare_recurring_purchases_values_no_date_ref(self):
        self.contract.recurring_next_date = False
        self.assertEqual(self.contract._prepare_recurring_purchases_values(), [])

    def test__prepare_recurring_purchases_values_no_contract_lines(self):
        a_contract_with_no_lines = self.env["contract.contract"].create(
            {
                "name": "No lines Contract",
                "partner_id": self.partner.id,
                "contract_type": "purchase",
                "generation_type": "purchase",
                "date_start": "2020-01-15",
            }
        )
        self.assertEqual(
            a_contract_with_no_lines._prepare_recurring_purchases_values(
                date_ref=to_date("2020-01-15")
            ),
            [],
        )

    def test__prepare_purchase_line_vals_with_order_id(self):
        order = self.contract.recurring_create_purchase()[0]
        recurring_next_date = self.contract.recurring_next_date
        date_start = self.contract.date_start
        date_end = self.contract.date_end
        dates = [date_start, date_end, recurring_next_date]
        for line in self.contract._get_lines_to_invoice(recurring_next_date):
            line_vals = line._prepare_purchase_line_vals(dates, order)
            self.assertEqual(line_vals["order_id"], order.id)
            purchase_line_vals = line._prepare_purchase_line(
                date_ref=recurring_next_date, order_id=order
            )
            self.assertEqual(purchase_line_vals["order_id"], order.id)
