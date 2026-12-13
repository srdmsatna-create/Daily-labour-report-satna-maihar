#!/usr/bin/env python3
"""Build JGSA 3.0 monitor from verified current /YD/ works only."""
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "jgsa3-work-monitor-data.js"
DETAILS = ROOT / "ongoing-details.js"


def read_js(path):
    text = path.read_text(encoding="utf-8-sig").strip()
    return json.loads(text.split("=", 1)[1].strip().rstrip(";"))


def build(rows):
    selected = []
    for row in rows:
        code = str(row.get("code", "")).upper()
        if "/YD/" not in code:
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
            "code": str(row.get("code") or ""),
            "district": district, "janpad": janpad,
            "engineer": str(row.get("engineer") or "Unmapped"),
            "panchayat": str(row.get("panchayat") or "Unmapped"),
            "workType": work_type,
            "category": str(row.get("category") or work_type),
            "subCategory": str(row.get("subCategory") or row.get("originalCategory") or "Unspecified"),
            "list": "CURRENT_JGSA3",
            "status": work_status,
            "rfiStatus": str(row.get("rfiStatus") or work_status),
            "asDate": str(row.get("asDate") or row.get("asSanctionDate") or ""),
            "tsDate": str(row.get("tsDate") or row.get("tsSanctionDate") or ""),
            "sanction": float(row.get("sanction") or 0),
            "wageSanction": float(row.get("wageSanction") or 0),
            "materialSanction": float(row.get("materialSanction") or 0),
            "bookedWage": float(row.get("overallBookedWage", row.get("bookedWage")) or 0),
            "bookedMaterial": float(row.get("overallBookedMaterial", row.get("bookedMaterial")) or 0),
            "booked": float(row.get("overallBooked", row.get("booked")) or 0),
        })
    dates = sorted({str(r.get("sourceDate")) for r in selected if r.get("sourceDate")})
    if not dates:
        # update_mis_612_work_details writes this only after the complete live
        # official report has been fetched and validated.  It is therefore a
        # verified refresh timestamp, not an assumed work date.
        status_path = ROOT / "data" / "mis-6.12-status.json"
        if status_path.is_file():
            updated = json.loads(status_path.read_text(encoding="utf-8")).get("updatedAt", "")
            if updated:
                dates = [updated[:10]]
    if not dates:
        raise RuntimeError("Official MIS refresh date unavailable; stale/estimated date will not be published")
    try:
        official_date = datetime.fromisoformat(dates[-1][:10]).strftime("%d-%m-%Y")
    except ValueError:
        official_date = datetime.strptime(dates[-1][:10], "%d-%m-%Y").strftime("%d-%m-%Y")
    return {
        "verified": True,
        "officialDate": official_date,
        "source": "data/Ongoing_Works_dynamic_work_details_latest.csv",
        "sourceLabel": "Official MIS R6.12 current /YD/ work-detail snapshot",
        "dateBasis": "Successful live official MIS R6.12 refresh",
        "basis": "Only verified current JGSA 3.0 /YD/ work rows are published.",
        "detailWorkCount": len(selected),
        "rows": output,
    }


def main():
    if not DETAILS.is_file():
        raise RuntimeError("Verified ongoing-details.js unavailable; previous data retained")
    data = build(read_js(DETAILS))
    temporary = OUT.with_suffix(".tmp")
    extra_path = ROOT / "jgsa-work-monitor-extra.js"
    extra = extra_path.read_text(encoding="utf-8") if extra_path.is_file() else ""
    temporary.write_text("window.JGSA3_WORK_MONITOR=" +
                         json.dumps(data, ensure_ascii=False, separators=(",", ":")) +
                         ";\n" + extra + "\n", encoding="utf-8")
    temporary.replace(OUT)
    print("SUCCESS: JGSA Work Monitor retained", data["detailWorkCount"],
          "verified official MIS work rows")


if __name__ == "__main__":
    main()
