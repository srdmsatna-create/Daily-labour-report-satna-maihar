"""Publish the official SECURE AS/TS pending officers for Satna's 8 blocks."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "secure-asts-pending.json"
SOURCE = "https://secure.dord.gov.in/reportv2/astspending?mvsl=161"
IST = timezone(timedelta(hours=5, minutes=30))
BLOCKS = {
    "1712006": "AMARPATAN", "1712008": "MAIHAR", "1712001": "MAJHGAWAN",
    "1712003": "NAGOD", "1712007": "RAMNAGAR", "1712005": "RAMPUR BAGHELAN",
    "1712002": "SOHAWAL", "1712004": "UNCHAHARA",
}


def _rows(page):
    result = []
    for row in page.locator("table tbody tr").all():
        cells = [text.strip() for text in row.locator("td").all_text_contents()]
        if len(cells) < 3 or "NO DATA AVAILABLE" in cells[0].upper():
            continue
        try:
            pending = int(cells[2].replace(",", ""))
        except ValueError:
            continue
        result.append({"user": cells[0], "designation": cells[1], "pending": pending})
    return result


def validate(payload):
    if payload.get("districtCode") != "1712" or set(payload.get("blocks", {})) != set(BLOCKS.values()):
        raise ValueError("SECURE AS/TS pending requires all 8 Satna blocks")
    for rows in payload["blocks"].values():
        if any(not row["user"] or row["pending"] < 0 for row in rows):
            raise ValueError("Invalid SECURE AS/TS pending officer row")
    return True


def fetch(output=OUTPUT):
    with sync_playwright() as pw:
        browser = None
        for channel in ("chrome", "msedge", None):
            try:
                browser = pw.chromium.launch(channel=channel, headless=True) if channel else pw.chromium.launch(headless=True)
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError("Chromium is required for SECURE AS/TS pending")
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        page.goto(SOURCE, wait_until="domcontentloaded", timeout=90000)
        page.locator("#astsstate").select_option("17")
        page.locator("#astsdistrict option[value='1712']").wait_for(timeout=30000)
        page.locator("#astsdistrict").select_option("1712")
        page.locator("#astsblock option[value='1712006']").wait_for(timeout=30000)
        page.wait_for_timeout(700)
        district = _rows(page)
        blocks = {}
        for code, name in BLOCKS.items():
            page.locator("#astsblock").select_option(code)
            page.locator("table tbody tr").first.wait_for(timeout=30000)
            page.wait_for_timeout(450)
            blocks[name] = _rows(page)
        browser.close()
    payload = {
        "schemaVersion": 1, "district": "SATNA", "districtCode": "1712",
        "snapshotAt": datetime.now(IST).isoformat(), "source": SOURCE,
        "districtOfficers": district, "blocks": blocks,
        "totals": {
            "districtPending": sum(r["pending"] for r in district),
            "blockPending": sum(r["pending"] for rows in blocks.values() for r in rows),
        },
    }
    validate(payload)
    output.parent.mkdir(exist_ok=True)
    temp = output.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(output)
    print("SECURE AS/TS pending: 8 Janpads verified", flush=True)
    return payload


if __name__ == "__main__":
    fetch()
