#!/usr/bin/env python3
"""Publish JGSA 3.0 Work Monitor only from verified official Old/New work lists."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"jgsa3-work-monitor-data.js"
SOURCE=ROOT/"data"/"jgsa3-official-works-latest.json"
DETAILS=ROOT/"ongoing-details.js"
CLUSTER_MAP=ROOT/"jgsa-engineer-cluster-map.js"

def read_js(path):
 text=path.read_text(encoding="utf-8-sig").strip()
 return json.loads(text.split("=",1)[1].strip().rstrip(";"))
def num(v):
 try:return float(v or 0)
 except (TypeError,ValueError):return 0.0
def norm(v):
 return " ".join(str(v or "").strip().upper().replace("-"," ").replace("_"," ").split())
def main():
 if not SOURCE.is_file():raise RuntimeError("verified official JGSA 3.0 Old/New snapshot unavailable")
 data=json.loads(SOURCE.read_text(encoding="utf-8"))
 if not data.get("verified") or data.get("campaign")!="JGSA 3.0":raise RuntimeError("official JGSA 3.0 snapshot verification failed")
 official=data.get("rows") or []
 if {r.get("list") for r in official}!={"PRE_ABHIYAN","CURRENT_JGSA3"}:raise RuntimeError("official Old and New lists are both required")
 detail=[]
 if DETAILS.is_file():
  detail=read_js(DETAILS)
 by_code={str(r.get("code") or "").strip().upper():r for r in detail if r.get("code")}
 cluster_rows=(read_js(CLUSTER_MAP).get("rows") or []) if CLUSTER_MAP.is_file() else []
 cluster_by_code={str(r.get("gpCode") or "").strip():r for r in cluster_rows if r.get("gpCode")}
 cluster_by_name={(norm(r.get("janpad")),norm(r.get("panchayat"))):r for r in cluster_rows if r.get("panchayat")}
 output=[]
 for src in official:
  code=str(src.get("code") or "").strip();mis=by_code.get(code.upper(),{})
  janpad=str(src.get("janpad") or mis.get("janpad") or "Unmapped").upper()
  district=str(src.get("district") or ("MAIHAR" if janpad in {"AMARPATAN","MAIHAR","RAMNAGAR"} else "SATNA")).upper()
  panchayat=str(src.get("panchayat") or mis.get("panchayat") or "Unmapped")
  gp_code=str(src.get("gpCode") or mis.get("gpCode") or mis.get("panchayatCode") or "").strip()
  mapped=cluster_by_code.get(gp_code) or cluster_by_name.get((norm(janpad),norm(panchayat))) or {}
  output.append({
   "code":code,"district":district,"janpad":janpad,
   "engineer":str(src.get("engineer") or mis.get("engineer") or mapped.get("engineer") or "Unmapped"),
   "panchayat":panchayat,"gpCode":gp_code or str(mapped.get("gpCode") or ""),
   "cluster":str(src.get("cluster") or mis.get("cluster") or mapped.get("cluster") or "Unmapped"),
   "workType":str(src.get("workType") or mis.get("finalCategory") or mis.get("type") or "Unmapped"),
   "category":str(src.get("category") or mis.get("category") or src.get("workType") or "Unmapped"),
   "subCategory":str(src.get("subCategory") or mis.get("subCategory") or mis.get("originalCategory") or "Unspecified"),
   "list":src["list"],"officialSource":"JGSA3_WORK_MONITOR",
   "status":str(src.get("status") or mis.get("status") or "").upper(),
   "asDate":str(src.get("asDate") or mis.get("asDate") or mis.get("asSanctionDate") or ""),
   "tsDate":str(src.get("tsDate") or mis.get("tsDate") or mis.get("tsSanctionDate") or ""),
   "sanction":num(src.get("sanction") or mis.get("sanction")),
   "wageSanction":num(src.get("wageSanction") or mis.get("wageSanction")),
   "materialSanction":num(src.get("materialSanction") or mis.get("materialSanction")),
   "bookedWage":num(src.get("bookedWage") or mis.get("overallBookedWage") or mis.get("bookedWage")),
   "bookedMaterial":num(src.get("bookedMaterial") or mis.get("overallBookedMaterial") or mis.get("bookedMaterial")),
   "booked":num(src.get("booked") or mis.get("overallBooked") or mis.get("booked"))
  })
 result={"verified":True,"campaign":"JGSA 3.0","officialDate":data["officialDate"],"source":data["source"],"sourceLabel":data["sourceLabel"],"basis":"Old/Pre-Abhiyan and New/Current membership comes only from explicit official JGSA 3.0 Work Monitor groups; JGSA 2.0 and inferred non-/YD/ rows are excluded.","detailWorkCount":len(output),"oldWorkCount":sum(r["list"]=="PRE_ABHIYAN" for r in output),"newWorkCount":sum(r["list"]=="CURRENT_JGSA3" for r in output),"rows":output}
 extra_path=ROOT/"jgsa-work-monitor-extra.js";extra=extra_path.read_text(encoding="utf-8") if extra_path.is_file() else ""
 tmp=OUT.with_suffix(".tmp");tmp.write_text("window.JGSA3_WORK_MONITOR="+json.dumps(result,ensure_ascii=False,separators=(",",":"))+";\n"+extra+"\n",encoding="utf-8");tmp.replace(OUT)
 print("SUCCESS: official JGSA 3.0 monitor",result["oldWorkCount"],"Old and",result["newWorkCount"],"New works")
if __name__=="__main__":main()
