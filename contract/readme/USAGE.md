1.  Contracts are in Invoicing -\> Customers -\> Customer and Invoicing
    -\> Vendors -\> Supplier Contracts
2.  When creating a contract, fill fields for selecting the invoicing
    parameters:
    - a journal
    - a price list (optional)
3.  And add the lines to be invoiced with:
    - the product with a description, a quantity and a price
    - the recurrence parameters: interval (days, weeks, months, months
      last day or years), start date, date of next invoice
      (automatically computed, can be modified) and end date (optional)
    - auto-price, for having a price automatically obtained from the
      price list
    - \#START# - \#END# or \#INVOICEMONTHNAME# in the description field
      to display the start/end date or the start month of the invoiced
      period in the invoice line description
    - pre-paid (invoice at period start) or post-paid (invoice at start
      of next period)
4.  The "Generate Recurring Invoices from Contracts" cron runs daily to
    generate the invoices. If you are in debug mode, you can click on
    the invoice creation button.
5.  The *Show recurring invoices* shortcut on contracts shows all
    invoices created from the contract.
6.  The contract report can be printed from the Print menu
7.  The contract can be sent by email with the *Send by Email* button
8.  Contract templates can be created from the Configuration -\>
    Contracts -\> Contract Templates menu. They allow to define default
    journal, price list and lines when creating a contract. To use it,
    just select the template on the contract and fields will be filled
    automatically.

- Contract lines can be organised with sections and notes, which are carried
  over to the generated invoices. A note is invoiced along with the line it
  documents: its *Note Invoicing Mode* tells whether that is the line above or
  the line below it, and a note placed at the top of the contract or right
  under a section header is invoiced with the next line in any case. The
  setting is on the line form, reachable with the *View* button at the end
  of the row.
- If you are an Accounting Administrator, you can merge Contracts together by selecting them, and then Actions > Merge.
  Note that all the selected contracts must be for the same partner.
- Contracts appear in portal to following users in every contract:

![image](../static/src/screenshots/portal-my.png)

![image](../static/src/screenshots/portal-list.png)

![image](../static/src/screenshots/portal-detail.png)
