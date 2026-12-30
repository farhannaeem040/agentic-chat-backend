# Workflow: feature 4b, Sign tokens with RS256 (docs/nodes/02-gateway.md, GW-1). main.py calls
# setup_keys() once at startup. In local and test it makes a new throwaway key pair, and in local it
# also saves the private key to a file, so scripts/make_token.py can make a test token. In prod it
# loads the login service's public key from JWT_PUBLIC_KEY, or stops the app. read_token() then gets the key from current_keys().
# Returns: setup_keys() returns nothing (it stores the keys in this module). current_keys() returns
#          the stored TokenKeys.
# Sample input: setup_keys(Settings(app_env="test"))
# Sample output: current_keys() == TokenKeys(public_key=<RSA key>, private_key=<RSA key>)
from dataclasses import dataclass  # dataclass = the plain, typed shape TokenKeys uses
from pathlib import Path  # Path = builds the key file's location

from cryptography.hazmat.primitives import serialization  # serialization = reads and writes keys as PEM text
from cryptography.hazmat.primitives.asymmetric import rsa  # rsa = makes the key pair, and its key types

from app.core.config import Settings  # Settings = holds app_env, e.g. "local"
from app.core.logging import log_key_file_not_saved  # log_key_file_not_saved = the one warning this file writes

KEY_SIZE_BITS = 2048  # KEY_SIZE_BITS = 2048, the smallest RSA key RS256 allows

# KEY_FILE = e.g. "D:/agentic-chat-backend/backend/.local/jwt_private_key.pem"; ignored by git and Docker.
# scripts/make_token.py has the same path, and a test checks that the two are equal.
KEY_FILE = Path(__file__).resolve().parents[2] / ".local" / "jwt_private_key.pem"

# BAD_PUBLIC_KEY = the one error text for every bad key; it never shows the value itself
BAD_PUBLIC_KEY = "JWT_PUBLIC_KEY must be an RSA public key in PEM format, at least 2048 bits"


@dataclass
class TokenKeys:  # TokenKeys = the keys this app is using right now
    public_key: rsa.RSAPublicKey  # public_key = checks every login token; it cannot make one
    private_key: rsa.RSAPrivateKey | None  # private_key = the throwaway key in local and test; None in prod


_keys: TokenKeys | None = None  # _keys = None until setup_keys() has run


def _load_public_key(key_text: str) -> rsa.RSAPublicKey:
    # key_text = e.g. "-----BEGIN PUBLIC KEY-----\nMIIB..."; on one line it holds the two characters \ and n
    pem_text = key_text.replace("\\n", "\n")  # pem_text = the same key with real line breaks
    try:
        public_key = serialization.load_pem_public_key(pem_text.encode())  # also refuses a private key
    except Exception:  # any reason at all means the key is unusable
        raise RuntimeError(BAD_PUBLIC_KEY) from None  # from None: hides the library's own error text

    if not isinstance(public_key, rsa.RSAPublicKey):  # e.g. an elliptic curve key, which RS256 cannot use
        raise RuntimeError(BAD_PUBLIC_KEY)

    if public_key.key_size < KEY_SIZE_BITS:  # key_size = e.g. 1024, too small to be safe
        raise RuntimeError(BAD_PUBLIC_KEY)

    return public_key


def _save_private_key(private_key: rsa.RSAPrivateKey, key_file: Path) -> None:
    # key_file = e.g. KEY_FILE, or a temporary path in a test
    key_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,  # encoding = PEM, the text form
        format=serialization.PrivateFormat.PKCS8,  # format = PKCS8, "-----BEGIN PRIVATE KEY-----"
        encryption_algorithm=serialization.NoEncryption(),  # no password: a throwaway key, for local runs only
    )  # key_bytes = e.g. b"-----BEGIN PRIVATE KEY-----..."
    try:
        key_file.parent.mkdir(parents=True, exist_ok=True)  # makes the folder, e.g. "backend/.local"
        key_file.write_bytes(key_bytes)  # replaces the key from the last start
    except OSError as error:  # error = e.g. PermissionError; only the script needs this file, so carry on
        log_key_file_not_saved(type(error).__name__)  # logs only the class name, e.g. "PermissionError"


def setup_keys(settings: Settings, key_file: Path = KEY_FILE) -> None:
    # settings = e.g. Settings(app_env="local"); key_file = where local saves its private key
    global _keys  # global = this function sets the module's own variable, not a local one

    if settings.app_env == "prod":  # prod never makes its own pair; it would refuse every real token
        _keys = TokenKeys(public_key=_load_public_key(settings.jwt_public_key), private_key=None)
        return

    private_key = rsa.generate_private_key(
        public_exponent=65537,  # public_exponent = 65537, the standard value for RSA
        key_size=KEY_SIZE_BITS,  # key_size = 2048
    )  # private_key = a new key at every start, so tokens from an earlier start stop working
    _keys = TokenKeys(public_key=private_key.public_key(), private_key=private_key)

    if settings.app_env == "local":  # test keeps its key in memory only
        _save_private_key(private_key, key_file)


def current_keys() -> TokenKeys:
    if _keys is None:  # only possible if the app was not started through main.py
        raise RuntimeError("setup_keys() must run before a token is checked")
    return _keys  # e.g. TokenKeys(public_key=<RSA key>, private_key=None) in prod
