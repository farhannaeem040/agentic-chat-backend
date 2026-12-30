# Workflow: proves feature 4b's setup_keys() offline, for each environment. Every test that calls
# setup_keys() uses the keep_shared_keys fixture, so the key pair the other tests rely on comes back
# afterward. Every key file is written to a temporary folder, never to the real backend/.local/.
# Returns: nothing; pytest reports pass/fail.
# Sample input: setup_keys(Settings(APP_ENV="prod", JWT_PUBLIC_KEY="abc"))
# Sample output: a raised RuntimeError naming JWT_PUBLIC_KEY
import datetime  # datetime = builds a token's "exp" claim
import os  # os = copies this process's environment for the two real start tests
import subprocess  # subprocess = starts the app's own startup code in a separate process
import sys  # sys = sys.executable, the Python that runs these tests
from pathlib import Path  # Path = the type of tmp_path and KEY_FILE

import jwt  # jwt = PyJWT; signs the tokens below
import pytest  # pytest = fixtures and pytest.raises()
from cryptography.hazmat.primitives import serialization  # serialization = turns keys into PEM text
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa  # these three make the good and bad keys

from app.core.config import Settings  # Settings = built by hand below, once per environment
from app.gateway import keys  # keys = the module under test
from app.gateway.token import TokenRejected, read_token  # read_token = proves which key is in use

BACKEND_DIR = Path(__file__).resolve().parent.parent  # BACKEND_DIR = e.g. "D:/agentic-chat-backend/backend"


@pytest.fixture
def keep_shared_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    # sets _keys to its own value, so pytest puts that value back when the test ends
    monkeypatch.setattr(keys, "_keys", keys.current_keys())


def _settings(app_env: str, public_key: str = "") -> Settings:
    # app_env = e.g. "prod"; public_key = e.g. "-----BEGIN PUBLIC KEY-----..."
    return Settings(_env_file=None, APP_ENV=app_env, JWT_PUBLIC_KEY=public_key)


def _new_private_key(size: int = 2048) -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=size)  # size = e.g. 2048 or 1024


def _private_text(private_key: rsa.RSAPrivateKey) -> str:
    # returns e.g. "-----BEGIN PRIVATE KEY-----\n..."
    return private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()


def _public_text(private_key: rsa.RSAPrivateKey | ec.EllipticCurvePrivateKey | ed25519.Ed25519PrivateKey) -> str:
    # returns the matching public key, e.g. "-----BEGIN PUBLIC KEY-----\n..."
    return private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode()


def _token(private_key: rsa.RSAPrivateKey) -> str:
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)  # exp = 5 minutes from now
    claims = {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": exp}  # claims = complete and valid
    return jwt.encode(claims, private_key, algorithm="RS256")


# --- User Story 2: prod uses JWT_PUBLIC_KEY, or stops at startup ---


@pytest.mark.parametrize("kind", ["empty", "other text", "private key", "elliptic curve key", "ed25519 key", "small key"])
def test_prod_refuses_an_unusable_key(keep_shared_keys: None, kind: str) -> None:
    values = {  # values = one unusable JWT_PUBLIC_KEY for each kind
        "empty": "",
        "other text": "distinctive-not-a-key-text",
        "private key": _private_text(_new_private_key()),
        "elliptic curve key": _public_text(ec.generate_private_key(ec.SECP256R1())),
        "ed25519 key": _public_text(ed25519.Ed25519PrivateKey.generate()),  # has no size, so only the type check can refuse it
        "small key": _public_text(_new_private_key(size=1024)),
    }
    with pytest.raises(RuntimeError) as excinfo:
        keys.setup_keys(_settings("prod", values[kind]))
    # the exact fixed message, so the value is never in it (FR-006, FR-015)
    assert str(excinfo.value) == "JWT_PUBLIC_KEY must be an RSA public key in PEM format, at least 2048 bits"


@pytest.mark.parametrize("on_one_line", [False, True])
def test_prod_accepts_tokens_for_a_good_key(keep_shared_keys: None, on_one_line: bool) -> None:
    login_service_key = _new_private_key()  # login_service_key = the private key this app never sees
    public_text = _public_text(login_service_key)
    if on_one_line:
        public_text = public_text.replace("\n", "\\n")  # the two characters \ and n, as a server setting has them
    keys.setup_keys(_settings("prod", public_text))
    assert read_token(_token(login_service_key)).user_id == "cus_8812"  # the matching token is accepted
    assert keys.current_keys().private_key is None  # prod holds no private key (FR-007)


def _start_app_in_prod(public_key: str, log_dir: Path) -> subprocess.CompletedProcess:
    # runs the app's real startup code in its own process, without a web server
    env = dict(os.environ)  # env = this process's fake settings from conftest.py
    env["APP_ENV"] = "prod"
    env["JWT_PUBLIC_KEY"] = public_key
    env["LOG_DIR"] = str(log_dir)
    return subprocess.run(
        [sys.executable, "-c", "import app.main"], cwd=BACKEND_DIR, env=env, capture_output=True, text=True, timeout=60
    )


def test_real_prod_start_without_a_key_stops(tmp_path: Path) -> None:
    result = _start_app_in_prod("", tmp_path)
    assert result.returncode != 0  # the app stopped (SC-003)
    assert "JWT_PUBLIC_KEY must be" in result.stderr  # ...and named the setting


def _file_state(path: Path) -> tuple[int, int] | None:
    if not path.exists():
        return None  # None = there is no key file on this machine
    info = path.stat()
    return info.st_mtime_ns, info.st_size  # changes if the file is written again


def test_real_prod_start_with_a_good_key_works(tmp_path: Path) -> None:
    before = _file_state(BACKEND_DIR / ".local" / "jwt_private_key.pem")
    result = _start_app_in_prod(_public_text(_new_private_key()), tmp_path)
    assert result.returncode == 0, result.stderr  # the app started
    assert _file_state(BACKEND_DIR / ".local" / "jwt_private_key.pem") == before  # no key file written (FR-007)


# --- local and test: a new pair at every start ---


def test_public_key_setting_is_ignored_in_test(keep_shared_keys: None) -> None:
    other_key = _new_private_key()  # other_key = matches JWT_PUBLIC_KEY, which test must ignore
    keys.setup_keys(_settings("test", _public_text(other_key)))
    with pytest.raises(TokenRejected):
        read_token(_token(other_key))  # refused, because the setting was ignored (FR-008)
    assert read_token(_token(keys.current_keys().private_key)).user_id == "cus_8812"  # the made pair works


def test_every_start_makes_a_new_pair(keep_shared_keys: None) -> None:
    keys.setup_keys(_settings("test"))
    first_key = keys.current_keys().private_key  # first_key = the pair from the first start
    keys.setup_keys(_settings("test"))
    with pytest.raises(TokenRejected):
        read_token(_token(first_key))  # a token from before the restart is refused


# --- User Story 3: local saves its private key for the script ---


def test_local_saves_the_current_private_key(keep_shared_keys: None, tmp_path: Path) -> None:
    key_file = tmp_path / "new-folder" / "key.pem"  # the folder does not exist yet, so it must be made
    keys.setup_keys(_settings("local"), key_file)
    first_text = key_file.read_text()  # first_text = the key from the first start
    assert first_text == _private_text(keys.current_keys().private_key)  # the file is the key in use (FR-009)

    keys.setup_keys(_settings("local"), key_file)  # a second start
    assert key_file.read_text() != first_text  # the old key was replaced
    assert key_file.read_text() == _private_text(keys.current_keys().private_key)


def test_test_and_prod_write_no_key_file(keep_shared_keys: None, tmp_path: Path) -> None:
    key_file = tmp_path / "key.pem"
    keys.setup_keys(_settings("test"), key_file)
    keys.setup_keys(_settings("prod", _public_text(_new_private_key())), key_file)
    assert not key_file.exists()  # neither environment wrote it (FR-007, FR-009)


def test_key_file_that_cannot_be_written_only_warns(
    keep_shared_keys: None, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    blocker = tmp_path / "blocker"  # blocker = a file where a folder is needed, so writing must fail
    blocker.write_text("x")
    keys.setup_keys(_settings("local"), blocker / "key.pem")  # must not raise (FR-010)

    private_key = keys.current_keys().private_key
    assert read_token(_token(private_key)).user_id == "cus_8812"  # the app still checks tokens
    warnings = []  # warnings = every WARNING line written during this test
    for record in caplog.records:
        if record.levelname == "WARNING":
            warnings.append(record.getMessage())
    assert len(warnings) == 1  # one plain warning
    assert warnings[0].startswith("local key file not saved: ")
    for line in _private_text(private_key).splitlines():
        assert line not in caplog.text  # no part of the key is logged (FR-015)
