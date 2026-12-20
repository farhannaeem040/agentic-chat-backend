# Data Model: Migrations and first tables

All three entities are defined once, in `backend/app/db/models.py`, as SQLAlchemy 2.0 `DeclarativeBase` mapped classes sharing one `Base`. No code in this feature reads or writes rows — this only defines the shape tables will have.

## Thread

Represents one conversation.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | No | `uuid.uuid4()`, set in Python | Primary key |
| `user_id` | text | No | — | The user this thread belongs to; no foreign key yet (login/users arrives in a later feature) |
| `created_at` | timestamp with time zone | No | current UTC time, set in Python | |

**Relationships**: One thread has many messages and many runs. Deleting a thread deletes its messages and runs (`ondelete="CASCADE"` on their foreign keys).

## Message

Represents one message inside a thread.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | No | `uuid.uuid4()`, set in Python | Primary key |
| `thread_id` | UUID | No | — | Foreign key to `threads.id`, `ondelete="CASCADE"` |
| `role` | text | No | — | e.g. `"user"` or `"assistant"`; stored as plain text, no enum constraint in this feature |
| `content` | text | No | — | The message's text |
| `created_at` | timestamp with time zone | No | current UTC time, set in Python | |

**Relationships**: Belongs to exactly one thread.

## Run

Represents one attempt by the app to handle a message inside a thread.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | No | `uuid.uuid4()`, set in Python | Primary key |
| `thread_id` | UUID | No | — | Foreign key to `threads.id`, `ondelete="CASCADE"` |
| `status` | text | No | — | e.g. `"running"`, `"done"`, `"failed"`; stored as plain text, no enum constraint in this feature |
| `created_at` | timestamp with time zone | No | current UTC time, set in Python | |
| `finished_at` | timestamp with time zone | **Yes** | none | The only optional column across all three tables (FR-015); unset while a run is still in progress |

**Relationships**: Belongs to exactly one thread.

## Validation rules carried from the spec

- FR-009 / FR-010: every `id` is a Python-generated UUID (`uuid.uuid4`), every timestamp is timezone-aware UTC, generated in Python — never a database-side default.
- FR-015: every column is `NOT NULL` except `runs.finished_at`; deleting a thread cascades to delete its messages and runs.
- FR-011: all three classes live in the one file `backend/app/db/models.py`.

## Out of scope for this feature

- No `users` table or foreign key from `threads.user_id` to it (login arrives later).
- No indexes beyond what the primary keys and foreign keys already require.
- No enum type or check constraint on `role` or `status` — plain text, as the spec's examples describe them.
- No application code that inserts, reads or updates rows in these tables (FR-014).
