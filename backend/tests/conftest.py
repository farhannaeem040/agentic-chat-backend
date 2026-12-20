# Workflow: pytest loads this file before it imports any test module in this folder. Setting
# APP_ENV here, at module load time (not inside a fixture function), guarantees it is already set
# by the time a test file does `from app.main import app` — an autouse fixture would run too late,
# after that import has already failed.
# Returns: nothing; this file's only job is the side effect of setting one environment variable.
# Sample input: none (runs automatically for every test in this folder and its subfolders).
# Sample output: os.environ["APP_ENV"] == "test" for the whole test session.
import os  # os = used to set APP_ENV/LOG_DIR before any test module imports app.main
import tempfile  # tempfile = creates a fresh temporary folder for LOG_DIR, e.g. "C:\\...\\Temp\\tmpabcdefg"

os.environ["APP_ENV"] = "test"  # APP_ENV = "test", one of the three values Settings accepts
os.environ["LOG_DIR"] = tempfile.mkdtemp()  # LOG_DIR = a fresh temp folder; tests never touch the real logs/ folder
