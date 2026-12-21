- Base `product_contract` only copies the order lines whose product is a
  contract product, so section and note lines are lost when a contract is
  generated from a sale order.
- This module propagates the sale order's section and note lines to the
  generated contract:

  - a section is attached to the contract(s) of the product lines it spans,
    and is repeated in each of them when it is shared,
  - a note is attached to the contract of the product line it documents,
    whether that line sits above or below it,
  - the original ordering is preserved.
