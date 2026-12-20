"""
Real-data helper for Module 3.

It tries to read LIVE figures from public websites (SBP, Trading Economics,
open.er-api.com). If a site cannot be reached, or its page layout has changed,
it falls back to a SAVED SNAPSHOT of figures taken from official releases and
clearly marks them as "Saved snapshot" with their date and source.
Only the Python standard library is used (no extra installs).
"""
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

CACHE_SECONDS = 3600          # re-use live data for 1 hour
TIMEOUT = 5                   # seconds per website

# ---- Saved snapshot (official figures, checked 11 Dec 2026) -----------------
SNAPSHOT = {
    "policy_rate": {
        "label": "SBP policy rate", "value": 12.0, "unit": "%",
        "as_of": "from 27 Oct 2026", "source": "State Bank of Pakistan",
        "url": "https://www.sbp.org.pk/",
    },
    "inflation": {
        "label": "Inflation (CPI, year on year)", "value": 9.74, "unit": "%",
        "as_of": "Nov 2026", "source": "Pakistan Bureau of Statistics",
        "url": "https://www.pbs.gov.pk/",
    },
    "mtb_12m": {
        "label": "12-month T-bill yield", "value": 12.524, "unit": "%",
        "as_of": "25 Nov 2026", "source": "State Bank of Pakistan",
        "url": "https://www.sbp.org.pk/",
    },
}

# Year-on-year price rises by group, PBS press release, November 2026.
SECTORS = {
    "as_of": "Nov 2026", "source": "Pakistan Bureau of Statistics",
    "url": "https://www.pbs.gov.pk/",
    "items": [
        {"name": "Transport", "value": 19.14},
        {"name": "Housing, water, electricity, gas and fuels", "value": 11.89},
        {"name": "Food and non-alcoholic beverages", "value": 9.55},
    ],
}


def _fetch(url, timeout=TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (student project)"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", "ignore")


def _text(html):
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html)


def _today():
    return datetime.now().strftime("%d %b %Y")


def live_policy_rate():
    text = _text(_fetch("https://www.sbp.org.pk/"))
    m = re.search(r"SBP\s+Policy\s+Rate\s*:?\s*([0-9]{1,2}(?:\.[0-9]+)?)\s*%", text, re.I)
    if not m:
        return None
    value = float(m.group(1))
    if not 0 < value < 60:
        return None
    return {"value": value, "as_of": "checked " + _today()}


def live_inflation():
    text = _text(_fetch("https://tradingeconomics.com/pakistan/inflation-cpi"))
    m = re.search(r"inflation rate in Pakistan[^0-9]{0,60}([0-9]{1,2}(?:\.[0-9]+)?)\s*percent in\s+([A-Za-z]+)",
                  text, re.I)
    if not m:
        return None
    value = float(m.group(1))
    if not 0 <= value < 100:
        return None
    return {"value": value, "as_of": m.group(2) + " (latest release)"}


def live_usd_pkr():
    data = json.loads(_fetch("https://open.er-api.com/v6/latest/USD"))
    rate = float(data["rates"]["PKR"])
    return {"value": round(rate, 2), "as_of": "checked " + _today()}


def _safe(fn):
    try:
        return fn()
    except Exception:
        return None


_cache = {"at": 0.0, "data": None}


def get_market(force=False):
    if not force and _cache["data"] and time.time() - _cache["at"] < CACHE_SECONDS:
        return _cache["data"]

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_rate = pool.submit(_safe, live_policy_rate)
        f_infl = pool.submit(_safe, live_inflation)
        f_fx = pool.submit(_safe, live_usd_pkr)
        rate, infl, fx = f_rate.result(), f_infl.result(), f_fx.result()

    items = {}
    for key, live in (("policy_rate", rate), ("inflation", infl)):
        item = dict(SNAPSHOT[key])
        item["live"] = False
        if live:
            item.update(live)
            item["live"] = True
        items[key] = item

    items["mtb_12m"] = dict(SNAPSHOT["mtb_12m"], live=False)

    if fx:
        items["usd_pkr"] = {
            "label": "US dollar in rupees", "value": fx["value"], "unit": "Rs.",
            "as_of": fx["as_of"], "source": "open.er-api.com",
            "url": "https://open.er-api.com/", "live": True,
        }

    data = {
        "items": items,
        "sectors": SECTORS,
        "live_count": sum(1 for i in items.values() if i["live"]),
        "fetched_at": datetime.now().strftime("%d %b %Y, %H:%M"),
    }
    _cache["at"] = time.time()
    _cache["data"] = data
    return data
