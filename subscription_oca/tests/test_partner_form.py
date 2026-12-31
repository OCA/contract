# Copyright 2026 La Famille Maghen
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPartnerForm(TransactionCase):
    def test_contact_form_opens_without_sales_rights(self):
        user = new_test_user(self.env, login="no_sales", groups="base.group_user")
        partner = self.env["res.partner"].create({"name": "Member"})
        with Form(partner.with_user(user)) as form:
            self.assertEqual(form.name, "Member")
