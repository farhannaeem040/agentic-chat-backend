# Feature 5: Model gateway

**Nodes:** Model gateway, LLM

## Purpose
One place every model call goes through. It picks the model, handles failures and records usage. The Planner and the Executor use it.

## Input and output
* In: a purpose (`planner`, `executor`, `small`), a prompt, optional output limits
* Out: the model's text, plus the tokens used

## Rules
* MDL-1: The provider comes from `LLM_PROVIDER` (`openai`, `anthropic`, `ollama`, `fake`). Models are listed in `backend/config/models.yaml`, a `main` and a `small` model per provider.
* MDL-2: Only `app/llm/` imports a provider package. A unit test checks this.
* MDL-3: The `fake` provider returns scripted answers, so tests are free and repeatable.
* MDL-4: A call has a 60 second timeout. A failure before the first text is retried once, then goes to the fallback model if one is set.
* MDL-5: Caching of identical calls is available but off by default (a setting).
* MDL-6: Every call returns its token counts. Feature 15 stores them.
* MDL-7: The model only proposes. Nothing in this module decides permissions.

## Example
`call_model(purpose="planner", prompt=...)` with `LLM_PROVIDER=fake` returns the next scripted answer.

## Tests
Switching `LLM_PROVIDER` changes the provider with no code change. Retry, then fallback. A missing key stops the app at startup with a clear message that names the key and never shows its value.
