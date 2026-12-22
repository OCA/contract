A quotation of *Sale Isolated Quotation* can end in two ways: a sales
order (one-off sale) or a contract (recurring sale). This module adds
the second one: the button **Convert to Contract** creates a contract
(*contract*) from the lines of the quotation.

The contract then generates the sales orders of each period (module
*contract_sale_generation*, when installed) that follow the usual flow
to the invoice. The same products are used on both paths: no product
needs to be marked as a contract product.

The quotation is locked as converted, like when it is converted to an
order, and quotation and contract point to each other.
