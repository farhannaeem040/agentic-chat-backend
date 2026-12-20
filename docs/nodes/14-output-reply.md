# Feature 14: Output and reply

**Nodes:** Check output (orange), Reply to user

## Purpose
Check the final answer, then send it.

## Rules
* CHK-1: A money run (it used a write tool, or the answer contains an amount) is checked whole before any text is sent. No streaming.
* CHK-2: Normal chat is checked in chunks and streamed.
* CHK-3: The check blocks card numbers, another customer's data, and a promise the system cannot keep. Example: "your refund is complete" while the refund is pending.
* CHK-4: Blocked text is replaced with wording built from the real status (pending, approved, done).
* REPLY-1: The reply is a stream of events: `run_started`, `text_delta`, `pending_approval`, `done`, `error`.
* REPLY-2: The user can cancel. A dropped connection also cancels the run and keeps the partial text.
* REPLY-3: After the reply, both messages are saved to history.

## Endpoint
`POST /api/v1/chat/stream`

## Prompt example for the final reply
```text
You are a billing support assistant. Write the final reply in two or three short sentences.
Use only these facts. Do not say the refund is done.

Facts:
* INV-1043 has two payments of 49.00 (pay_1, pay_2)
* Refund for pay_2 is pending approval by the billing team
* Expected answer within 24 hours
```

## Tests
Blocked "complete" wording, a money answer sent whole, a chat answer streamed in chunks, cancel, and a dropped connection.
