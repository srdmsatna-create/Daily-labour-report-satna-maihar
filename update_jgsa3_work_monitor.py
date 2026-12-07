#!/usr/bin/env python3
"""Build a non-empty JGSA 3.0 monitor from verified official MIS work rows."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "jgsa3-work-monitor-data.js"
DETAILS = ROOT / "ongoing-details.js"
WATER = re.compile(
    r"water|जल|talab|तालाब|pond|dam|बांध|check|recharge|soak|गली|gully|"
    r"boulder|नाला|canal|well|कूप|amrit|pushkar", re.I)


def read_js(path):
    text = path.read_text(encoding="utf-8-sig").strip()
    return json.loads(text.split("=", 1)[1].strip().rstrip(";"))


def build(rows):
    selected = []
    for row in rows:
        code = str(row.get("code", "")).upper()
        description = " ".join(str(row.get(k, "")) for k in
                               ("type", "name", "finalCategory"))
        if "/YD/" not in code and not WATER.search(description):
            continue
        selected.append(row)
    if not selected:
        raise RuntimeError("Official MIS snapshot has no JGSA/water work rows")
    output = []
    for row in selected:
        janpad = str(row.get("janpad") or "Unmapped").upper()
        district = "MAIHAR" if janpad in {"AMARPATAN", "MAIHAR", "RAMNAGAR"} else "SATNA"
        work_type = str(row.get("finalCategory") or row.get("type") or "Unmapped")
        work_status = str(row.get("status", "")).strip().upper()
        output.append({
            "district": district, "janpad": janpad,
            "engineer": str(row.get("engineer") or "Unmapped"),
            "workType": work_type,
            "list": "CURRENT_JGSA3" if "/YD/" in str(row.get("code", "")).upper()
                    else "PRE_ABHIYAN",
            "status": work_status,
            "sanction": float(row.get("sanction") or 0),
            "wageSanction": float(row.get("wageSanction") or 0),
            "materialSanction": float(row.get("materialSanction") or 0),
            "bookedWage": float(row.get("overallBookedWage", row.get("bookedWage")) or 0),
            "bookedMaterial": float(row.get("overallBookedMaterial", row.get("bookedMaterial")) or 0),
            "booked": float(row.get("overallBooked", row.get("booked")) or 0),
        })
    dates = sorted({str(r.get("sourceDate")) for r in selected if r.get("sourceDate")})
    if not dates:
        status_path = ROOT / "data" / "mis-6.12-status.json"
        if status_path.is_file():
            updated = json.loads(status_path.read_text(encoding="utf-8")).get("updatedAt", "")
            if updated:
                dates = [updated[:10]]
    return {
        "verified": True,
        "officialDate": dates[-1] if dates else "",
        "source": "data/Ongoing_Works_dynamic_work_details_latest.csv",
        "sourceLabel": "Official MIS R6.12 work-detail snapshot",
        "basis": ("/YD/ = Current JGSA 3.0; other verified water works = "
                  "Pre-Abhiyan/Old. Totals use official MIS work rows."),
        "detailWorkCount": len(selected),
        "rows": output,
    }


def official_file_present():
    """Keep the official JGSA 3.0 Works-page data; MIS rows include non-JGSA works."""
    try:
        return "Official JGSA 3.0 Works page" in OUT.read_text(encoding="utf-8")[:1200]
    except OSError:
        return False


def main():
    import os
    if official_file_present() and os.environ.get("FORCE_MIS_JGSA3") != "1":
        print("SKIPPED: official JGSA 3.0 Works-page data retained "
              "(set FORCE_MIS_JGSA3=1 to rebuild from MIS)")
        return
    if not DETAILS.is_file():
        raise RuntimeError("Verified ongoing-details.js unavailable; previous data retained")
    data = build(read_js(DETAILS))
    temporary = OUT.with_suffix(".tmp")
    temporary.write_text("window.JGSA3_WORK_MONITOR=" +
                         json.dumps(data, ensure_ascii=False, separators=(",", ":")) +
                         ";\n", encoding="utf-8")
    temporary.replace(OUT)
    print("SUCCESS: JGSA Work Monitor retained", data["detailWorkCount"],
          "verified official MIS work rows")


if __name__ == "__main__":
    main()
