# Query data: the CXI databases and the SQL check

**Features:** 4c (connection), 5d (data description), 9a (SQL check), 10a (run the query)
**Nodes:** Context builder, Check permission, Run tool

## Purpose
Let the model write a query for the CXI databases, and make sure only a safe one runs. The reason is in decision 0008. The source documents are in `docs/cxi/`, and what we found in the databases is in `docs/data/cxi-findings.md`.

## The tool
`query_data(sql)` (read). It returns column names and rows.

## Connection (4c)
* SQL-1: CXI is read only for this app. The login can only read the allowed objects. It is created once by a person, never by the app. The scripts are `backend/scripts/create_cxi_test_logins.sql` (a developer's own computer) and `create_cxi_admin_login.sql` (a real server).
* SQL-2: The role from the verified token picks the connection setting: the role in capital letters, then `_DB_URL` (`admin` uses `ADMIN_DB_URL`, `monitor` would use `MONITOR_DB_URL`). There is no list of roles in the code. A role without a setting gets no connection, and never the connection of another role. One setting reaches both databases. What a role can see is decided by the rights of its login in SQL Server, so there are no region rules in our code.
* SQL-3: An error names the database. It never shows the connection string. The driver's own error text can hold the server and login name, so it is never shown, logged or given to the model. The check in 4c follows this, and 10a must do the same for every query.

## Data description (5d)
* SQL-4: One list in the project says which objects (views or tables) each role may read. The prompt, the SQL check and the read only login all follow that list. A new role needs an entry here before the chat can answer for it.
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
* SQL-13: The role that picks the connection comes from the verified token in the request state. 10a tests this, with a message, a request body and a model reply that each name another role.

## Tests
All offline, with a fake connection. Each kind of refused statement, two statements in one, a forbidden view hidden inside a subquery, a CTE and a `UNION`, a comment that hides a second statement, an object of another role, an object that does not exist, and the row limit.

## Open questions
* How the data for the chat is built, and so which objects go on the list (SQL-4). Decide before 5d.
* What the role `user` may read in the end. For now it reads only the ATM estate data, as in the CXI application. Decide before 5d.
* May CXI rows be sent to an outside model provider? The model has to see the rows to explain them. Decide before a real provider is used (feature 6).
