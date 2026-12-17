# Copyright 2026 Kenta Nakayama
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

{
    "name": "Contract Sale/Purchase Generation Integration",
    "version": "16.0.1.0.0",
    "category": "Contract Management",
    "summary": "Manage generation type restrictions and permissions when both sale and purchase contract generation are installed",
    "author": "Kenta Nakayama, Odoo Community Association (OCA)",
    "maintainers": ["KentakunOSS"],
    "website": "https://github.com/OCA/contract",
    "license": "AGPL-3",
    "depends": [
        "contract_purchase_generation",
        "contract_sale_generation",
    ],
    "data": [
        "views/contract.xml",
    ],
    "installable": True,
    "auto_install": True,
}