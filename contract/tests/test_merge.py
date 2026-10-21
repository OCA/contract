# Copyright 2025 Simone Rubino - PyTech
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests import Form

from .test_contract import TestContractBase


class TestMergeBase(TestContractBase):
    def _run_wizard(self, contracts):
        """Run the merge wizard for `contracts`."""
        result_contract_action = (
            self.env["contract.merge"]
            .with_context(active_ids=contracts.ids)
            .create({})
            .run()
        )
        result_contract = self.env[result_contract_action["res_model"]].browse(
            result_contract_action["res_id"]
        )
        return result_contract


class TestMerge(TestMergeBase):
    def test_merged_lines(self):
        """The merged contract has the lines of merged contracts."""
        # Arrange
        contract = self.contract
        contract_line = contract.contract_line_ids
        other_contract = contract.copy()
        other_contract_line = other_contract.contract_line_ids
        # pre-condition
        self.assertEqual(len(contract_line), 1)
        self.assertEqual(len(other_contract_line), 1)
        self.assertNotEqual(contract_line, other_contract_line)

        # Act
        result_contract = self._run_wizard(contract | other_contract)

        # Assert
        self.assertCountEqual(
            result_contract.contract_line_ids,
            contract_line | other_contract_line,
        )

    def test_merge_single_contract(self):
        """At least 2 contracts are needed to merge."""
        with self.assertRaises(UserError):
            Form(self.env["contract.merge"].with_context(active_ids=self.contract.ids))

    def test_merge_different_partners(self):
        """Contracts of different partners cannot be merged."""
        other_contract = self.contract.copy(
            {"partner_id": self.env["res.partner"].create({"name": "Other"}).id}
        )
        contracts = self.contract | other_contract
        with self.assertRaises(UserError):
            Form(self.env["contract.merge"].with_context(active_ids=contracts.ids))
