# Feature 5: Context builder

**Node:** Context builder

## Purpose
Collect what the model needs and nothing more: the system prompt, the tools this user may use, a description of the data this user may read, recent history, and documents.

## Input and output
* In: `user_id`, role, the cleaned message
* Out: `context` with `system`, `tools`, `data`, `history`, `documents`

## Rules
* CTX-1: Show only the tools this role may use. This is the first layer of permission.
* CTX-2: History is the last 10 messages of this user's thread. Another user's messages are never read.
* CTX-3: If the context is too long for the model, drop the oldest history first.
* CTX-4: Documents come from the Search index with permissions. Until feature 17 the list is empty.
* CTX-5: No model call in this node.
* CTX-7: `data` describes only what this role may read, and gives the last loaded dates (SQL-4 to SQL-6 in `17-query-data.md`).
* CTX-6: Until feature 10 the tool list is a small fixed list in a stub.

## Example
```json
{
  "system": "You answer questions about ATMs. Be short and clear. Use only the data you are given.",
  "tools": ["query_data"],
  "data": "VW_UT02_ATM_MTH: one row per ATM installation and month. TOT_TSACTN_CNT = attempts ... Transactions are loaded to 2026-07-31.",
  "history": ["User: hi", "Assistant: how can I help?"],
  "documents": []
}
```

## Tests
The `admin` role gets `query_data`. A role with no tools gets an empty list. History is cut to 10. Another user's thread is never loaded.

## Slices
* 5a: Role and fixed context. The role comes from the token (feature 2b kept it for this). CTX-1, CTX-5, CTX-6, and an empty documents list (CTX-4). No database.
* 5b: Threads and saved messages. A `thread_id` in the request (optional), thread ownership check, saving the user message and the reply, and returning the thread id. This needs the layer rule for `db` to change: today no file outside `db/` may import it, but `services` must call it. Decide in the 5b spec (see below).
* 5c: History in the context. CTX-2 and CTX-3. The last 10 messages of this thread, oldest dropped first when too long (a simple character budget, no tokenizer).
* 5d: Data description. CTX-7. It needs the decision on how the data for the chat is built (decision 0008).

## Note for 5b: the db layer rule
* The layer rule test (feature 1e) forbids every import of `db` from outside `db/`. The intent in CLAUDE.md was "only `db/` runs SQL". So in 5b, allow `services` to import `db` (functions only, no SQL elsewhere), keep `api` forbidden, and fix the known exception `api/ready.py` by moving it behind a service.
* Messages are stored as received (no masking, see feature 3).
