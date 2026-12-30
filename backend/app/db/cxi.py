# Workflow: this module connects to the two CXI databases on SQL Server, which the app only reads. The
# caller gives a role, e.g. "admin". The role's name gives the name of its setting ("ADMIN_DB_URL"), and
# that setting holds the read only login for the role. There is no list of roles here, so a new role
# needs only a login and a setting. What a role can see is decided by the rights of its login in SQL
# Server, not by this code. See docs/nodes/17-query-data.md, SQL-1 to SQL-3.
# Returns: get_cxi_engine() returns an Engine for one database; it connects only when it is used.
#          check_cxi_databases() returns one DatabaseCheck for each database.
# Errors: CxiConnectionError, raised before anything connects. Its text is always safe to show: it never
#         holds the server, login or password.
# Sample input: check_cxi_databases("admin")
# Sample output: [DatabaseCheck(database="CXI_PDM", answered=True), DatabaseCheck(database="CXI_SEM", answered=True)]
import os  # os = os.environ, the real environment variables
import re  # re = checks how a role name is written
from dataclasses import dataclass  # dataclass = the shape of one check result

from dotenv import dotenv_values  # dotenv_values = reads a .env file without changing the environment
from sqlalchemy import URL, Engine, create_engine, make_url, text  # SQLAlchemy = also used for PostgreSQL

# CONNECT_OPTIONS = given to the driver for every connection (specs/018-role-connection/research.md, Decision 2)
CONNECT_OPTIONS = {
    "encryption": "require",  # the driver sends plain text without this
    "tds_version": "7.4",  # fixes the protocol version; without it a silent server takes 13 seconds, not 4
    "login_timeout": 4,  # gives up after 4 seconds
}
CXI_DATABASES = ["CXI_PDM", "CXI_SEM"]  # CXI_DATABASES = detailed data, then the reporting views
ENV_FILE = ".env"  # ENV_FILE = the same file Settings reads, e.g. backend/.env
DRIVER_NAME = "mssql+pymssql"  # DRIVER_NAME = SQL Server through the pymssql driver, the start of every address
ROLE_PATTERN = re.compile(r"[a-z][a-z0-9_]*")  # ROLE_PATTERN = e.g. "admin" or "branch_2", never "Admin"


class CxiConnectionError(Exception):  # raised with a fixed text that is safe to show, e.g. "USER_DB_URL is not set."
    pass


def setting_name_for_role(role: str) -> str:
    # role = e.g. "monitor"
    if ROLE_PATTERN.fullmatch(role) is None:  # fullmatch = the whole text must fit, so "admin\n" is refused too
        raise CxiConnectionError("The role name is not valid.")
    return role.upper() + "_DB_URL"  # e.g. "MONITOR_DB_URL"


def _read_setting(name: str) -> str:
    # name = e.g. "MONITOR_DB_URL"
    if name in os.environ:  # the environment wins over the file, also when its value is empty, as in Settings
        value = os.environ[name]  # value = e.g. "mssql+pymssql://login:password@localhost:1433"
    else:
        file_values = dotenv_values(ENV_FILE, interpolate=False)  # interpolate=False = leave a "$" in a value alone
        value = file_values.get(name)  # value = the same form, or None when the file has no such line
    if not value:  # None or "" = this role has no connection; no other setting is ever tried
        raise CxiConnectionError(name + " is not set.")
    return value


def _read_address(role: str) -> URL:
    # role = e.g. "admin"
    name = setting_name_for_role(role)  # name = e.g. "ADMIN_DB_URL"
    value = _read_setting(name)  # value = e.g. "mssql+pymssql://login:password@localhost:1433"
    not_usable = CxiConnectionError(name + " is not a usable connection address.")  # names only the setting
    try:
        address = make_url(value)  # address = the parts of the value, with codes such as %40 read back as "@"
    except Exception:
        raise not_usable from None  # from None = drops the first error, whose text can repeat the value
    if address.drivername != DRIVER_NAME:
        raise not_usable
    if not address.username or not address.password or not address.host:
        raise not_usable
    if "@" in address.host:  # an uncoded "@" in the password puts part of the password in the host
        raise not_usable
    return address


def get_cxi_engine(role: str, database: str) -> Engine:
    # role = e.g. "admin"; database = e.g. "CXI_SEM"
    # Errors while using the engine come from the driver, and their text can hold the server and login
    # name. A caller must never show or log that text (SQL-3).
    address = _read_address(role).set(database=database)  # one setting reaches both databases
    return create_engine(address, connect_args=CONNECT_OPTIONS)  # no connection is opened yet


@dataclass
class DatabaseCheck:
    database: str  # database = e.g. "CXI_PDM"
    answered: bool  # answered = True when SELECT 1 ran


def _database_answers(engine: Engine) -> bool:
    # engine = the connection to one database
    try:
        with engine.connect() as connection:  # signs in here
            connection.execute(text("SELECT 1"))  # the smallest possible query; it reads no table
        return True
    except Exception:  # e.g. a stopped server, a wrong password, or no right to open this database
        return False  # the error's text is dropped on purpose, because it can hold the server and login name
    finally:
        engine.dispose()  # closes the connection


def check_cxi_databases(role: str) -> list[DatabaseCheck]:
    # role = e.g. "admin"
    results: list[DatabaseCheck] = []  # results = one entry for each database, in the order above
    for database in CXI_DATABASES:  # database = e.g. "CXI_PDM"
        engine = get_cxi_engine(role, database)  # a refused role stops here, before anything connects
        results.append(DatabaseCheck(database=database, answered=_database_answers(engine)))
    return results
