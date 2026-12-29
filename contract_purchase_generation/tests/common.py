# Copyright 2026 Kenta Nakayama
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from freezegun import freeze_time

from odoo import fields
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


def to_date(date):
    return fields.Date.to_date(date)


@tagged("post_install", "-at_install")
class ContractPurchaseCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Fallback for fresh CI databases without a pre-installed Chart of Accounts
        if not cls.env.company.chart_template_id:  # pragma: no cover
            coa = cls.env.ref("l10n_generic_coa.configurable_chart_template", False)
            if not coa:
                coa = cls.env["account.chart.template"].search(
                    [("visible", "=", True)], limit=1
                )
            coa.try_loading(company=cls.env.company, install_demo=False)
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.analytic_account = cls.env["account.analytic.account"].create(
            {
                "name": "Contracts",
                "plan_id": cls.env.ref("analytic.analytic_plan_internal").id,
            }
        )
        cls.payment_term_id = cls.env.ref(
            "account.account_payment_term_end_following_month"
        )
        cls.fiscal_position_id = cls.env["account.fiscal.position"].create(
            {"name": "Contracts"}
        )
        contract_date = "2020-01-15"
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "partner test contract",
                "property_supplier_payment_term_id": cls.payment_term_id.id,
                "property_account_position_id": cls.fiscal_position_id.id,
                "user_id": cls.env.user.id,
                "supplier_rank": 1,
            }
        )
        cls.product_1 = cls.env.ref("product.product_product_1")
        cls.product_1.supplier_taxes_id += cls.env["account.tax"].search(
            [("type_tax_use", "=", "purchase")], limit=1
        )
        cls.product_1.description_purchase = "Test description purchase"
        cls.line_template_vals = {
            "product_id": cls.product_1.id,
            "name": "Test Contract Template",
            "quantity": 2,
            "uom_id": cls.product_1.uom_po_id.id,
            "price_unit": 100,
            "recurring_rule_type": "yearly",
            "recurring_interval": 1,
            "display_type": False,
        }
        cls.template_vals = {
            "name": "Test Contract Template",
            "contract_type": "purchase",
            "contract_line_ids": [
                (0, 0, cls.line_template_vals),
            ],
        }
        cls.template = cls.env["contract.template"].create(cls.template_vals)
        cls.contract = cls.env["contract.contract"].create(
            {
                "name": "Test Contract",
                "partner_id": cls.partner.id,
                "contract_type": "purchase",
                "generation_type": "purchase",
                "purchase_autoconfirm": False,
                "group_id": cls.analytic_account.id,
                "date_start": "2020-01-15",
            }
        )
        uom_group_id = cls.env.ref("uom.group_uom")
        cls.env.user.groups_id = [(4, uom_group_id.id)]

        with Form(cls.contract) as contract_form, freeze_time(contract_date):
            contract_form.contract_template_id = cls.template
            contract_form.line_recurrence = True
            with contract_form.contract_line_ids.new() as line_form:
                line_form.product_id = cls.product_1
                line_form.name = "Services from #START# to #END#"
                line_form.quantity = 2
                line_form.price_unit = 100.0
                line_form.recurring_rule_type = "monthly"
                line_form.recurring_interval = 1
                line_form.date_start = "2020-01-15"
                line_form.recurring_next_date = "2020-01-15"
        cls.contract_line = cls.contract.contract_line_ids[1]

        cls.contract2 = cls.env["contract.contract"].create(
            {
                "name": "Test Contract 2",
                "generation_type": "purchase",
                "partner_id": cls.partner.id,
                "contract_type": "purchase",
                "contract_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.product_1.id,
                            "name": "Services from #START# to #END#",
                            "quantity": 1,
                            "uom_id": cls.product_1.uom_po_id.id,
                            "price_unit": 100,
                            "recurring_rule_type": "monthly",
                            "recurring_interval": 1,
                            "date_start": "2018-02-15",
                            "recurring_next_date": "2018-02-22",
                            "display_type": False,
                        },
                    )
                ],
            }
        )
