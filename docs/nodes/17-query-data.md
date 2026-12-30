# Query data: the CXI databases and the SQL check

**Features:** 4c (connection), 5d (data description), 9a (SQL check), 10a (run the query)
**Nodes:** Context builder, Check permission, Run tool

## Purpose
Let the model write a query for the CXI databases, and make sure only a safe one runs. The reason is in decision 0008. The source documents are in `docs/cxi/`.

## The tool
`query_data(sql)` (read). It returns column names and rows.

## Connection (4c)
* SQL-1: CXI is read only for this app. The login can only read the allowed objects. It is created once by a person in SSMS, never by the app.
* SQL-2: The role from the verified token picks the connection setting (`admin` uses `ADMIN_DB_URL`). An unknown role gets no connection.
* SQL-3: An error names the database. It never shows the connection string.

## Data description (5d)
* SQL-4: One list in the project says which objects (views or tables) each role may read. The prompt, the SQL check and the read only login all follow that list.
* SQL-5: The prompt describes only the objects this role may read: what one row means, the columns, the units, and the rules for the numbers (for example "a rate is total declines divided by total attempts").
* SQL-6: The prompt also gives the last loaded date for transactions and for the ATM estate. They differ: in the December 2026 copy, transactions end on 31 July 2026 and the estate runs to December 2026.

## The SQL check (9a)
Plain code, before every query. The query is read by a real SQL parser, not searched as text.
* SQL-7: Exactly one statement, and it only reads. `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `SELECT INTO`, `EXEC` and every `CREATE`, `ALTER` or `DROP` are refused.
* SQL-8: Every object in the query must be on the list for this role, written with its full name. System tables, linked servers, `OPENROWSET` and `OPENQUERY` are refused.
* SQL-9: A query that breaks SQL-7, or uses an object this role may not read, is denied (feature 9b). It stops and never replans.
* SQL-10: A query the parser cannot read, or one that names an object that does not exist, is a broken query, not a denial. The model may correct it (feature 13).

## Running it (10a)
* SQL-11: A query stops after a time limit, and at most a set number of rows is read. Both are settings. When rows were cut, the reply says so.
* SQL-12: The query text is a tool argument, so it is never in a log at INFO or above. It is saved in `tool_calls`.

## Tests
All offline, with a fake connection. Each kind of refused statement, two statements in one, a forbidden view hidden inside a subquery, a CTE and a `UNION`, a comment that hides a second statement, an object of another role, an object that does not exist, and the row limit.

## Open questions
* How the data for the chat is built, and so which objects go on the list (SQL-4). Decide before 5d.
* Which roles exist and what each may read. `admin` and `user` come from the CXI application, where `user` sees only ATM Estate. Decide before 5d.
* Should a role also be limited to some regions? If yes, the database must do it, because a check of the query text cannot. Decide before 4c, because it changes the login.
* May CXI rows be sent to an outside model provider? The model has to see the rows to explain them. Decide before a real provider is used (feature 6).
