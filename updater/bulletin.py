"""Reads the official monthly PDF. Every price is checked against the bulletin's own % change column."""
import io
import re

from catalog import CITIES, MATERIALS, WAGE_COLUMNS, letters

ORIGINS = ("imported", "arab", "iraqi")  # printed left to right
UNITS = ("الف", "طن", "م")  # thousand pieces, tonne, m² or m³
_CELL = re.compile(r"^(-?\d[\d,]*|-)$")


def pdf_text(raw: bytes) -> str:
    import pdfplumber
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def change_agrees(now, prev, change) -> bool:
    """Does the printed % change match the two printed prices? (Prices are rounded to 1,000 IQD.)"""
    if not now or not prev or change is None:
        return False
    return abs((now - prev) / prev * 100 - change) <= 1 + 100 / prev


def _number(cell):
    return None if cell == "-" else int(cell.replace(",", ""))


def _entry(change, now, prev):
    return {"now": now, "prev": prev, "change": change, "ok": change_agrees(now, prev, change)}


def parse_materials(text: str) -> dict:
    """{key: {iraqi|arab|imported: {now, prev, change, ok}}} in thousand IQD."""
    names = {letters(arabic): key for key, (_, arabic, _) in MATERIALS.items()}
    found = {}
    for line in text.splitlines():
        words = line.split()
        cells = []
        while words and _CELL.match(words[0]):
            cells.append(_number(words.pop(0)))
        if len(cells) < 2 or not words:
            continue
        label = letters(" ".join(words)[::-1])  # PDF text comes out reversed; this gives name + unit
        key = next((key for name, key in names.items() if label in (name + unit for unit in UNITS)), None)
        if not key or key in found:
            continue
        row = {}
        if len(cells) == 9:
            for i, origin in enumerate(ORIGINS):
                change, now, prev = cells[i * 3:i * 3 + 3]
                if now:
                    row[origin] = _entry(change, now, prev)
        elif cells[-1] and cells[-2]:  # a cell was left blank; only the Iraqi pair next to the unit is certain
            row["iraqi"] = _entry(None, cells[-2], cells[-1])
        if row:
            found[key] = row
    return found


def parse_wages(text: str) -> dict:
    """Daily wages in IQD per governorate; {} unless the columns reproduce the printed average row."""
    names = {"".join(sorted(letters(arabic))): cid for cid, (_, arabic) in CITIES.items() if arabic}
    wages, average = {}, None
    for line in text.splitlines():
        line = re.sub(r"(?<![\d,])(\d) (\d,\d{3})(?!\d)", r"\1\2", line)
        cells = re.findall(r"(?<![\d,])\d{1,3},\d{3}(?![\d,])", line)
        if len(cells) != 6:
            continue
        values = [int(c.replace(",", "")) for c in cells]
        label = letters(line[line.rfind(cells[-1]) + len(cells[-1]):][::-1])
        cid = names.get("".join(sorted(label)))
        if cid:
            wages[cid] = dict(zip(WAGE_COLUMNS, values))
        elif len(wages) >= 10:
            average = values
    if average is None or len(wages) != 15:
        return {}
    for column, printed in zip(WAGE_COLUMNS, average):
        if abs(sum(w[column] for w in wages.values()) / 15 - printed) > 2:
            return {}
    return {"governorates": wages, "average": dict(zip(WAGE_COLUMNS, average))}


def merge_ai(rules: dict, ai: dict) -> tuple[dict, list]:
    """Combine the rule-based reading with the AI's independent reading of the same PDF.

    A price is only accepted when its own arithmetic checks out, or when both readers agree.
    The AI can fill a gap, but it can never overrule a price that the bulletin's arithmetic confirms.
    """
    merged, notes = {}, []
    for key in MATERIALS:
        for origin in ORIGINS:
            a, b = rules.get(key, {}).get(origin), ai.get(key, {}).get(origin)
            same = bool(a and b and (a["now"], a["prev"]) == (b["now"], b["prev"]))
            pick = None
            if a and a["ok"]:
                pick = {**a, "checked": "arithmetic+ai" if same else "arithmetic"}
                if b and not same:
                    notes.append(f"{key}/{origin}: AI read {b['now']}, kept {a['now']} (arithmetic confirms it)")
            elif b and b["ok"]:
                pick = {**b, "checked": "ai"}
            elif same:
                pick = {**a, "checked": "ai-agrees"}
            elif a:
                pick = {**a, "checked": "unconfirmed"}
            if pick:
                merged.setdefault(key, {})[origin] = pick
    return merged, notes
