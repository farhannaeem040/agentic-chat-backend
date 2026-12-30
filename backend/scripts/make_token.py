# Workflow: a developer tool, not part of the app. It makes one login token for calling the chat route
# by hand. Start the app with APP_ENV=local first: at every start the app saves a new throwaway
# private key to .local/jwt_private_key.pem, and this script signs the token with that key. After the
# app restarts, run this script again.
# Returns: prints only the token, exit code 0. With no key file, prints a message and exits with 1.
# Sample input: uv run python scripts/make_token.py --language ar
# Sample output: eyJhbGciOiJSUzI1NiIs...
import argparse  # argparse = reads options such as --role from the command line
import datetime  # datetime = builds the token's expiry time
import sys  # sys = sys.stderr for the message, sys.exit for the exit code
from pathlib import Path  # Path = finds the key file next to this script's own folder

import jwt  # jwt = PyJWT; signs the token

# KEY_FILE = e.g. "D:/agentic-chat-backend/backend/.local/jwt_private_key.pem"; the same path as
# KEY_FILE in app/gateway/keys.py. A test checks that the two are equal.
KEY_FILE = Path(__file__).resolve().parents[1] / ".local" / "jwt_private_key.pem"

TOKEN_MINUTES = 60  # TOKEN_MINUTES = how long the token lasts


def main(arguments: list[str]) -> int:
    # arguments = e.g. ["--role", "admin"], or [] to use every default
    parser = argparse.ArgumentParser(description="Make a login token for the app running with APP_ENV=local.")
    parser.add_argument("--user-id", default="cus_8812", help="default: cus_8812")
    parser.add_argument("--name", default="Sara Khan", help="default: Sara Khan")
    parser.add_argument("--role", default="customer", help="default: customer")
    parser.add_argument("--language", default=None, help="en or ar; left out by default, so the app uses en")
    options = parser.parse_args(arguments)  # options = e.g. options.user_id == "cus_8812"

    if not KEY_FILE.exists():  # the app has never run with APP_ENV=local on this machine
        print("No key file found. Start the app with APP_ENV=local first.", file=sys.stderr)
        return 1  # 1 = failed, and no token was made

    expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=TOKEN_MINUTES)
    claims = {
        "sub": options.user_id,  # sub = e.g. "cus_8812"
        "name": options.name,  # name = e.g. "Sara Khan"
        "role": options.role,  # role = e.g. "customer"
        "exp": expires_at,  # exp = 60 minutes from now
    }
    if options.language is not None:  # only add the claim when a language was given
        claims["language"] = options.language  # language = e.g. "ar"

    print(jwt.encode(claims, KEY_FILE.read_text(), algorithm="RS256"))  # e.g. "eyJhbGciOiJSUzI1NiIs..."
    return 0  # 0 = success


if __name__ == "__main__":  # true only when run as a script, not when a test imports it
    sys.exit(main(sys.argv[1:]))  # sys.argv[1:] = the options typed after the script's name
