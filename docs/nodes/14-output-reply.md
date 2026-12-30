# Feature 15: Output and reply

**Nodes:** Check output (orange), Reply to user

## Purpose
Check the final answer, then send it.

## Rules
* CHK-1: An answer that uses query results is checked whole before any text is sent. No streaming.
* CHK-2: Normal chat is checked in chunks and streamed.
* CHK-3: The check blocks card numbers, and any figure in the text that is not in the query results (rounding is allowed). Example: the text says 12% and the rows say 9.1.
* CHK-4: Blocked text is replaced with a fixed sentence, and the table is still sent.
* CHK-5: The reply names the period it used. When rows were cut or the data ends early, it says so.
* CHK-6: The reply does not state a cause the data cannot prove. Example: silent hours do not prove that an ATM was broken. This is asked for in the prompt, because code cannot check it fully.
* REPLY-1: The reply is a stream of events: `run_started`, `text_delta`, `chart`, `table`, `pending_approval`, `done`, `error`.
* REPLY-2: The user can cancel. A dropped connection also cancels the run and keeps the partial text.
* REPLY-4: The reply holds `reply` (text), and optionally `chart` and `table`. The format is in `docs/examples/decline_rate_by_region.md`.
* REPLY-5: The model chooses only the chart type (`column`, `bar`, `line` or `donut`), the title and the columns. Code checks that the columns exist and fills in the rows. If the chart is not valid, the table is sent without it.
* REPLY-3: After the reply, both messages are saved to history.

## Slices
* 15a: Check output. CHK-1 and CHK-3 to CHK-6.
* 15b: Chart and table in the reply. REPLY-4 and REPLY-5.
* 15c: Streaming and cancel. CHK-2, REPLY-1 to REPLY-3.

## Endpoint
`POST /api/v1/chat/stream`

## Prompt example for the final reply
```text
You answer questions about ATMs. Write the final reply in two or three short sentences.
Use only these results. Name the period. Do not guess the cause.
Choose a chart if it helps: type, title and column names only.

Question: Which regions had the highest decline rate in July 2026? Show me a chart.
Period: July 2026
Results (REGION_NAME, DeclineRatePct): Eastern 9.1, Central 7.4, Western 6.2
```

## Tests
A wrong figure is blocked, a data answer is sent whole, a chart with a column that does not exist is dropped, a chat answer is streamed in chunks, cancel, and a dropped connection.
