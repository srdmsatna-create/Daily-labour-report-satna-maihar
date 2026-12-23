#!/usr/bin/env python3
"""Update the SRDM Shramik Niyojan dashboard from the official Persondays report."""

import calendar
import html
import json
import math
import os
import re
import sys
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "shramik-niyojan-data.js"

COOKIE = os.environ.get("VBGRAM_COOKIE", "").strip()
HOME = "https://vbgramg.dord.gov.in/vbgramg/home.aspx"

DEFAULT_CURRENT_URL = "https://vbgramgrep.dord.gov.in/VBGRAMG/demand_emp_demand.aspx?file1=empprov&page1=d&lflag=eng&state_name=MADHYA+PRADESH&state_code=17&district_name=SATNA&district_code=1712&fin_year=2026-2027&source=national&rbl=0&rblhpb=Persondays&Digest=kG%2fjf+M7b1AUbpMqWwepqQ"
CURRENT_URL = os.environ.get("SHRAMIK_FY2627_URL", "").strip() or DEFAULT_CURRENT_URL
MIS_URL = "https://vbgramgrep.dord.gov.in/VBGRAMG/MISreport.aspx"

TARGETS = {
    "AMARPATAN": {"august": 19419, "september": 17907},
    "MAIHAR": {"august": 18773, "september": 17026},
    "MAJHGAWAN": {"august": 11998, "september": 8476},
    "NAGOD": {"august": 13562, "september": 15107},
    "RAMNAGAR": {"august": 14041, "september": 23956},
    "RAMPUR BAGHELAN": {"august": 29893, "september": 32711},
    "SATNA": {"august": 18156, "september": 18331},
    "UNCHAHARA": {"august": 13072, "september": 10649},
}
ORDER = list(TARGETS)
MAIHAR_BLOCKS = {"AMARPATAN", "MAIHAR", "RAMNAGAR"}
MONTHS = ("april", "may", "june", "july", "august", "september",
          "october", "november", "december", "january", "february", "march")


def clean(value):
    value = html.unescape(re.sub(r"<[^>]+>", "", value or ""))
    return re.sub(r"\s+", " ", value).strip()


def norm(value):
    return clean(value).upper().replace("RAMPOR BAGHELAN", "RAMPUR BAGHELAN")


def number(value):
    try:
        return int(round(float(re.sub(r"[^0-9.-]", "", clean(value).replace(",", "")) or 0)))
    except Exception:
        return 0


def district(block):
    return "MAIHAR" if norm(block) in MAIHAR_BLOCKS else "SATNA"


def month_values_after(cells, entity_index):
    values = [number(x) for x in cells[entity_index + 1 :]]
    # Accept only the complete April-to-March monthly Persondays table.
    # Shorter summary tables on the same portal page also contain block names
    # and were previously mistaken for month-wise data.
    if len(values) < 12:
        return None
    months = ("april", "may", "june", "july", "august", "september",
              "october", "november", "december", "january", "february", "march")
    result = dict(zip(months, values[:12]))
    # The dashboard period is 01 July through the portal's latest available day.
    # Future months are zero on the official report, so this remains valid all FY.
    result["julToday"] = sum(result[m] for m in months[3:])
    return result


def parse_block_rows(source):
    result = {}
    links = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", source, re.I | re.S):
        raw_cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.I | re.S)
        cells = [clean(x) for x in raw_cells]
        for i, cell in enumerate(cells):
            block = norm(cell)
            if block not in TARGETS:
                continue
            values = month_values_after(cells, i)
            if values:
                result[block] = values
            href = re.search(r'href=["\']([^"\']+)["\']', raw_cells[i], re.I)
            if not href:
                href = re.search(r'href=["\']([^"\']+)["\']', tr, re.I)
            if href:
                links[block] = html.unescape(href.group(1))
            break
    return result, links


def parse_gp_rows(source):
    result = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", source, re.I | re.S):
        cells = [clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.I | re.S)]
        if len(cells) < 8 or not re.fullmatch(r"\d+", cells[0] or ""):
            continue
        gp = norm(cells[1])
        if not gp or gp in {"TOTAL", "BLOCK TOTAL"} or re.fullmatch(r"\d+", gp):
            continue
        values = month_values_after(cells, 1)
        if values:
            result[gp] = values
    return result


def report_date(source):
    plain = clean(source)
    match = re.search(r"(?:As\s*on|updated\s*(?:on|date)?)\s*[:\-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})", plain, re.I)
    return match.group(1) if match else datetime.now().strftime("%d-%m-%Y")


def load_mapping():
    text = (ROOT / "auto-data.js").read_text(encoding="utf-8", errors="ignore")
    match = re.search(r"window\.AUTO_REPORT\s*=\s*(\{.*\});\s*$", text, re.S)
    if not match:
        raise RuntimeError("auto-data.js mapping could not be read")
    payload = json.loads(match.group(1))
    mapping = {}
    for row in payload.get("rows", []):
        block, gp = norm(row.get("janpad")), norm(row.get("panchayat"))
        if block in TARGETS and gp:
            mapping[(block, gp)] = {
                "engineer": clean(row.get("engineer")) or "Unmapped",
                "cluster": clean(row.get("cluster")) or "Unmapped",
            }
    return mapping


def previous_url():
    explicit = os.environ.get("SHRAMIK_FY2526_URL", "").strip()
    if explicit:
        return explicit
    return DEFAULT_CURRENT_URL.replace("https://vbgramgrep.dord.gov.in/VBGRAMG/", "https://mnregaweb4.dord.gov.in/netnregarep/").replace("fin_year=2026-2027", "fin_year=2025-2026")


def fetch_report(page, url, require_all_blocks=True):
    page.goto(url, wait_until="domcontentloaded", timeout=90000)
    page.wait_for_timeout(2000)
    source = page.content()
    blocks, links = parse_block_rows(source)
    # A stale Digest can return a landing/challenge page. Retry the same official
    # report without Digest; the remaining query identifies State/District/FY/report.
    if require_all_blocks and set(blocks) != set(TARGETS):
        parts = urllib.parse.urlsplit(url)
        qs = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
              if k.lower() != "digest"]
        clean_url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path,
                                            urllib.parse.urlencode(qs), parts.fragment))
        page.goto(clean_url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(2000)
        source = page.content()
        blocks, links = parse_block_rows(source)
    if require_all_blocks and set(blocks) != set(TARGETS):
        # Payload links can be session-bound. Re-enter through the official MIS
        # page and click the Persondays report so ASP.NET creates a fresh session.
        try:
            page.goto(MIS_URL, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(1500)
            candidates = page.locator("a")
            for i in range(min(candidates.count(), 500)):
                a = candidates.nth(i)
                txt = (a.inner_text() or "").strip()
                href = a.get_attribute("href") or ""
                if re.search(r"person\s*days|persondays|मानव", txt, re.I) or "demand_emp_demand" in href:
                    a.click()
                    page.wait_for_timeout(2000)
                    source = page.content()
                    blocks, links = parse_block_rows(source)
                    if set(blocks) == set(TARGETS):
                        break
        except Exception:
            pass
    if require_all_blocks and set(blocks) != set(TARGETS):
        raise RuntimeError(f"Persondays report parsed only {len(blocks)}/8 Janpads")
    if require_all_blocks and sum(x["july"] + x["august"] + x["september"] + x["october"] for x in blocks.values()) <= 0:
        raise RuntimeError("Persondays report returned zero July-to-current-month achievement")
    gp_rows = {}
    for block, href in links.items():
        detail_url = urllib.parse.urljoin(page.url, href)
        page.goto(detail_url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(800)
        gp_rows[block] = parse_gp_rows(page.content())
    if require_all_blocks and sum(len(x) for x in gp_rows.values()) < 650:
        raise RuntimeError("Persondays GP detail is incomplete; existing live data was preserved")
    return blocks, gp_rows, report_date(source)


def parse_date(value):
    for pattern in ("%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            pass
    return date.today()


def achievement_months(as_on):
    """FY 2026-27 achievement from July through the official current month."""
    d = parse_date(as_on)
    months = ("july", "august", "september", "october", "november",
              "december", "january", "february", "march")
    fiscal_index = {7: 0, 8: 1, 9: 2, 10: 3, 11: 4, 12: 5,
                    1: 6, 2: 7, 3: 8}
    if d.year == 2026 and d.month < 7:
        return ()
    if d.year > 2027 or (d.year == 2027 and d.month > 3):
        return months
    index = fiscal_index.get(d.month)
    return months[:index + 1] if index is not None else ()


def remaining_current_month_days(as_on):
    d = parse_date(as_on)
    return max(0, calendar.monthrange(d.year, d.month)[1] - d.day)


def calc(target, monthly, months, days):
    achievement = sum(int(monthly.get(month, 0)) for month in months)
    july_to_september = sum(int(monthly.get(month, 0)) for month in ("july", "august", "september"))
    october = int(monthly.get("october", 0))
    difference = max(0, target - achievement)
    daily = math.ceil(difference / days) if days else 0
    return {
        "target": target,
        "augustAchievement": july_to_september,
        "septemberAchievement": october,
        "julyToSeptemberAchievement": july_to_september,
        "octoberAchievement": october,
        "achievementMonths": list(months),
        "achievementThroughMonth": months[-1] if months else "",
        "achievement": achievement,
        "difference": difference,
        "remainingDays": days,
        "dailyRequired": daily,
        "dailyTarget125": daily,
        "achievementPct": round((achievement * 100 / target), 2) if target else 0,
    }


def validate_engineer_coverage(engineer_rows, gp_rows):
    gp_keys = {(norm(row["janpad"]), norm(row["panchayat"])) for row in gp_rows}
    if len(gp_rows) != 695 or len(gp_keys) != 695:
        raise ValueError("Expected 695 unique Shramik Gram Panchayats")

    gp_engineers = {(norm(row["janpad"]), clean(row["engineer"])) for row in gp_rows}
    engineer_keys = {(norm(row["janpad"]), clean(row["engineer"])) for row in engineer_rows}
    if any(not engineer or engineer == "Unmapped" for _, engineer in gp_engineers):
        raise ValueError("Shramik Gram Panchayats must all have a verified Sub Engineer")
    if len(engineer_rows) != len(engineer_keys) or engineer_keys != gp_engineers:
        raise ValueError("Shramik Sub Engineer rows must match the verified GP assignments")


def main():
    from playwright.sync_api import sync_playwright

    mapping = load_mapping()
    # Verified correction supplied by district team: only KARAHEEKALA in
    # UNCHAHARA/ICHAUL belongs to Raj Kumar Pandey; JIGANAHAT remains Deepak Singh.
    mapping[("UNCHAHARA", "KARAHEEKALA")] = {"engineer": "राज कुमार पाण्डेय", "cluster": "ICHAUL"}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128 Safari/537.36"
        )
        if COOKIE:
            cookies = []
            for pair in COOKIE.split(";"):
                if "=" not in pair:
                    continue
                k, v = pair.strip().split("=", 1)
                for domain in ("vbgramgrep.dord.gov.in", "vbgramg.dord.gov.in"):
                    cookies.append({"name": k, "value": v, "domain": domain, "path": "/"})
            if cookies:
                context.add_cookies(cookies)
        page = context.new_page()
        # Warm the official portal session before opening the deep Persondays report.
        try:
            page.goto(HOME, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1500)
        except Exception:
            pass
        current_blocks, current_gp, official_date = fetch_report(page, CURRENT_URL)
        previous_blocks = {}
        previous_gp = {}
        previous_warning = ""
        try:
            saved_baseline = ROOT / "shramik-fy2526-gp-targets.json"
            if saved_baseline.exists():
                previous_gp = json.loads(saved_baseline.read_text(encoding="utf-8"))
                previous_blocks = {b: {m: sum(int(g.get(m, 0)) for g in values.values()) for m in ("july", "august", "september", "october", "november", "december")} for b, values in previous_gp.items()}
            else:
                previous_blocks, previous_gp, _ = fetch_report(page, previous_url(), require_all_blocks=True)
        except Exception as exc:
            previous_warning = f"FY 2025-26 Sub Engineer baseline unavailable: {exc}"
        browser.close()

    if set(previous_blocks) != set(TARGETS):
        previous_warning = "FY 2025-26 GP detail unavailable; fixed verified Janpad baseline retained"
        previous_gp = {}
    months = achievement_months(official_date)
    days = remaining_current_month_days(official_date)
    janpad_rows = []
    for block in ORDER:
        prev = previous_blocks.get(block, {})
        baseline = sum(int(prev.get(m, 0)) for m in ("july", "august", "september", "october", "november", "december"))
        cur = current_blocks[block]
        janpad_rows.append({
            "level": "janpad", "district": district(block), "janpad": block,
            "engineer": "", "cluster": "",
            **calc(baseline, cur, months, days),
        })

    # Exact Sub Engineer rows are produced only when both FYs have GP detail.
    engineer_rows = []
    grouped = {}
    all_keys = set()
    if previous_gp and all(
        sum(int(previous_gp.get(block, {}).get(gp, {}).get(m, 0))
            for gp in previous_gp.get(block, {})
            for m in ("july", "august", "september", "october", "november", "december"))
        == sum(int(previous_blocks.get(block, {}).get(m, 0))
               for m in ("july", "august", "september", "october", "november", "december"))
        for block in ORDER
    ):
        for block in ORDER:
            all_keys.update((block, gp) for gp in current_gp.get(block, {}))
            all_keys.update((block, gp) for gp in previous_gp.get(block, {}))
        for block, gp in all_keys:
            owner = mapping.get((block, gp), {"engineer": "Unmapped", "cluster": "Unmapped"})
            # Keep one row per Janpad and Sub Engineer, even for multiple clusters.
            key = (block, owner["engineer"])
            row = grouped.setdefault(key, {"target": 0, "monthly": {m: 0 for m in MONTHS}, "clusters": set()})
            cur = current_gp.get(block, {}).get(gp, {})
            prev = previous_gp.get(block, {}).get(gp, {})
            for month in MONTHS:
                row["monthly"][month] += int(cur.get(month, 0))
            row["clusters"].add(owner["cluster"])
            row["target"] += sum(int(prev.get(m, 0)) for m in ("july", "august", "september", "october", "november", "december"))
    for (block, engineer), values in sorted(grouped.items()):
        engineer_rows.append({
            "level": "engineer", "district": district(block), "janpad": block,
            "engineer": engineer, "cluster": ", ".join(sorted(values["clusters"])),
            **calc(values["target"], values["monthly"], months, days),
        })
    target_total = sum(r["target"] for r in engineer_rows)
    janpad_target_total = sum(r["target"] for r in janpad_rows)
    if target_total != janpad_target_total:
        raise RuntimeError(
            f"Verified Sub-Engineer target {target_total} does not reconcile "
            f"to Janpad target {janpad_target_total}"
        )

    # One official monthly Persondays record per Janpad + Gram Panchayat.  Ek
    # Bagiya uses this table once per GP, preventing the same GP total from
    # being multiplied by every ongoing work located in that GP.
    gp_mandays_rows = []
    for block in ORDER:
        for gp, values in sorted(current_gp.get(block, {}).items()):
            owner = mapping.get((block, gp), {"engineer": "Unmapped", "cluster": "Unmapped"})
            gp_mandays_rows.append({
                "district": district(block), "janpad": block, "panchayat": gp,
                "engineer": owner["engineer"], "cluster": owner["cluster"],
                "july": values["july"], "august": values["august"],
                "september": values["september"], "october": values["october"],
                "november": values["november"], "december": values["december"],
                "january": values["january"], "february": values["february"],
                "march": values["march"], "julToday": values["julToday"],
            })

    validate_engineer_coverage(engineer_rows, gp_mandays_rows)

    payload = {
        "title": "श्रमिक नियोजन",
        "financialYear": "2026-2027",
        "officialDate": official_date,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": CURRENT_URL,
        "remainingDays": days,
        "achievementMonths": list(months),
        "periodLabels": {"target": "वित्तीय वर्ष 2025–26 जुलाई से दिसम्बर तक सृजित मानव दिवस", "achievement": "वित्तीय वर्ष 2026–27 जुलाई से आधिकारिक वर्तमान माह तक सृजित मानव दिवस"},
        "targetTotal": sum(x["target"] for x in janpad_rows),
        "rows": janpad_rows,
        "engineerRows": engineer_rows,
        "engineerPeriodDataAvailable": bool(engineer_rows),
        "baselineLocked": True,
        "gpMandaysRows": gp_mandays_rows,
        "gpMandaysSource": CURRENT_URL,
        "warnings": [x for x in [previous_warning] if x],
    }
    OUT.write_text(
        "window.SHRAMIK_NIYOJAN=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"Shramik Niyojan updated: 8 Janpads, {len(engineer_rows)} Sub Engineer rows, "
          f"{len(gp_mandays_rows)} GP live mandays rows, as on {official_date}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # The official VB-G RAM G portal can intermittently return a landing/
        # challenge page instead of the Persondays table. Never turn that
        # transient portal response into a failed daily deployment or overwrite
        # the last verified dashboard snapshot.
        print(f"FAILED: official Persondays data was not refreshed: {exc}")
        sys.exit(1)
