"""SmartBuild price updater.

Daily:   mill rebar prices per city and the USD/IQD market rate (Al Hadeed Online)
Monthly: official construction-material prices and wages per governorate (Iraq's statistics office)

Writes data/prices.json (read by the website) and data/prices.js (same data, for offline use).
If a source fails or looks wrong, the last good prices stay in place and the problem is recorded.
"""
import argparse
import base64
import datetime as dt
import html
import json
import re
import statistics
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import ai
import bulletin
from catalog import (BULLETIN_PAGE, CITIES, CITY_BY_MARKET, MATERIALS, NEAREST_REBAR, REBAR_PAGE, month_from_caption)

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.ihsa.gov.iq/"
HEADERS = {"User-Agent": "SmartBuild-price-updater (+https://github.com/shahanmohammed07/SmartBuild)"}
IRAQ = dt.timezone(dt.timedelta(hours=3))
FRESH_DAYS = 30         # ignore supplier prices older than this
MAX_REBAR_JUMP = 0.25   # a bigger move in a city is held back
MAX_FX_JUMP = 0.15
BULLETINS_PER_RUN = 4


class Rejected(Exception):
    """The source answered, but the content did not pass the checks."""


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=90) as response:
        return response.read()


# ---------- daily: rebar and exchange rate ----------

class _Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.text = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tbody" and "data-row" in a:
            self.rows.append(a)

    def handle_data(self, data):
        self.text.append(data)


def parse_rebar(page: str) -> tuple[list, int]:
    parser = _Rows()
    parser.feed(page)
    text = " ".join(" ".join(parser.text).split())
    rate = re.search(r"\$1\s*=\s*([\d,]+)\s*IQD", text)
    if not rate or not 1000 <= int(rate[1].replace(",", "")) <= 3000:
        raise Rejected("The USD/IQD rate was not found on the supplier page")
    offers = []
    for a in parser.rows:
        try:
            price = float(a.get("data-price") or 0)
            dt.date.fromisoformat(a.get("data-date") or "")
        except ValueError:
            continue
        if price > 0 and a.get("data-cur") in ("USD", "IQD"):
            offers.append({"supplier": a.get("data-fname", ""), "city": a.get("data-fcity", ""),
                           "price": int(price), "currency": a["data-cur"], "date": a["data-date"]})
    if len(offers) < 5 and ai.available():
        offers = ai.read_rebar(html.unescape(text))
    if len(offers) < 5:
        raise Rejected("Fewer than 5 supplier prices could be read")
    return offers, int(rate[1].replace(",", ""))


def update_rebar(data: dict, page: str, today: dt.date) -> str:
    offers, rate = parse_rebar(page)
    held = []
    old_rate = (data.get("fx") or {}).get("usdIqd")
    if old_rate and abs(rate / old_rate - 1) > MAX_FX_JUMP:
        raise Rejected(f"USD/IQD moved from {old_rate:,} to {rate:,}; held for review")
    fresh = []
    for offer in offers:
        age = (today - dt.date.fromisoformat(offer["date"])).days
        offer["iqd"] = round(offer["price"] * (rate if offer["currency"] == "USD" else 1))
        offer["cityId"] = CITY_BY_MARKET.get(offer["city"].lower())
        if -1 <= age <= FRESH_DAYS:
            fresh.append(offer)
    if len(fresh) < 5:
        raise Rejected("Fewer than 5 recent supplier prices")
    typical = statistics.median(o["iqd"] for o in fresh)
    for offer in fresh:
        offer["outlier"] = abs(offer["iqd"] / typical - 1) > 0.25
    old = (data.get("rebar") or {}).get("cities", {})
    cities = {}
    for cid in CITIES:
        used = [o for o in fresh if o["cityId"] == cid and not o["outlier"]]
        if not used:
            continue
        entry = {"amount": round(statistics.median(o["iqd"] for o in used) / 500) * 500,
                 "date": max(o["date"] for o in used), "suppliers": len(used)}
        before = old.get(cid)
        if before and (today - dt.date.fromisoformat(before["date"])).days <= FRESH_DAYS \
                and abs(entry["amount"] / before["amount"] - 1) > MAX_REBAR_JUMP:
            held.append(CITIES[cid][0])
            entry = before
        cities[cid] = entry
    data["fx"] = {"usdIqd": rate, "date": today.isoformat(), "source": REBAR_PAGE}
    data["rebar"] = {"source": REBAR_PAGE, "cities": cities, "offers": fresh}
    history = data["history"]
    history["rebar"][today.isoformat()] = {cid: c["amount"] for cid, c in cities.items()}
    history["fx"][today.isoformat()] = rate
    for series in ("rebar", "fx"):
        history[series] = dict(sorted(history[series].items())[-400:])
    message = f"{len(fresh)} supplier prices, {len(cities)} cities"
    return message + (f"; big jump held back in {', '.join(held)}" if held else "")


# ---------- monthly: official bulletin ----------

def list_bulletins(get=fetch) -> list:
    """Newest two years of monthly bulletins as [(month, id, caption)], oldest first."""
    menu = json.loads(get(API + "WebsiteMenus/GetMenusDynamicPageById?Id=76"))
    years = []
    for group in menu["mediaGroupData"]:
        match = re.fullmatch(r"\D*المواد الانشائية\s+لسنة\s+(20\d\d)\s*", group["title"])
        if match and not group.get("isDeleted"):
            years.append((int(match[1]), group["id"]))
    found = []
    for year, group_id in sorted(years)[-2:]:
        for item in json.loads(get(f"{API}Media/GetMediaByMediaGroupId?id={int(group_id)}")):
            month = month_from_caption(item["caption"])
            if month and not item.get("isDeleted") and (item.get("fileExtension") or "").lower() == ".pdf":
                found.append((f"{year}-{month:02d}", int(item["id"]), item["caption"].strip()))
    if not found:
        raise Rejected("No monthly bulletins were listed")
    return sorted(found)


def download_bulletin(media_id: int, get=fetch) -> bytes:
    raw = base64.b64decode(json.loads(get(f"{API}Media/GetMediaById?id={media_id}"))["recordmediaResult"]["fileContents"])
    if not raw.startswith(b"%PDF-"):
        raise Rejected("The bulletin is not a PDF")
    return raw


def previous_month(month: str) -> str:
    year, number = map(int, month.split("-"))
    return f"{year - 1}-12" if number == 1 else f"{year}-{number - 1:02d}"


def apply_bulletin(data: dict, month: str, text: str, ai_prices: dict | None = None) -> str:
    prices, notes = bulletin.merge_ai(bulletin.parse_materials(text), ai_prices or {})
    for key in list(prices):
        for origin, cell in list(prices[key].items()):
            if cell["checked"] == "unconfirmed" and abs(cell["now"] / cell["prev"] - 1) > 0.15:
                del prices[key][origin]
    iraqi = {key: row["iraqi"] for key, row in prices.items() if "iraqi" in row}
    confirmed = sum(cell["checked"] != "unconfirmed" for cell in iraqi.values())
    if len(iraqi) < 12 or confirmed < 0.8 * len(iraqi):
        raise Rejected(f"{month}: only {confirmed} of {len(iraqi)} prices could be confirmed")
    national, months = data["history"]["national"], data["bulletins"]
    before = previous_month(month)
    if before in months:  # this bulletin repeats last month's prices, so they must match what is stored
        shared = [k for k in iraqi if k in national.get(before, {})]
        matching = sum(abs(iraqi[k]["prev"] * 1000 / national[before][k] - 1) <= 0.03 for k in shared)
        if shared and matching < 0.7 * len(shared):
            raise Rejected(f"{month}: its previous-month column does not match the {before} bulletin")
    else:
        national.setdefault(before, {}).update({k: c["prev"] * 1000 for k, c in iraqi.items()})
    national[month] = {k: c["now"] * 1000 for k, c in iraqi.items()}
    data["history"]["national"] = dict(sorted(national.items())[-36:])
    months[month] = {"ai": bool(ai_prices)}
    if month >= (data.get("official") or {}).get("month", ""):
        data["official"] = {"month": month, "source": BULLETIN_PAGE, "prices": {
            key: {origin: {"amount": c["now"] * 1000, "previous": c["prev"] * 1000, "checked": c["checked"]}
                  for origin, c in row.items()} for key, row in prices.items()}}
    wages = bulletin.parse_wages(text)
    if wages and month >= (data.get("wages") or {}).get("month", ""):
        data["wages"] = {"month": month, "source": BULLETIN_PAGE, **wages}
    return f"{month}: {len(iraqi)} prices, {confirmed} confirmed" + (f"; {len(notes)} AI misreads ignored" if notes else "")


def update_bulletins(data: dict, get=fetch) -> str:
    listed = list_bulletins(get)
    done = data["bulletins"]
    newest = listed[-1][0]
    todo = [b for b in listed if b[0] not in done]
    # Newest first, so the current month is never delayed by filling in older history.
    todo = sorted(todo, reverse=True)[:BULLETINS_PER_RUN]
    if ai.available() and newest in done and not done[newest]["ai"]:
        todo.insert(0, listed[-1])
    if not todo:
        return f"{newest} is still the newest bulletin"
    messages, failures = [], []
    for month, media_id, _ in todo:
        try:
            raw = download_bulletin(media_id, get)
            reading = None
            if ai.available() and month == newest:
                try:
                    reading = ai.read_bulletin(raw)
                except Exception as error:  # the AI is a helper; the rule-based reader carries on without it
                    messages.append(f"AI reading skipped ({type(error).__name__}: {error})")
            messages.append(apply_bulletin(data, month, bulletin.pdf_text(raw), reading))
        except Exception as error:
            failures.append(f"{month}: {error}")
            if month == newest:
                raise Rejected("; ".join(failures)) from error
    return "; ".join(messages + [f"skipped {f}" for f in failures])


# ---------- one price per material for every city ----------

def _round(amount: float) -> int:
    step = 1000 if amount >= 50000 else 500
    return round(amount / step) * step


def build_cities(data: dict, base: dict) -> dict:
    """basis: live (mill prices), nearest (closest mill city), estimate (2025 city average moved by the
    official national change), city2025 (2025 city average as published), national (Iraq-wide average)."""
    official = data.get("official") or {"prices": {}, "month": None}
    live = (data.get("rebar") or {}).get("cities", {})
    result = {}
    for cid in CITIES:
        column = base["governorates"].index(cid) if cid in base["governorates"] else None
        prices = {}
        for key in dict.fromkeys([*MATERIALS, *base["values"]]):
            if key == "rebar" and (cid in live or NEAREST_REBAR.get(cid) in live):
                source = cid if cid in live else NEAREST_REBAR[cid]
                prices[key] = {"amount": live[source]["amount"], "date": live[source]["date"],
                               "basis": "live" if source == cid else "nearest", "market": CITIES[source][0]}
                continue
            values = base["values"].get(key, [])
            local = values[column] * 1000 if values and column is not None else 0
            national = official["prices"].get(key, {}).get("iraqi", {}).get("amount")
            reported = [v for v in values if v]
            if local and national:
                ratio = national / (statistics.mean(reported) * 1000)
                if 0.5 <= ratio <= 2:
                    prices[key] = {"amount": _round(local * ratio), "date": official["month"], "basis": "estimate"}
                    continue
            if national:
                prices[key] = {"amount": national, "date": official["month"], "basis": "national"}
            elif local:
                prices[key] = {"amount": local, "date": "2025", "basis": "city2025"}
        result[cid] = prices
    return result


# ---------- market note ----------

def market_facts(data: dict) -> str:
    lines = []
    official = data.get("official")
    if official:
        lines.append(f"Official Iraq-wide averages for {official['month']}, compared with the month before:")
        moves = [(key, row["iraqi"]) for key, row in official["prices"].items() if "iraqi" in row]
        moves.sort(key=lambda m: -abs(m[1]["amount"] / m[1]["previous"] - 1))
        for key, cell in moves[:6]:
            change = (cell["amount"] / cell["previous"] - 1) * 100
            name, _, unit = MATERIALS[key]
            lines.append(f"- {name}: {cell['amount']:,} IQD per {unit}, "
                         + (f"{'up' if change > 0 else 'down'} {abs(change):.1f}%" if abs(change) >= 0.05 else "no change"))
    live = (data.get("rebar") or {}).get("cities", {})
    if live:
        lines.append("Latest rebar prices at the mill, IQD per tonne:")
        lines += [f"- {CITIES[cid][0]}: {c['amount']:,}" for cid, c in live.items()]
    return "\n".join(lines)


def plain_note(data: dict) -> str:
    parts = []
    official = data.get("official")
    if official:
        cells = {k: r["iraqi"] for k, r in official["prices"].items() if "iraqi" in r}
        up = sum(c["amount"] > c["previous"] for c in cells.values())
        down = sum(c["amount"] < c["previous"] for c in cells.values())
        month = dt.date.fromisoformat(official["month"] + "-01").strftime("%B %Y")
        parts.append(f"In {month}, {down} official material prices fell, {up} rose and {len(cells) - up - down} did not change.")
    live = (data.get("rebar") or {}).get("cities", {})
    if live:
        low, high = min(live, key=lambda c: live[c]["amount"]), max(live, key=lambda c: live[c]["amount"])
        parts.append(f"Rebar at the mill now runs from {live[low]['amount']:,} IQD per tonne in {CITIES[low][0]} "
                     f"to {live[high]['amount']:,} in {CITIES[high][0]}.")
    return " ".join(parts)


def update_note(data: dict) -> None:
    facts = market_facts(data)
    old = data.get("note") or {}
    if old.get("facts") == facts and (old.get("by") == "ai" or not ai.available()):
        return
    text = None
    if ai.available():
        try:
            text = ai.write_note(facts)
        except Exception as error:
            print(f"AI note skipped: {error}")
    data["note"] = {"text": text or plain_note(data), "by": "ai" if text else "rules", "facts": facts}


# ---------- run ----------

def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data.setdefault("schema", 1)
    data.setdefault("bulletins", {})
    data.setdefault("status", {})
    history = data.setdefault("history", {})
    for series in ("national", "rebar", "fx"):
        history.setdefault(series, {})
    return data


def save(data: dict, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    body = json.dumps(data, ensure_ascii=False, indent=1)
    (folder / "prices.json").write_text(body + "\n", encoding="utf-8")
    (folder / "prices.js").write_text("window.SMARTBUILD_PRICES = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")


def step(data: dict, name: str, stamp: str, action) -> bool:
    status = data["status"].setdefault(name, {})
    status["checkedAt"] = stamp
    try:
        status.update(ok=True, message=action(), lastSuccess=stamp)
    except Exception as error:
        status.update(ok=False, message=f"{type(error).__name__}: {error}"[:300])
    print(f"{name}: {'OK' if status['ok'] else 'FAILED'} - {status['message']}")
    return status["ok"]


def main() -> int:
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--data", type=Path, default=ROOT / "data", help="folder that holds prices.json")
    folder = options.parse_args().data
    now = dt.datetime.now(IRAQ).replace(microsecond=0)
    data = load(folder / "prices.json")
    results = [
        step(data, "rebar", now.isoformat(), lambda: update_rebar(data, fetch(REBAR_PAGE).decode("utf-8"), now.date())),
        step(data, "official", now.isoformat(), lambda: update_bulletins(data)),
    ]
    if any(results):
        base = json.loads((Path(__file__).parent / "governorates_2025.json").read_text(encoding="utf-8"))
        data["cities"] = build_cities(data, base)
        update_note(data)
        data["generatedAt"] = now.isoformat()
    save(data, folder)
    print("AI:", ai.MODEL if ai.available() else "off (no GEMINI_API_KEY)")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
