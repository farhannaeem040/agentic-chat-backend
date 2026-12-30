# 0008: The model writes the SQL, code checks it before it runs

**Date:** 2026-12-30

**Decision:** The app answers questions about ATMs from the CXI databases (`CXI_SEM` and `CXI_PDM`, on SQL Server). For each question the model writes one SQL query. Our code checks the query, then runs it with a read only login. PostgreSQL still holds our own data: threads, messages, plans, steps and the audit log. The app never writes to CXI.

**Why:** Users ask in their own words, and the questions cannot all be listed in advance. A fixed list of approved measures would give safer numbers, but it could only answer what is on the list. The owner chose the open form.

**What it costs:** A query can run without an error and still give a wrong number, for example by averaging rates or by mixing up attempted and approved transactions. The checks below stop unsafe queries, not wrong ones. Three things lower the risk of a wrong one: the data description in the prompt (feature 5d), the dates and the query kept with every answer, and the accuracy set (feature 16b).

**What it means:**
* The SQL is a proposal from the model, like any other tool argument. The rules for checking it are in `docs/nodes/17-query-data.md`.
* There are two separate layers. Our check refuses a bad query, and the read only login could not change anything even if our check missed one.
* Decision 0003 still holds for Python and shell code: the app runs none written by the model. SQL is the one exception. It runs inside SQL Server under a limited login, not inside our app, so it needs no sandbox.
* The app has no write tool now, so approval and write once (feature 12) wait until there is one.

**Still open:** How the data for the chat is built: the existing `CXI_SEM` views, new views made for the chat, or something else. The design does not depend on the answer. The allowed objects are kept in one list, so only that list and its descriptions change.
