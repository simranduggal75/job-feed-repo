"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, os, re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

# data/jobs.json next to this package, so load() works from any working directory.
DEFAULT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.json")

# Query params that only track where a click came from; they do not make a different post.
TRACKING_PARAMS = {"gclid", "fbclid"}


def load(path=DEFAULT_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _clean(text):
    """Trim and collapse inner spaces: '  New   Delhi ' -> 'New Delhi'."""
    return " ".join((text or "").split())


def normalize_city(city):
    c = _clean(city)
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1


def canonical_url(url):
    """Drop tracking params (utm_*, gclid...) and the #fragment so the same post has one URL."""
    parts = urlsplit(_clean(url))
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), urlencode(query), ""))


def _dedupe_key(job):
    return (_clean(job["company"]).lower(), _clean(job["title"]).lower(),
            normalize_city(job["city"]), canonical_url(job.get("url", "")))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city + URL, ignoring case and tracking params).

    The URL is part of the key because the data has many *different* posts that share
    company + title + city (e.g. an intern post and a 5+ years post). The real repeats
    are the same URL with ?utm_source=feed added, sometimes with the title in CAPS.
    The first copy wins.
    """
    seen, out = set(), []
    for j in jobs:
        k = _dedupe_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter the cleaned feed. City matching uses the same aliases ('bangalore' finds Bengaluru);
    role_contains is a case-insensitive substring of the title. Newest first (posted_on is YYYY-MM-DD)."""
    if fresher_only:
        results = fresher_feed(jobs)
    else:
        results = [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)]
    if city and _clean(city):
        want = normalize_city(city)
        results = [j for j in results if j["city"] == want]
    if role_contains and _clean(role_contains):
        q = _clean(role_contains).lower()
        results = [j for j in results if q in _clean(j["title"]).lower()]
    # sort is stable, so posts from the same day keep their file order
    return sorted(results, key=lambda j: j.get("posted_on") or "", reverse=True)
