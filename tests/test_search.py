"""Extra tests for the backend track. tests/test_feed.py is untouched."""
from jobfeed.feed import canonical_url, dedupe, fresher_feed, load, search
from server import route

JOBS = load()


def test_planted_duplicates_are_removed_but_different_posts_are_kept():
    # J301-J325 repeat earlier posts with ?utm_source=feed (some with the title in CAPS)
    assert len(dedupe(JOBS)) == 300
    # same company + title + city but a different URL and experience = a different post
    a = {"company": "Kite Finance", "title": "Graphic Designer Intern", "city": "New Delhi", "url": "https://x/5"}
    b = {"company": "Kite Finance", "title": "Graphic Designer Intern", "city": "Delhi", "url": "https://x/24"}
    assert len(dedupe([a, b])) == 2


def test_canonical_url_keeps_real_params():
    assert canonical_url("https://x/1?utm_source=feed&utm_medium=x") == "https://x/1"
    assert canonical_url("https://x/1?id=7&utm_source=feed") == "https://x/1?id=7"


def test_fresher_feed_has_no_experienced_posts():
    feed = fresher_feed(JOBS)
    assert feed and all(j["experience"] not in ("2+ years", "3-5 years", "5+ years") for j in feed)


def test_search_city_alias_and_query_are_case_insensitive():
    res = search(JOBS, city="bangalore", role_contains="ANALYST")
    assert res and all(j["city"] == "Bengaluru" and "analyst" in j["title"].lower() for j in res)


def test_search_is_newest_first():
    dates = [j["posted_on"] for j in search(JOBS)]
    assert dates == sorted(dates, reverse=True)


def test_search_fresher_only_false_includes_experienced():
    assert len(search(JOBS, fresher_only=False)) == 300 > len(search(JOBS))


def test_search_no_match_returns_empty_list():
    assert search(JOBS, city="Atlantis") == []


def test_endpoint_route():
    status, body = route("/jobs?city=Pune&q=analyst")
    assert status == 200 and body == search(JOBS, city="Pune", role_contains="analyst")
    assert route("/nope")[0] == 404


def test_root_shows_usage():
    status, body = route("/")
    assert status == 200 and body["example"] == "/jobs?city=Pune&q=analyst"


def test_wsgi_app_matches_route():
    import json
    from server import app
    seen = {}
    environ = {"PATH_INFO": "/jobs", "QUERY_STRING": "city=Pune&q=analyst", "REQUEST_METHOD": "GET"}
    body = b"".join(app(environ, lambda status, headers: seen.update(status=status)))
    assert seen["status"] == "200 OK"
    assert json.loads(body) == search(JOBS, city="Pune", role_contains="analyst")
