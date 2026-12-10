# Request - 請求書CSV export（mixed-language, fictional）

> Fictional example. 実在の顧客・リポジトリ・単価ではありません。

請求書一覧の画面に **CSV export** を追加してください。Conditions:

- Export exactly the rows shown by the current filter. Columns: 請求書ID, customer name, amount, currency, due date.
- 日付の range filter（from / to）も追加してください。Both bounds are inclusive. 逆転した範囲は validation error を表示し、query を実行しないこと。
- ファイルは **Excel** で正しく開ける必要があります。Customer names contain 日本語 and German characters.
- 財務データなので、finance role を持つユーザーだけが export できること。Audit log もお願いします。

Out of scope: formatted XLSX, scheduled exports.

Estimate in USD, please. 出力は日本語でお願いします。Excel version と finance roles は customer side で確認できます。
