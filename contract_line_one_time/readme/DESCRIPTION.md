Invoice a contract line once instead of every period: a setup fee, an
installation, a delivery charge, or a pickup fee at the end of the contract.

A line marked *Invoice Once* goes on one invoice and is then closed: its date
of last invoice is set to the date it was invoiced for, so it has no next
invoice date any more and the contract goes on with its other lines. Its
*Invoice Timing* decides which invoice:

- *With the next invoice* (default): the next invoice of the contract.
- *At the end*: the first invoice on or after the end date of the line, e.g. a
  pickup fee. The line waits until it has an end date.

A section can be marked *Invoice Once* as well. Every line below it, down to
the next section, is then invoiced once. As the section and its notes are only
printed on an invoice when one of its lines is invoiced, they disappear from
the following invoices together with the lines.
