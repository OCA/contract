# Copyright 2026 Kenta Nakayama
# License AGPL-3 - See http://www.gnu.org/licenses/agpl.html

{
    "name": "Contracts Management - Recurring Purchases",
    "summary": "Generate recurring purchase orders from contracts",
    "version": "16.0.1.0.0",
    "category": "Contract Management",
    "license": "AGPL-3",
    "author": "Kenta Nakayama, Odoo Community Association (OCA)",
    "maintainers": ["KentakunOSS"],
    "website": "https://github.com/OCA/contract",
    "depends": ["contract_purchase"],
    "development_status": "Beta",
    "data": [
        "data/contract_cron.xml",
        "views/contract.xml",
        "views/contract_template.xml",
    ],
    "installable": True,
}
