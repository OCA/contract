# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase


class TestContractDiscount(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.discount_group = cls.env.ref("sale.group_discount_per_so_line")

    def _views_showing_discount(self):
        views = {
            "contract.contract": "form",
            "contract.line": "list",
            "contract.template": "form",
            "contract.template.line": "form",
        }
        return {
            model: 'name="discount"'
            in self.env[model].get_views([(False, view_type)])["views"][view_type][
                "arch"
            ]
            for model, view_type in views.items()
        }

    def test_discount_follows_the_sale_discount_group(self):
        self.env.user.group_ids -= self.discount_group
        self.assertFalse(any(self._views_showing_discount().values()))
        self.env.user.group_ids += self.discount_group
        self.assertTrue(all(self._views_showing_discount().values()))
