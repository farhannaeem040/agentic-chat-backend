# Feature 16: Search and memory (later)

**Nodes:** Search index, Ingestion, History, memory and files

## Status
An outline only. Detail it after features 1 to 15 are done.

## Intended behaviour
* Ingestion: parse a file, split it into chunks, create embeddings, store each chunk with an access list.
* Search index: the Context builder searches with the message text. Results are filtered by permission before ranking, so a chunk the user cannot see is never returned.
* History, memory and files: read before the model runs, saved after the reply.

## Rule to keep from day one
* SRCH-1: Permission filtering happens before ranking, never after.
