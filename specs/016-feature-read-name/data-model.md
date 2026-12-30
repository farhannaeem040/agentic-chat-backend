# Data Model: Read name, role and language

No database table is added or changed by this feature (spec Key Entities; Technical Context
Storage: N/A). The two shapes below are both plain in-process Python objects, living only for the
duration of one token read or one request's handling.

## `TokenResult` (`backend/app/gateway/token.py`)

The caller's identity, learned only from a verified, complete token. Existed before this feature
with two fields; gains two more.

| Field | Type | Existed before this feature? | Example | Always comes from |
|---|---|---|---|---|
| `user_id` | `str` | yes (feature 2a) | `"cus_8812"` | the token's `sub` claim |
| `role` | `str` | yes (feature 2a) | `"customer"` | the token's `role` claim |
| `user_name` | `str` | **no — new** | `"Sara Khan"` | the token's `name` claim |
| `language` | `str` | **no — new** | `"ar"` | the token's `language` claim, or `"en"` when that claim is absent |

Field order in the table above matches the actual dataclass: the two existing fields keep their
position, and the two new fields are appended after them (`user_id`, `role`, `user_name`,
`language`) — not grouped by meaning (identity/role/preference), so this table stays a direct
reference for the real source, not just a conceptual grouping.

**Validation rules** (all enforced inside `read_token()`, before a `TokenResult` is ever
constructed):

- `user_id`, `user_name`, `role` must each be a non-empty string. A token where any one of them is
  missing, empty, or not text at all is refused (FR-003; the first two were already enforced by
  feature 2a, `user_name`'s check is new).
- `language`, when the token's `language` claim is present, must be exactly `"en"` or exactly
  `"ar"`. When the claim is absent, `language` becomes `"en"`. Any other present value — different
  casing, another language, a non-string value — is refused (FR-004).
- `TokenResult` is only ever constructed once every rule above, plus every rule feature 2a already
  enforced (genuine HS256 signature, not expired, has an `exp` claim at all), has passed.

**Lifecycle**: Built once, by `read_token()`, from one verified token. Never mutated. Passed whole,
unchanged, through `get_current_caller()` and `enforce_rate_limit()` (research.md Decision 3) to
the chat route, which reads its four fields to call `run_chat()`.

## `AgentState` (`backend/app/agent/state.py`)

The shape carried through one turn's graph run. Existed before this feature with nine fields;
gains three more, all holding a copy of what `TokenResult` already established for this turn.

| Field | Type | Existed before this feature? | Default | Example |
|---|---|---|---|---|
| `user_id` | `str` | yes | `""` | `"cus_8812"` |
| `user_name` | `str` | **no — new** | `""` | `"Sara Khan"` |
| `role` | `str` | **no — new** | `""` | `"customer"` |
| `language` | `str` | **no — new** | `"en"` | `"ar"` |
| `message` | `str` | yes | `""` | `"hello"` |
| `context` | `dict` | yes | `{}` (own instance per state, via `default_factory`) | — |
| `plan` | `list[dict]` | yes | `[]` (own instance per state) | — |
| `step_index` | `int` | yes | `0` | — |
| `results` | `list[dict]` | yes | `[]` (own instance per state) | — |
| `replan_count` | `int` | yes | `0` | — |
| `status` | `str` | yes | `"new"` | `"new"` |
| `answer` | `str` | yes | `""` | `"Not built yet"` |

**Validation rules**: None of its own — `AgentState` is a plain dataclass with plain defaults, the
same as today; every value placed into `user_name`, `role` and `language` has already been
validated once, inside `read_token()`, before `run_chat()` ever builds an `AgentState`.

**Lifecycle**: Built once per turn, by `run_chat()`, from the verified caller's `TokenResult`
fields plus the request's own `message`. No graph node reads `user_name`, `role` or `language` yet
(FR-008) — they only need to arrive, for a later feature to use.
