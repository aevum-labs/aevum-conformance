# Root conftest.py — ensures pytest adds repo root to sys.path.
# Required so that test files can import from anti/ and conformance/.
# Works alongside pythonpath=["."] in pyproject.toml for belt-and-suspenders.
