#!/usr/bin/env python3
"""Build the R-3 Yuktdhara new-work financial summary from verified local feeds."""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
WORKS = ROOT / "data" / "Ongoing_Works_dynamic_work_details_latest.csv"
MASTER = ROOT / "gp-sector-engineer-master-01-11-2026.csv"
OUT = ROOT / "yuktdhara-secure-finance-data.js"
MAIHAR_BLOCKS = {"AMARPATAN", "MAIHAR", "RAMNAGAR"}


def norm(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def number(value: str) -> float:
    try:
        return float((value or "0").replace(",", ""))
    except ValueError:
        return 0.0


def main() -> None:
    if not WORKS.exists() or not MASTER.exists():
        raise SystemExit("Required verified work-detail or 695-GP master file is missing")

    gp_map = {}
    with MASTER.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            block = (row.get("Janpad") or "").strip().upper()
            gp = (row.get("Gram_Panchayat") or row.get("GP_20Sep_Name") or "").strip()
            gp_map[(norm(block), norm(gp))] = {
                "district": "MAIHAR" if block in MAIHAR_BLOCKS else "SATNA",
                "janpad": block,
                "cluster": (row.get("Sector") or "अमैप्ड").strip() or "अमैप्ड",
                "engineer": (row.get("Sub_Engineer") or "अमैप्ड").strip() or "अमैप्ड",
            }

    grouped = {}
    work_count = matched = 0
    with WORKS.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            code = (row.get("Work Code") or "").strip()
            if "/YD/" not in code or (row.get("Work Start Fin Year") or "") != "2026-2027":
                continue
            status = (row.get("Work Status") or "").strip()
            if status not in {"Approved", "Ongoing", "Completed", "Physically Completed"}:
                continue
            work_count += 1
            block = (row.get("Janpad / Block Name") or "").strip().upper()
            # The official work-detail feed still labels Sohawal Janpad as
            # SATNA.  The 695-GP master uses its current name, SOHAWAL.
            master_block = "SOHAWAL" if block == "SATNA" else block
            gp = (row.get("Panchayat Name") or "").strip()
            mapped = gp_map.get((norm(master_block), norm(gp)))
            if mapped:
                matched += 1
            else:
                mapped = {
                    "district": "MAIHAR" if block in MAIHAR_BLOCKS else "SATNA",
                    "janpad": master_block,
                    "cluster": "अमैप्ड",
                    "engineer": "अमैप्ड",
                }
            work_type = (row.get("Work Type") or row.get("Original Work Category") or "अन्य").strip() or "अन्य"
            key = (mapped["district"], mapped["janpad"], mapped["engineer"], mapped["cluster"], work_type)
            item = grouped.setdefault(key, {
                "district": mapped["district"], "janpad": mapped["janpad"],
                "engineer": mapped["engineer"], "cluster": mapped["cluster"],
                "workType": work_type, "works": 0, "wageSanction": 0.0,
                "materialSanction": 0.0, "totalSanction": 0.0,
                "bookedWages": 0.0, "bookedMaterial": 0.0, "totalBooked": 0.0,
            })
            item["works"] += 1
            item["wageSanction"] += number(row.get("Wage Sanction (Rs)"))
            item["materialSanction"] += number(row.get("Material Sanction (Rs)"))
            item["totalSanction"] += number(row.get("Total Sanction (Rs)"))
            item["bookedWages"] += number(row.get("Booked Since Inception Wages (Rs)"))
            item["bookedMaterial"] += number(row.get("Booked Since Inception Material (Rs)"))

    rows = []
    for item in grouped.values():
        item["totalBooked"] = item["bookedWages"] + item["bookedMaterial"]
        item["bookedPercent"] = (100 * item["totalBooked"] / item["totalSanction"]) if item["totalSanction"] else 0.0
        for field in ("wageSanction", "materialSanction", "totalSanction", "bookedWages", "bookedMaterial", "totalBooked", "bookedPercent"):
            item[field] = round(item[field], 2)
        rows.append(item)
    rows.sort(key=lambda x: (x["district"], x["janpad"], x["engineer"], x["cluster"], x["workType"]))

    payload = {
        "schemaVersion": 1,
        "generatedAt": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(),
        "basis": "FY 2026-27 official /YD/ new works with Approved/Ongoing/Completed/Physically Completed status",
        "source": "data/Ongoing_Works_dynamic_work_details_latest.csv",
        "master": "gp-sector-engineer-master-01-11-2026.csv",
        "workCount": work_count,
        "mappedWorkCount": matched,
        "rows": rows,
    }
    if not rows or work_count == 0:
        raise SystemExit("No verified FY 2026-27 /YD/ new-work rows found")
    OUT.write_text("window.YUKTDHARA_SECURE_FINANCE=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Wrote {OUT.name}: {work_count} works, {len(rows)} grouped rows, {matched} mapped")


if __name__ == "__main__":
    main()
