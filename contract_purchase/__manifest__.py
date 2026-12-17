# Copyright 2026 Kenta Nakayama
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

{
    "name": "Contract from Purchase",
    "summary": "Integrate contracts management with purchase management",
    "version": "16.0.1.0.0",
    "category": "Purchases",
    "author": "Kenta Nakayama, Odoo Community Association (OCA)",
    "maintainers": ["KentakunOSS"],
    "website": "https://github.com/OCA/contract",
    "depends": ["purchase", "contract"],
    "development_status": "Beta",
    "data": [
        "security/ir.model.access.csv",
        "security/contract_purchase_security.xml",
        "views/contract_view.xml",
        "views/res_partner_view.xml",
    ],
    "license": "AGPL-3",
    "installable": True,
    "auto_install": False,
}
