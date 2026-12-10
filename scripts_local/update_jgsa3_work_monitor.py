#!/usr/bin/env python3
"""Build JGSA 3.0 monitor from verified current /YD/ works only."""
import json
from datetime import datetime, timedelta, timezone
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
            "district": district, "janpad": janpad,
            "engineer": str(row.get("engineer") or "Unmapped"),
            "panchayat": str(row.get("panchayat") or "Unmapped"),
            "workType": work_type,
            "list": "CURRENT_JGSA3",
            "status": work_status,
            "sanction": float(row.get("sanction") or 0),
            "wageSanction": float(row.get("wageSanction") or 0),
            "materialSanction": float(row.get("materialSanction") or 0),
            "bookedWage": float(row.get("overallBookedWage", row.get("bookedWage")) or 0),
            "bookedMaterial": float(row.get("overallBookedMaterial", row.get("bookedMaterial")) or 0),
            "booked": float(row.get("overallBooked", row.get("booked")) or 0),
        })
    status_path = ROOT / "data" / "mis-6.12-status.json"
    status = json.loads(status_path.read_text(encoding="utf-8-sig"))
    if status.get("source") != "Official MIS Report 6.12" or status.get("rows") != len(rows):
        raise ValueError("MIS R6.12 status does not match the work-detail snapshot")
    ist = timezone(timedelta(hours=5, minutes=30))
    updated = datetime.fromisoformat(status["updatedAt"])
    if updated.tzinfo is None:
        raise ValueError("MIS R6.12 status has no timezone")
    official_date = updated.astimezone(ist).strftime("%d-%m-%Y")
    return {
        "verified": True,
        "officialDate": official_date,
        "source": "data/Ongoing_Works_dynamic_work_details_latest.csv",
        "sourceLabel": "Official MIS R6.12 current /YD/ work-detail snapshot",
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
