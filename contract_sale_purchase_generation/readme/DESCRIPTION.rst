This glue module is automatically installed when both
``contract_sale_generation`` and ``contract_purchase_generation`` are
installed. It provides:

* Filtering of ``generation_type`` selection options based on the contract
  type context.
* Onchange and constraint checks to prevent incompatible combinations of
  ``contract_type`` and ``generation_type``.
* Access-right guards on ``sale_count`` and ``purchase_count`` computation and
  smart-button visibility.