# job-feed-starter (practice repo for a hiring task)

**Live API:** https://job-feed-repo.vercel.app/jobs?city=Pune&q=analyst

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Run the tests: `pip install pytest && pytest -q`. All tests pass now; see `NOTES.md` for what was fixed.

## API (backend track)
- Local: `python server.py`, then open `http://localhost:8000/jobs?city=Pune&q=analyst`
- Params: `city` (aliases work: `bangalore` -> Bengaluru), `q` (title contains, any case), `fresher_only` (default `true`)
- Returns a JSON list of posts, newest first. No dependencies beyond Python 3.
- Deploy: on Vercel, `server.py` exposes the same logic as a plain WSGI `app` (no framework); `api/jobs.py` + `vercel.json` cover the `/api` route.
