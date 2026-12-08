# Copyright 2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    "name": "Contract Line One-Time",
    "summary": "Invoice a contract line once, with the next invoice, then close it",
    "version": "19.0.1.0.0",
    "category": "Contract Management",
    "license": "AGPL-3",
    "author": "bosd, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/contract",
    "maintainers": ["bosd"],
    "depends": ["contract"],
    "data": [
        "views/contract.xml",
        "views/contract_line.xml",
        "views/contract_template.xml",
        "views/contract_template_line.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "contract_line_one_time/static/src/js/section_and_note.esm.js",
            "contract_line_one_time/static/src/xml/section_and_note.xml",
        ],
        "web.assets_tests": [
            "contract_line_one_time/static/tests/tours/*.esm.js",
        ],
    },
    "installable": True,
}
