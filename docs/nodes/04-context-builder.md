# Feature 4: Context builder

**Node:** Context builder

## Purpose
Collect what the model needs and nothing more: the system prompt, the tools this user may use, recent history, and documents.

## Input and output
* In: `user_id`, role, the cleaned message
* Out: `context` with `system`, `tools`, `history`, `documents`

## Rules
* CTX-1: Show only the tools this role may use. This is the first layer of permission.
* CTX-2: History is the last 10 messages of this user's thread. Another user's messages are never read.
* CTX-3: If the context is too long for the model, drop the oldest history first.
* CTX-4: Documents come from the Search index with permissions. Until feature 16 the list is empty.
* CTX-5: No model call in this node.
* CTX-6: Until feature 9 the tool list is a small fixed list in a stub.

## Example
```json
{
  "system": "You are a billing support assistant. Be short and polite.",
  "tools": ["get_payment_attempts", "propose_refund"],
  "history": ["User: hi", "Assistant: how can I help?"],
  "documents": []
}
```

## Tests
Customer role gets the billing tools. A role with no tools gets an empty list. History is cut to 10. Another user's thread is never loaded.
