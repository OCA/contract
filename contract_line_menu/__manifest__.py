# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Contract Line Menu",
    "summary": "Adds contract lines menu entries in Invoicing and Sales",
    "version": "18.0.1.0.0",
    "category": "Contract Management",
    "author": "APSL - Nagarro, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/contract",
    "license": "AGPL-3",
    "depends": [
        "contract",
        "contract_sale",
    ],
    "data": [
        "views/contract_line.xml",
    ],
    "installable": True,
    "maintainers": ["miquelpascual"],
}
