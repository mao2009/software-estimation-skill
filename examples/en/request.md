# Request - Invoice CSV export (fictional)

> Fictional example. No real customer, repository, or rate is represented.

We use the invoice list every day and currently have to copy rows by hand.

Please add:

1. A **CSV export** button on the invoice list. It should export exactly the rows currently shown by the filter, with invoice id, customer, amount, currency, and due date.
2. A **date range filter** (from / to) on the same screen. Both dates should be included. If the user enters an inverted range, show a validation message instead of running the query.
3. The file must open correctly in **Excel**. Some of our customer names contain Japanese and German characters.
4. Only the **finance role** may export invoice data. This is financial data, so please make sure it is protected and audited.

Out of scope for now: formatted Excel (XLSX) files and scheduled exports.

We would like to know the cost in USD. Our finance team can answer questions about roles, and we can confirm which Excel version we use.
