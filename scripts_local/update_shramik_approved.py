#!/usr/bin/env python3
"""Refresh the morning-approved Shramik report from official S5.8 Ongoing Works."""
import json, re
from urllib.parse import urljoin
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "shramik-approved-live.js"
SOURCE = "https://vbgramgrep.dord.gov.in/VBGRAMG/state_html/allwrkexp_dtl_main.aspx?payload=DWAN3Np6o6QoLB3bsieMERKwJFm5rfjWtzvT9eO2iTxLuHeXUTv7cnRe2iJQCZPKuJ9rGKvvJzUiAbFjHVqUzJ7avsoajfWhvt1iNIoh_X6xVDb25UGzLSGapv_4RPXsBEllAqDaCjStIbFxoh4I78aivAjy-FzFpTS8LmVw6nz3xHvIYKOKbQcoHHoCzm0Kr2TyWVJlvy5DzlLaQjQJUuyQ-dLu6YIkWrzpqTKfkVyeqXzgIvYCISq-Ur3HZAfKf-5RpJMBbR3ZDIYL_9yCVA"
BLOCKS = {"AMARPATAN","MAIHAR","MAJHGAWAN","NAGOD","RAMNAGAR","RAMPUR BAGHELAN","SATNA","UNCHAHARA"}
MAIHAR = {"AMARPATAN","MAIHAR","RAMNAGAR"}

def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()

def rows(source):
    found = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", source, re.I | re.S):
        cells = [clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.I | re.S)]
        for i, cell in enumerate(cells):
            name = cell.upper()
            if name not in BLOCKS:
                continue
            nums = [int(re.sub(r"\D", "", x) or 0) for x in cells[i+1:i+6]]
            if len(nums) == 5:
                found[name] = nums
            break
    return found

def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(user_agent="Mozilla/5.0 Chrome/128 Safari/537.36")
        page.goto(SOURCE, wait_until="domcontentloaded", timeout=90000)
        state_html = page.content()
        satna_link = page.locator("a", has_text=re.compile(r"^SATNA$", re.I)).first.get_attribute("href")
        if not satna_link:
            raise RuntimeError("SATNA district link missing from official S5.8 report")
        page.goto(urljoin(SOURCE, satna_link), wait_until="domcontentloaded", timeout=90000)
        data = rows(page.content())
        browser.close()
    if set(data) != BLOCKS:
        raise RuntimeError(f"Official S5.8 parsed {len(data)}/8 blocks; previous verified file retained")
    districts = {}
    for district, names in (("MAIHAR", MAIHAR), ("SATNA", BLOCKS-MAIHAR)):
        total = [sum(data[n][i] for n in names) for i in range(5)]
        districts[district] = dict(zip(("totalWorksOngoing","noExpenditure","materialOnly","labourOnly","both"), total))
    renamed = {("SOHAWAL" if k == "SATNA" else k): v for k,v in data.items()}
    payload = {"officialDate":datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime("%d-%m-%Y"),"financialYear":"2026-2027","source":SOURCE,"districts":districts,"janpads":renamed}
    OUT.write_text("window.SHRAMIK_APPROVED_LIVE="+json.dumps(payload,ensure_ascii=False,separators=(",",":"))+";\n",encoding="utf-8")
    print("Approved Shramik S5.8 updated: 8 Janpads, Satna + Maihar")

if __name__ == "__main__":
    main()
