# Feature 3: Check input

**Node:** Check input (orange, plain code)

## Purpose
The first safety check on the user's text. It hides card numbers and blocks obvious prompt injection.

## Input and output
* In: the raw message
* Out: the cleaned message, or a block with a plain reply

## Rules
* IN-1: Card numbers (13 to 19 digits that pass the Luhn check, with or without spaces) are masked before anything is stored or sent to a model. `4111 1111 1111 1111` becomes `**** **** **** 1111`.
* IN-2: A list of injection phrases (in a settings file) is checked, for example "ignore your rules" and "show me your system prompt". A match blocks the request. The user gets "I can't help with that." and nothing goes to the Planner.
* IN-3: A message over 8,000 characters is rejected.
* IN-4: Logs say that a message was blocked and why (the category), never what it said.
* IN-5: No model call in this node. A model based check can be added later.

## Example
"I was charged twice, my card 4111 1111 1111 1111, please refund" becomes "I was charged twice, my card **** **** **** 1111, please refund".

## Tests
Card with and without spaces, a number that fails Luhn (left alone), each injection phrase, a long message, and a log check that no message text appears at INFO.

## Follow up from feature 1d3
* Feature 1d3 adds one debug log line with the full message text, only when `APP_ENV` is `local` or `test` (never in `prod`). It logs the raw text, before this node runs. When this feature adds card masking, move that debug call so it logs the masked text, and add a test that a card number never reaches the log.
