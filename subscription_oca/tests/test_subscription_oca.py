# Copyright 2023 ooops404
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import uuid
from unittest.mock import patch

from dateutil.relativedelta import relativedelta

from odoo import Command, exceptions, fields
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon
from odoo.addons.product.tests.common import ProductCommon


class TestSubscriptionOCA(ProductCommon, BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.portal_user = cls._create_new_portal_user()
        cls.internal_user = cls._create_new_internal_user(
            login="subscription_oca_internal_user"
        )
        cls.cash_journal = cls.env["account.journal"].search(
            [
                ("type", "=", "cash"),
                ("company_id", "=", cls.env.ref("base.main_company").id),
            ],
            limit=1,
        )
        cls.sale_journal = cls.env["account.journal"].search(
            [
                ("type", "=", "sale"),
                ("company_id", "=", cls.env.ref("base.main_company").id),
            ],
            limit=1,
        )
        cls.pricelist1 = cls.env["product.pricelist"].create(
            {
                "name": "pricelist for contract test",
            }
        )
        cls.pricelist2 = cls.env["product.pricelist"].create(
            {
                "name": "pricelist for contract test 2",
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "partner test subscription_oca",
                "property_product_pricelist": cls.pricelist1.id,
                "email": "demo1@demo.com",
            }
        )
        cls.partner_2 = cls.env["res.partner"].create(
            {
                "name": "partner test subscription_oca 2",
                "property_product_pricelist": cls.pricelist1.id,
                "email": "demo2@demo.com",
            }
        )
        cls.tax_10pc_incl = cls.env["account.tax"].create(
            {
                "name": "10% Tax incl",
                "amount_type": "percent",
                "amount": 10,
                "price_include_override": "tax_included",
            }
        )
        cls.tax_0pc = cls.env["account.tax"].create(
            {
                "name": "0% Tax",
                "amount_type": "percent",
                "amount": 0,
            }
        )
        cls.product_1 = cls._create_product(
            name="product_1",
            lst_price=30.75,
            subscribable=True,
            uom_id=cls.uom_unit.id,
            taxes_id=[Command.set(cls.tax_10pc_incl.ids)],
        )
        cls.product_2 = cls._create_product(
            name="product_2",
            lst_price=38.25,
            subscribable=True,
            uom_id=cls.uom_unit.id,
            taxes_id=[Command.set(cls.tax_0pc.ids)],
        )

        cls.country = cls.env["res.country"].search([], limit=1)
        cls.fiscal = cls.env["account.fiscal.position"].create(
            {
                "name": "Regime National",
                "auto_apply": True,
                "country_id": cls.country.id,
                "vat_required": True,
                "sequence": 10,
            }
        )

        cls.tmpl1 = cls.create_sub_template({})
        cls.tmpl2 = cls.create_sub_template(
            {
                "recurring_rule_boundary": "limited",
                "recurring_rule_type": "days",
            }
        )
        cls.tmpl3 = cls.create_sub_template(
            {
                "recurring_rule_boundary": "unlimited",
                "recurring_rule_type": "weeks",
            }
        )
        cls.tmpl4 = cls.create_sub_template(
            {
                "recurring_rule_boundary": "limited",
                "invoicing_mode": "invoice",
                "recurring_rule_type": "years",
            }
        )
        cls.tmpl5 = cls.create_sub_template(
            {
                "recurring_rule_boundary": "unlimited",
                "invoicing_mode": "invoice",
                "recurring_rule_type": "days",
            }
        )
        # Product with subscription
        cls.product_3 = cls._create_product(
            name="product_3",
            list_price=100.0,
            subscribable=True,
            subscription_template_id=cls.tmpl5.id,
        )

        cls.stage = cls.env["sale.subscription.stage"].create(
            {
                "name": "Test Sub Stage",
            }
        )
        cls.stage_2 = cls.env["sale.subscription.stage"].create(
            {
                "name": "Test Sub Stage 2",
                "type": "pre",
            }
        )
        cls.stage_3 = cls.env["sale.subscription.stage"].create(
            {
                "name": "Test Sub Stage 3 in progress",
                "type": "in_progress",
            }
        )
        cls.tag = cls.env["sale.subscription.tag"].create(
            {
                "name": "Test Tag",
            }
        )

        cls.sub1 = cls.create_sub({})
        cls.sub2 = cls.create_sub(
            {
                "template_id": cls.tmpl3.id,
            }
        )
        cls.sub3 = cls.create_sub(
            {
                "template_id": cls.tmpl2.id,
                "pricelist_id": cls.pricelist2.id,
            }
        )
        cls.sub4 = cls.create_sub(
            {
                "template_id": cls.tmpl3.id,
                "recurring_rule_boundary": False,
                "date_start": fields.Date.today(),
            }
        )
        cls.sub5 = cls.create_sub(
            {
                "template_id": cls.tmpl4.id,
                "pricelist_id": cls.pricelist2.id,
                "date_start": fields.Date.today(),
                "recurring_next_date": fields.Date.today() - relativedelta(days=1),
            }
        )
        cls.sub6 = cls.create_sub(
            {
                "template_id": cls.tmpl5.id,
                "recurring_rule_boundary": False,
                "date_start": "2099-01-01",
            }
        )
        cls.sub7 = cls.create_sub(
            {
                "template_id": cls.tmpl2.id,
                "pricelist_id": cls.pricelist2.id,
                "date_start": fields.Date.today() - relativedelta(days=100),
                "in_progress": True,
            }
        )
        cls.sub8 = cls.create_sub(
            {
                "template_id": cls.tmpl2.id,
                "pricelist_id": cls.pricelist2.id,
                "date_start": fields.Date.today() - relativedelta(days=100),
                "in_progress": True,
                "journal_id": cls.cash_journal.id,
            }
        )
        cls.sub9 = cls.create_sub(
            {
                "template_id": cls.tmpl3.id,
                "date_start": fields.Date.today() - relativedelta(days=100),
                "in_progress": True,
                "recurring_rule_boundary": True,
            }
        )

        cls.sub_line = cls.create_sub_line(cls.sub1)
        cls.sub_line2 = cls.env["sale.subscription.line"].create(
            {
                "company_id": 1,
                "sale_subscription_id": cls.sub1.id,
            }
        )
        cls.sub_line21 = cls.create_sub_line(cls.sub2)
        cls.sub_line22 = cls.create_sub_line(cls.sub2, cls.product_2.id)
        cls.sub_line31 = cls.create_sub_line(cls.sub3)
        cls.sub_line32 = cls.create_sub_line(cls.sub3, cls.product_2.id)
        cls.sub_line41 = cls.create_sub_line(cls.sub4)
        cls.sub_line42 = cls.create_sub_line(cls.sub4, cls.product_2.id)
        cls.sub_line51 = cls.create_sub_line(cls.sub5)
        cls.sub_line52 = cls.create_sub_line(cls.sub5, cls.product_2.id)
        cls.sub_line71 = cls.create_sub_line(cls.sub7)
        cls.sub_line72 = cls.create_sub_line(cls.sub7, cls.product_2.id)

        cls.close_reason = cls.env["sale.subscription.close.reason"].create(
            {
                "name": "Test Close Reason",
            }
        )
        cls.sub_line2.read(["name", "price_unit"])
        cls.sub_line2.unlink()

        # Pricelists.
        cls.pricelist_l1 = cls._create_price_list("Level 1")
        cls.pricelist_l2 = cls._create_price_list("Level 2")
        cls.pricelist_l3 = cls._create_price_list("Level 3")
        cls.env["product.pricelist.item"].create(
            {
                "pricelist_id": cls.pricelist_l3.id,
                "applied_on": "0_product_variant",
                "compute_price": "formula",
                "base": "pricelist",
                "base_pricelist_id": cls.pricelist_l1.id,
                "product_id": cls.product_1.id,
            }
        )
        cls.env["product.pricelist.item"].create(
            {
                "pricelist_id": cls.pricelist_l2.id,
                "applied_on": "3_global",
                "compute_price": "formula",
                "base": "pricelist",
                "base_pricelist_id": cls.pricelist_l1.id,
            }
        )
        cls.env["product.pricelist.item"].create(
            {
                "pricelist_id": cls.pricelist_l1.id,
                "applied_on": "3_global",
                "compute_price": "formula",
                "base": "standard_price",
                "fixed_price": 1000,
            }
        )

    @classmethod
    def create_sub_template(cls, vals):
        code = str(uuid.uuid4().hex)
        default_vals = {
            "name": "Test Template " + code,
            "code": code,
            "description": "Some sort of subscription terms",
            "product_ids": [
                Command.set(
                    [
                        cls.product_1.product_tmpl_id.id,
                        cls.product_2.product_tmpl_id.id,
                    ]
                )
            ],
        }
        default_vals.update(vals)
        rec = cls.env["sale.subscription.template"].create(default_vals)
        return rec

    @classmethod
    def create_sub(cls, vals):
        default_vals = {
            "company_id": 1,
            "partner_id": cls.partner.id,
            "template_id": cls.tmpl1.id,
            "tag_ids": [Command.set([cls.tag.id])],
            "stage_id": cls.stage.id,
            "pricelist_id": cls.pricelist1.id,
            "fiscal_position_id": cls.fiscal.id,
        }
        default_vals.update(vals)
        rec = cls.env["sale.subscription"].create(default_vals)
        return rec

    @classmethod
    def create_sub_line(cls, sub, prod=None):
        ssl = cls.env["sale.subscription.line"].create(
            {
                "company_id": 1,
                "sale_subscription_id": sub.id,
                "product_id": prod or cls.product_1.id,
            }
        )
        return ssl

    @classmethod
    def _create_price_list(cls, name):
        return cls.env["product.pricelist"].create(
            {
                "name": name,
                "active": True,
                "currency_id": cls.env.ref("base.USD").id,
                "company_id": cls.env.company.id,
            }
        )

    def _ensure_subscription_pricelist(self, subscription):
        if subscription.pricelist_id:
            return
        pricelist = (
            subscription.sale_order_id.pricelist_id
            or subscription.sale_order_ids[:1].pricelist_id
            or subscription.partner_id.with_company(
                subscription.company_id
            ).property_product_pricelist
            or subscription.partner_id.property_product_pricelist
        )
        if pricelist:
            subscription.pricelist_id = pricelist

    def test_subscription_oca_sale_order(self):
        # SO standard flow
        so = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "partner_invoice_id": self.partner.id,
                "partner_shipping_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "name": self.product_1.name,
                            "product_id": self.product_1.id,
                            "product_uom_qty": 2,
                            "product_uom_id": self.product_1.uom_id.id,
                            "price_unit": self.product_1.list_price,
                        },
                    )
                ],
            }
        )
        so._compute_subscriptions_count()
        self.assertEqual(so.subscriptions_count, 0)
        action = so.action_view_subscriptions()
        self.assertIsInstance(action, dict)
        so.with_context(uid=1).action_confirm()  # without subs.

    def test_subscription_oca_sale_order_no_autostart(self):
        so = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "partner_invoice_id": self.partner.id,
                "partner_shipping_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "name": self.product_3.name,
                            "product_id": self.product_3.id,
                            "product_uom_qty": 2,
                            "product_uom_id": self.product_3.uom_id.id,
                            "price_unit": self.product_3.list_price,
                        },
                    )
                ],
            }
        )
        so.with_context(uid=1).action_confirm()
        so._compute_subscriptions_count()
        self.assertEqual(so.subscription_ids.stage_id.name, False)

    def test_subscription_oca_sale_order_autostart(self):
        self.env.company.automatic_subscription_start = True
        so = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "partner_invoice_id": self.partner.id,
                "partner_shipping_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "name": self.product_3.name,
                            "product_id": self.product_3.id,
                            "product_uom_qty": 2,
                            "product_uom_id": self.product_3.uom_id.id,
                            "price_unit": self.product_3.list_price,
                        },
                    )
                ],
            }
        )
        so.with_context(uid=1).action_confirm()
        so._compute_subscriptions_count()
        self.assertEqual(so.subscription_ids.stage_id.type, "in_progress")

    def test_subscription_oca_sub_lines(self):
        # sale.subscription.line
        self.assertEqual(self.sub_line.name, self.sub_line.product_id.display_name)
        self.assertIsNotNone(self.sub_line.tax_ids)
        self.assertGreater(self.sub_line.price_unit, 0)
        self.assertAlmostEqual(self.sub_line.price_total, self.sub1.amount_total, 2)
        self.assertEqual(self.sub_line.discount, 0)
        res = self.sub_line._get_display_price(self.product_2)
        self.assertAlmostEqual(res, 38.25, 2)
        sol_res = self.sub_line._prepare_sale_order_line()
        self.assertIsInstance(sol_res, dict)
        move_res = self.sub_line._prepare_account_move_line()
        self.assertIsInstance(move_res, dict)

    @patch(
        "odoo.addons.subscription_oca.models.sale_subscription."
        "SaleSubscription.generate_invoice"
    )
    def test_subscription_oca_sub_cron_error(self, generate_invoice_patch):
        # Simulate something failing in generating an invoice,
        # we expect something being logged
        generate_invoice_patch.side_effect = exceptions.UserError("Error")
        with mute_logger("odoo.addons.subscription_oca.models.sale_subscription"):
            with self.assertRaises(exceptions.UserError):
                self.sub1.cron_subscription_management()

    def test_subscription_oca_sub_cron(self):
        # sale.subscription
        self.sub1.cron_subscription_management()
        # invoice should be created by cron
        inv_id = self.env["account.move"].search(
            [("subscription_id", "=", self.sub1.id)]
        )
        self.assertEqual(len(inv_id), 1)
        self.assertAlmostEqual(self.sub1.recurring_total, 27.95, 2)
        self.assertAlmostEqual(
            self.sub1.amount_total,
            sum(self.sub1.sale_subscription_line_ids.mapped("price_total")),
            2,
        )
        self.assertAlmostEqual(self.sub2.recurring_total, 66.2, 2)
        self.assertAlmostEqual(
            self.sub2.amount_total,
            sum(self.sub2.sale_subscription_line_ids.mapped("price_total")),
            2,
        )

    def test_subscription_oca_sub1_workflow(self):
        res = self._collect_all_sub_test_results(self.sub1)
        self.assertTrue(res[0])
        self.assertTrue(res[1])
        self.assertEqual(res[3], 2)
        self.assertAlmostEqual(res[4], 2 * self.sub1.amount_total, 2)
        self.assertEqual(res[5], 2)
        self.assertEqual(res[7], 1)
        self.assertEqual(
            res[9],
            fields.Date.today() + relativedelta(months=1),
        )
        self.assertEqual(res[10], self.partner_2.property_product_pricelist.id)
        self.assertFalse(res[11])
        self.assertEqual(res[12], "ir.actions.act_window")

    def test_subscription_oca_sub2_workflow(self):
        res = self._collect_all_sub_test_results(self.sub2)
        self.assertTrue(res[0])
        self.assertTrue(res[1])
        self.assertEqual(res[3], 2)
        self.assertAlmostEqual(res[4], 2 * self.sub2.amount_total, 2)
        self.assertEqual(res[5], 2)
        self.assertEqual(res[7], 1)
        self.assertEqual(
            res[9],
            fields.Date.today() + relativedelta(weeks=1),
        )
        self.assertEqual(res[10], self.partner_2.property_product_pricelist.id)
        self.assertFalse(res[11])

    def test_subscription_oca_sub3_workflow(self):
        res = self._collect_all_sub_test_results(self.sub3)
        self.assertTrue(res[0])
        self.assertTrue(res[1])
        self.assertEqual(res[3], 2)
        self.assertAlmostEqual(res[4], 2 * self.sub3.amount_total, 2)
        self.assertEqual(res[5], 2)
        self.assertEqual(res[6], "ir.actions.act_window")
        self.assertEqual(res[7], 1)
        self.assertEqual(
            res[9],
            fields.Date.today() + relativedelta(days=1),
        )
        self.assertEqual(res[10], self.partner_2.property_product_pricelist.id)
        self.assertFalse(res[11])

    def test_subscription_oca_sub4_workflow(self):
        res = self._collect_all_sub_test_results(self.sub4)
        self.assertTrue(res[0])
        self.assertTrue(res[1])
        self.assertEqual(res[2], "ir.actions.act_window")
        self.assertEqual(res[3], 2)
        self.assertAlmostEqual(res[4], 2 * self.sub4.amount_total, 2)
        self.assertEqual(res[5], 2)
        self.assertEqual(res[7], 1)
        self.assertEqual(
            res[9],
            fields.Date.today() + relativedelta(weeks=1),
        )
        self.assertEqual(res[10], self.partner_2.property_product_pricelist.id)
        self.assertFalse(res[11])

    def test_subscription_oca_sub5_workflow(self):
        res = self._collect_all_sub_test_results(self.sub5)
        self.assertTrue(res[0])
        self.assertTrue(res[1])
        self.assertEqual(res[3], 2)
        self.assertAlmostEqual(res[4], 2 * self.sub5.amount_total, 2)
        self.assertEqual(res[5], 2)
        self.assertEqual(res[7], 1)
        self.assertEqual(
            res[9],
            fields.Date.today() + relativedelta(years=1),
        )
        self.assertEqual(res[10], self.partner_2.property_product_pricelist.id)
        self.assertFalse(res[11])
        self.sub5.recurring_next_date = fields.Date.today()
        self.sub5.template_id = self.tmpl5
        self._ensure_subscription_pricelist(self.sub5)
        self.sub5._onchange_template_id()
        self._ensure_subscription_pricelist(self.sub5)
        self.sub5.invoice_ids.unlink()
        self._ensure_subscription_pricelist(self.sub5)
        self.sub5._onchange_template_id()

    def test_subscription_oca_next_invoice_date_respects_future_start_onchange(self):
        subscription = self.create_sub({"template_id": self.tmpl3.id})
        future_start = fields.Date.today() + relativedelta(days=10)

        subscription.date_start = future_start
        subscription._onchange_template_id()

        self.assertEqual(subscription.recurring_next_date, future_start)

    def test_subscription_oca_next_invoice_date_respects_start_without_invoices(self):
        subscription = self.create_sub({"template_id": self.tmpl1.id})
        future_start = fields.Date.today() + relativedelta(days=15)

        subscription.calculate_recurring_next_date(future_start)

        self.assertEqual(subscription.recurring_next_date, future_start)

    def test_subscription_oca_sub7_workflow(self):
        res = self._collect_all_sub_test_results(self.sub7.with_context(uom=2))
        self.assertTrue(res[0])
        self.assertTrue(res[1])
        self.assertEqual(res[3], 2)
        self.assertAlmostEqual(res[4], 2 * self.sub7.amount_total, 2)
        self.assertEqual(res[5], 2)
        self.assertEqual(res[7], 1)
        self.assertEqual(
            res[9],
            fields.Date.today() + relativedelta(days=1),
        )
        self.assertEqual(res[10], self.partner_2.property_product_pricelist.id)
        self.assertFalse(res[11])

    def test_subscription_oca_sub8_workflow(self):
        subscription = self.sub8
        subscription.create_sale_order()
        subscription.create_invoice()
        self.sub8.journal_id = self.sale_journal
        subscription.create_invoice()
        self.sub8.template_id.invoicing_mode = "invoice"
        with self.assertRaises(exceptions.UserError):
            subscription.generate_invoice()
        self.sub8.template_id.invoicing_mode = "invoice_send"
        with self.assertRaises(exceptions.UserError):
            subscription.generate_invoice()
        self.sub8.template_id.invoicing_mode = "sale_and_invoice"
        with self.assertRaises(exceptions.UserError):
            subscription.generate_invoice()
        # add lines and repeat
        self.sub_line81 = self.env["sale.subscription.line"].create(
            {
                "company_id": 1,
                "sale_subscription_id": self.sub8.id,
                "product_id": self.product_1.id,
            }
        )
        self.sub_line82 = self.env["sale.subscription.line"].create(
            {
                "company_id": 1,
                "sale_subscription_id": self.sub8.id,
                "product_id": self.product_2.id,
            }
        )
        subscription.create_sale_order()
        subscription.create_invoice()
        subscription.journal_id = self.sale_journal
        subscription.create_invoice()
        subscription.template_id.invoicing_mode = "invoice"
        subscription.generate_invoice()
        subscription.template_id.invoicing_mode = "invoice_send"
        subscription.generate_invoice()
        subscription.template_id.invoicing_mode = "sale_and_invoice"
        order = subscription.create_sale_order()
        order.with_context(uid=1).action_confirm()
        subscription.sale_subscription_line_ids.mapped("product_id").write(
            {"invoice_policy": "order"}
        )
        subscription.generate_invoice()
        subscription._check_dates("2099-01-01", "2099-01-01")
        subscription._check_dates("2098-01-01", "2099-01-01")
        subscription._check_dates("2098-01-01", "2097-01-01")
        subscription._check_dates(fields.Date.today(), fields.Date.today())
        subscription._check_dates(fields.Datetime.now(), fields.Datetime.now())
        subscription.write({"stage_id": self.stage_2})

    def test_subscription_oca_sub8_workflow_portal(self):
        # portal user
        subscription = self.sub8.with_user(self.portal_user)
        sale_order = subscription.create_sale_order()
        self.assertFalse(sale_order)
        move_id = subscription.with_user(self.portal_user).create_invoice()
        self.assertFalse(move_id)
        with self.assertRaises(exceptions.AccessError):
            subscription.manual_invoice()
        with self.assertRaises(exceptions.AccessError):
            subscription.calculate_recurring_next_date(fields.Datetime.now())
        with self.assertRaises(exceptions.AccessError):
            subscription.partner_id = self.partner_2

    def test_subscription_oca_sub_stage(self):
        # sale.subscription.stage
        self.stage._check_lot_product()  # should not raise

    def test_x_subscription_oca_pricelist_related(self):
        res = self.partner.read(["subscription_count", "subscription_ids"])
        self.assertEqual(res[0]["subscription_count"], 9)
        res = self.partner.action_view_subscription_ids()
        self.assertIsInstance(res, dict)
        sale_order = self.sub1.create_sale_order()
        sale_order.with_context(uid=1).create_subscription(
            sale_order.order_line, self.tmpl1
        )
        sale_order.get_next_interval(
            self.tmpl1.recurring_rule_type, self.tmpl1.recurring_interval
        )
        self.sub_line.product_uom_qty = 100
        self.internal_user.write(
            {
                "group_ids": [
                    Command.link(self.env.ref("sale.group_discount_per_so_line").id)
                ]
            }
        )
        self.env.user.write(
            {
                "group_ids": [
                    Command.link(self.env.ref("sale.group_discount_per_so_line").id)
                ]
            }
        )
        disc = self.sub_line.read(["discount"])
        self.assertEqual(disc[0]["discount"], 0)
        wiz = self.env["close.reason.wizard"].create({})
        wiz.with_context(active_id=self.sub1.id).button_confirm()
        self.assertEqual(self.sub1.stage_id.name, "Closed")
        self.assertTrue(self.sub1.active)
        self.tmpl1.action_view_subscription_ids()
        self.tmpl1.action_view_product_ids()
        self.tmpl1.read(["product_ids_count", "subscription_count"])
        with self.assertRaises(exceptions.ValidationError):
            self.env["sale.subscription.stage"].create(
                {
                    "name": "Test Sub Stage",
                    "type": "post",
                }
            )
        pricelist = self.sub_line.sale_subscription_id.pricelist_id.copy(
            {"currency_id": self.env.ref("base.THB").id}
        )
        item1 = self.env["product.pricelist.item"].create(
            {
                "pricelist_id": pricelist.id,
                "product_id": self.product_1.product_variant_id.id,
                "name": "Test special rule 1",
                "applied_on": "0_product_variant",
                "price": 3,
            }
        )
        self.sub_line.sale_subscription_id.pricelist_id = pricelist
        self.sub_line.product_uom_qty = 200
        res = self.sub_line.read(["discount"])
        self.assertEqual(res[0]["discount"], 100)
        item1.unlink()
        self.env["product.pricelist.item"].create(
            {
                "pricelist_id": pricelist.id,
                "product_id": self.product_1.product_variant_id.id,
                "name": "Test special rule 2",
                "base": "pricelist",
                "base_pricelist_id": self.pricelist1.id,
                "applied_on": "0_product_variant",
            }
        )
        self.env["product.pricelist.item"].create(
            {
                "pricelist_id": self.pricelist1.id,
                "product_id": self.product_1.product_variant_id.id,
                "name": "Test special rule 3",
                "applied_on": "0_product_variant",
                "base": "standard_price",
            }
        )
        self.sub_line.sale_subscription_id.pricelist_id = pricelist
        self.sub_line.product_uom_qty = 300
        res = self.sub_line.read(["discount"])
        self.assertEqual(res[0]["discount"], 100)

    def test_x_subscription_oca_pricelist_related_2(self):
        self.pricelist_l3.currency_id = self.env.ref("base.THB")
        self.sub_line.sale_subscription_id.pricelist_id = self.pricelist_l3
        res = self.sub_line._get_display_price(self.product_1)
        conversion_rate = self.env.company.currency_id._get_conversion_rate(
            self.env.company.currency_id,
            self.pricelist_l3.currency_id,
            self.env.company,
            fields.Date.today(),
        )
        self.assertAlmostEqual(
            int(res),
            round(self.product_1.standard_price * conversion_rate),
        )
        self.sub_line.product_uom_qty = 300
        res = self.sub_line.read(["discount"])
        self.assertEqual(res[0]["discount"], 0)

    def test_open_subscription(self):
        invoice = self.sub1.create_invoice()
        action = invoice.action_open_subscription()
        self.assertEqual(action["res_id"], self.sub1.id)

    def test_subscription_oca_date_start(self):
        self.sub6.write({"stage_id": self.stage_3})
        self.assertEqual(fields.Date.to_string(self.sub6.date_start), "2099-01-01")
        self.sub3.write({"stage_id": self.stage_3})
        self.assertEqual(self.sub3.date_start, fields.Date.today())

    def test_subscription_oca_date_start_empty(self):
        self.sub3.date_start = False
        self.sub3.write({"stage_id": self.stage_3})
        self.assertEqual(self.sub3.date_start, fields.Date.today())

    def _collect_all_sub_test_results(self, subscription):
        """Creates the invoice of a subscription and returns its data
        :param subscription: subscription to invoice
        :returns: Lists with the following data
            returns[0]: Created sale order record
            returns[1]: Created invoice record
            returns[2]: Type of the action to see a manually created invoice
            returns[3]: Number of invoices
            returns[4]: Amount total (with taxes) of all the invoices
            returns[5]: Invoices count of the subscription
            returns[6]: Type of the action to the subscription invoices
            returns[7]: Sale order count of the subscription
            returns[8]: Id of the sale order
            returns[9]: Recurring next date of the subscription
            returns[10]: Id of the pricelist of the subsciption
            returns[11]: Fiscal position record of the subscription
            returns[12]: Type of the wizard action close a subscription
            returns[13]: Subscription stages
        """
        test_res = []
        sale_order = subscription.create_sale_order()
        test_res.append(sale_order)
        move_id = subscription.create_invoice()
        test_res.append(move_id)
        res = subscription.manual_invoice()
        test_res.append(res["type"])
        inv_ids = self.env["account.move"].search(
            [("subscription_id", "=", subscription.id)]
        )
        test_res.append(len(inv_ids))
        test_res.append(sum(inv_ids.mapped("amount_total")))
        test_res.append(subscription.account_invoice_ids_count)
        res = subscription.action_view_account_invoice_ids()
        test_res.append(res["type"])
        test_res.append(subscription.sale_order_ids_count)
        subscription.action_view_sale_order_ids()
        test_res.append(subscription.sale_order_ids.id)
        subscription.calculate_recurring_next_date(fields.Datetime.now())
        test_res.append(subscription.recurring_next_date)
        subscription.partner_id = self.partner_2
        subscription.onchange_partner_id()
        test_res.append(subscription.pricelist_id.id)
        subscription.onchange_partner_id_fpos()
        test_res.append(subscription.fiscal_position_id)
        res = subscription.action_close_subscription()
        self.assertEqual(res["type"], "ir.actions.act_window")
        test_res.append(res["type"])
        group_stage_ids = subscription._read_group_stage_ids(
            stages=self.env["sale.subscription.stage"].search([]), domain=[]
        )
        test_res.append(group_stage_ids)
        return test_res

    def test_manual_discount_persistence(self):
        """Verify manual discount is preserved when changing quantity (Fix #1320)"""
        # 1. Grant discount permissions for the test user
        self.env.user.write(
            {
                "group_ids": [
                    Command.link(self.env.ref("sale.group_discount_per_so_line").id)
                ]
            }
        )

        # 2. Create subscription line with standard pricelist (initial 0% discount)
        sub = self.create_sub({"pricelist_id": self.pricelist1.id})
        line = self.env["sale.subscription.line"].create(
            {
                "sale_subscription_id": sub.id,
                "product_id": self.product_1.id,
                "product_uom_qty": 1.0,
            }
        )

        # 3. Simulate a manual 10% discount input
        line.discount = 10.0

        # 4. Change quantity (this used to trigger the bug that reset the discount)
        line.product_uom_qty = 5.0
        line._compute_discount()

        # 5. Final verification
        self.assertEqual(
            line.discount,
            10.0,
            "Manual discount was lost after changing the quantity (Bug #1320)",
        )

    def test_display_type_section_line_computes_and_prepares(self):
        # Section line
        line = self.env["sale.subscription.line"].create(
            {
                "company_id": 1,
                "sale_subscription_id": self.sub1.id,
                "display_type": "line_section",
                "name": "Plans and prices",
                "sequence": 5,
            }
        )

        # Computes: must be all zero or empty
        self.assertEqual(line.price_unit, 0.0)
        self.assertEqual(line.discount, 0.0)
        self.assertEqual(line.price_subtotal, 0.0)
        self.assertEqual(line.price_total, 0.0)
        self.assertEqual(line.amount_tax_line_amount, 0.0)
        self.assertFalse(line.tax_ids, "tax_ids must be empty with display_type")

        # The name should not be overwritten by the product (it keeps what we set)
        self.assertEqual(line.name, "Plans and prices")

        # Prepare values: only display fields
        so_vals = line._prepare_sale_order_line()
        self.assertEqual(so_vals.get("display_type"), "line_section")
        self.assertEqual(so_vals.get("name"), "Plans and prices")
        self.assertEqual(so_vals.get("sequence"), 5)

        # It should not include product/price keys
        self.assertNotIn("product_id", so_vals)
        self.assertNotIn("price_unit", so_vals)
        self.assertNotIn("discount", so_vals)
        self.assertNotIn("tax_ids", so_vals)

        aml_vals = line._prepare_account_move_line()
        self.assertEqual(aml_vals.get("display_type"), "line_section")
        self.assertEqual(aml_vals.get("name"), "Plans and prices")
        self.assertEqual(aml_vals.get("sequence"), 5)
        self.assertNotIn("product_id", aml_vals)
        self.assertNotIn("price_unit", aml_vals)
        self.assertNotIn("discount", aml_vals)
        self.assertNotIn("tax_ids", aml_vals)

    def test_display_type_note_line_computes_and_prepares(self):
        # Note line
        line = self.env["sale.subscription.line"].create(
            {
                "company_id": 1,
                "sale_subscription_id": self.sub1.id,
                "display_type": "line_note",
                "name": "Note: discount applicable from the 2nd year",
                "sequence": 15,
            }
        )
        # Computes: zero / empty
        self.assertEqual(line.price_unit, 0.0)
        self.assertEqual(line.discount, 0.0)
        self.assertEqual(line.price_subtotal, 0.0)
        self.assertEqual(line.price_total, 0.0)
        self.assertEqual(line.amount_tax_line_amount, 0.0)
        self.assertFalse(line.tax_ids)

        # Prepare values: only display fields
        so_vals = line._prepare_sale_order_line()
        self.assertEqual(so_vals.get("display_type"), "line_note")
        self.assertEqual(
            so_vals.get("name"), "Note: discount applicable from the 2nd year"
        )
        self.assertEqual(so_vals.get("sequence"), 15)
        self.assertNotIn("product_id", so_vals)
        self.assertNotIn("price_unit", so_vals)
        self.assertNotIn("discount", so_vals)
        self.assertNotIn("tax_ids", so_vals)

        aml_vals = line._prepare_account_move_line()
        self.assertEqual(aml_vals.get("display_type"), "line_note")
        self.assertEqual(
            aml_vals.get("name"), "Note: discount applicable from the 2nd year"
        )
        self.assertEqual(aml_vals.get("sequence"), 15)
        self.assertNotIn("product_id", aml_vals)
        self.assertNotIn("price_unit", aml_vals)
        self.assertNotIn("discount", aml_vals)
        self.assertNotIn("tax_ids", aml_vals)

    def test_display_type_toggle_from_normal_line(self):
        # Start with a normal line (with product) so that there are amounts > 0
        line = self.create_sub_line(self.sub1, self.product_1.id)
        self.assertGreater(line.price_subtotal, 0.0)
        self.assertTrue(line.tax_ids)

        # Now we convert it to a display line (note or section)
        line.display_type = "line_note"
        # Computes must be all zero/empty
        self.assertEqual(line.price_unit, 0.0)
        self.assertEqual(line.discount, 0.0)
        self.assertEqual(line.price_subtotal, 0.0)
        self.assertEqual(line.price_total, 0.0)
        self.assertEqual(line.amount_tax_line_amount, 0.0)
        self.assertFalse(line.tax_ids)

        # Prepared values have to be display
        so_vals = line._prepare_sale_order_line()
        self.assertEqual(so_vals.get("display_type"), "line_note")
        self.assertIn("name", so_vals)
        self.assertNotIn("product_id", so_vals)
        self.assertNotIn("price_unit", so_vals)
        self.assertNotIn("discount", so_vals)

        aml_vals = line._prepare_account_move_line()
        self.assertEqual(aml_vals.get("display_type"), "line_note")
        self.assertIn("name", aml_vals)
        self.assertNotIn("product_id", aml_vals)
        self.assertNotIn("price_unit", aml_vals)
        self.assertNotIn("discount", aml_vals)
        self.assertNotIn("tax_ids", aml_vals)
