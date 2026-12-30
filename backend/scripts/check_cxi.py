# Workflow: a developer tool, not part of the app. For one role it signs in to both CXI databases with
# that role's read only login and runs SELECT 1 in each. Fill in the role's setting in backend/.env first,
# e.g. ADMIN_DB_URL. Run it from the backend folder, with -m, so Python finds the app folder.
# Returns: prints one line for each database. Exit code 0 when both answered, 1 in every other case.
# Sample input: uv run python -m scripts.check_cxi admin
# Sample output: CXI_PDM: answered
#                CXI_SEM: answered
import argparse  # argparse = reads the role from the command line
import sys  # sys = sys.argv for the role, sys.exit for the exit code

from app.db.cxi import CxiConnectionError, check_cxi_databases  # the only code that connects to CXI

# HINT = printed after a failure; fixed text, so it never holds the server, login or password
HINT = (
    "Check that SQL Server is running, that the login and password are right (special characters in the "
    "password are written as codes), and that the login may open the database."
)


def main(arguments: list[str]) -> int:
    # arguments = e.g. ["admin"]
    parser = argparse.ArgumentParser(description="Check that one role can open both CXI databases.")
    parser.add_argument("role", help="for example admin, which uses ADMIN_DB_URL")
    options = parser.parse_args(arguments)  # options = e.g. options.role == "admin"

    try:
        results = check_cxi_databases(options.role)  # results = one DatabaseCheck for each database
    except CxiConnectionError as error:  # error = e.g. "MONITOR_DB_URL is not set."
        print(error)  # always safe to show
        return 1  # 1 = failed, and nothing connected

    all_answered = True  # all_answered = becomes False when one database fails
    for result in results:  # result = e.g. DatabaseCheck(database="CXI_PDM", answered=True)
        if result.answered:
            print(result.database + ": answered")  # e.g. "CXI_PDM: answered"
        else:
            print(result.database + ": could not be reached")  # e.g. "CXI_PDM: could not be reached"
            all_answered = False

    if not all_answered:
        print(HINT)
        return 1  # 1 = failed
    return 0  # 0 = both answered


if __name__ == "__main__":  # true only when run as a script, not when a test imports it
    sys.exit(main(sys.argv[1:]))  # sys.argv[1:] = what was typed after the script's name
