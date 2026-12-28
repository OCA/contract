# Copyright 2025 Simone Rubino - PyTech
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import api, exceptions, models

_logger = logging.getLogger(__name__)


class Merge(models.TransientModel):
    _name = "contract.merge"
    _description = "Merge contracts"

    @api.model
    def _get_contracts(self):
        """Get contracts to merge."""
        contract_ids = self.env.context.get("active_ids")
        contracts = self.env["contract.contract"].browse(contract_ids).sorted()
        return contracts

    @api.model
    def _check(self, contracts):
        """Check that `contracts` are suitable for merge."""
        if len(contracts) <= 1:
            raise exceptions.UserError(
                self.env._("Please select at least 2 contracts to merge")
            )
        if len(contracts.partner_id) != 1:
            raise exceptions.UserError(
                self.env._("Selected contracts must have the same partner")
            )

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        self._check(self._get_contracts())
        return res

    @api.model
    def _update_foreign_keys(self, source, target):
        """Update foreign keys that link to `source` to `target`."""
        self.env["base.partner.merge.automatic.wizard"]._update_foreign_keys_generic(
            target._name, source, target
        )

    @api.model
    def _update_reference_fields(self, source, target):
        """Update reference fields that link to `source` to `target`."""
        self.env[
            "base.partner.merge.automatic.wizard"
        ]._update_reference_fields_generic(target._name, source, target)

    def _merge(self, contracts):
        """Merge `contracts` in one contract and return it."""
        target = contracts[:1]
        source = contracts - target
        self._update_foreign_keys(source, target)
        self._update_reference_fields(source, target)
        _logger.info(
            "User #%s merged the contracts %r into %s",
            self.env.uid,
            source.ids,
            target.id,
        )
        source.unlink()
        return target

    def run(self):
        contracts = self._get_contracts()
        return self._merge(contracts).get_formview_action()
