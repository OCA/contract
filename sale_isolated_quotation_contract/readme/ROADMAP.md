- The contract does not keep a link to the CRM opportunity of the
  quotation: only the quotation does. Contracts have no opportunity field
  in the standard modules.
- Taxes of the quotation lines are not copied: contract lines have no
  tax field, the taxes come from the product (or from a localization
  module that extends `_prepare_contract_line_values` and
  `_prepare_contract_values`) when the contract generates the order.
- Optional lines of the quotation (*sale_management*) are not copied.
