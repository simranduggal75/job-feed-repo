# Empty on purpose: a root conftest.py makes pytest put the repo root on sys.path,
# so `pytest -q` (not only `python -m pytest`) can import jobfeed and server.
