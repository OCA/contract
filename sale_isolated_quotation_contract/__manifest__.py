# Copyright 2026 KMEE
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Sale Isolated Quotation - Convert to Contract",
    "summary": "Convert an isolated quotation into a recurring contract",
    "version": "18.0.1.0.0",
    "category": "Sales",
    "website": "https://github.com/OCA/contract",
    "author": "KMEE, Odoo Community Association (OCA)",
    "maintainers": ["mileo"],
    "license": "AGPL-3",
    "depends": ["sale_isolated_quotation", "contract_sale"],
    "data": [
        "security/ir.model.access.csv",
        "wizards/sale_quotation_convert_contract_views.xml",
        "views/sale_order_views.xml",
        "views/contract_views.xml",
    ],
    "installable": True,
}
