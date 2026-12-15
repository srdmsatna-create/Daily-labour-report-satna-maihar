#!/usr/bin/env python3
"""Fetch Old/Pre-Abhiyan and New works only from the official JGSA 3.0 Work Monitor."""
import json, os, re, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"data"/"jgsa3-official-works-latest.json"
IST=ZoneInfo("Asia/Kolkata")
TODAY=datetime.now(IST).strftime("%Y-%m-%d")
BASE=os.environ.get("JGSA3_WORK_MONITOR_URL","https://jgsa.nregsmp.org/works.php?district=1712").strip()
OLD=re.compile(r"pre[ -]?abhiyaan|pre[ -]?abhiyan|old works?|पूर्व.?अभियान",re.I)
NEW=re.compile(r"new works?|current jgsa ?3(?:\.0)?|नए कार्य|वर्तमान.*3(?:\.0)?",re.I)
BAD=re.compile(r"jgsa ?2(?:\.0)?|jsjb ?2(?:\.0)?",re.I)
ELIGIBLE_STATUS={"ONGOING","COMPLETED","PHYSICALLY COMPLETED"}
WATER_SCOPE=re.compile(r"category\s*1|water.?related works? for water security|जल.*सुरक्षा",re.I)

def norm(v): return " ".join(str(v or "").split())
def key(v): return re.sub(r"[^a-z0-9]+","",norm(v).lower())
def get(url):
 req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36","Accept":"text/html,application/xhtml+xml"})
 try:
  with urllib.request.urlopen(req,timeout=180) as r:
   body=r.read()
   if r.status!=200 or len(body)<500: raise RuntimeError("official JGSA Works returned an empty response")
   return body
 except Exception as direct_error:
  # The official server may reject urllib/HTTP2 while the same URL opens in
  # Chrome. Daily BAT therefore retries through the user's installed browser.
  try:
   from playwright.sync_api import sync_playwright
   with sync_playwright() as p:
    browser=None
    for channel in ("chrome","msedge",None):
     try:
      browser=p.chromium.launch(headless=True,**({"channel":channel} if channel else {}));break
     except Exception:continue
    if browser is None:raise RuntimeError("Chrome/Edge launch failed")
    page=browser.new_page(viewport={"width":1920,"height":1080})
    response=page.goto(url,wait_until="networkidle",timeout=180000)
    if response and response.status>=400:raise RuntimeError("browser HTTP "+str(response.status))
    page.wait_for_selector("table",timeout=120000)
    body=page.content().encode("utf-8");browser.close()
    if len(body)<500:raise RuntimeError("browser returned empty JGSA Works page")
    return body
  except Exception as browser_error:
   raise RuntimeError("direct fetch failed ("+str(direct_error)+"); Chrome fallback failed ("+str(browser_error)+")")
def pick(row,*names):
 d={key(k):v for k,v in row.items()}
 for n in names:
  if key(n) in d and norm(d[key(n)]): return norm(d[key(n)])
 return ""
def number(v):
 s=re.sub(r"[^0-9.\-]","",str(v or "").replace(",",""))
 try:return float(s or 0)
 except ValueError:return 0.0
def table_context(table):
 bits=[]
 cap=table.xpath("./caption//text()");bits+=cap
 node=table
 for _ in range(6):
  prev=node.xpath("preceding-sibling::*[self::h1 or self::h2 or self::h3 or self::h4 or self::div][1]")
  if prev: bits+=prev[0].xpath(".//text()")
  parent=node.getparent()
  if parent is None:break
  node=parent
 return norm(" ".join(bits))
def group_of(row,context):
 explicit=pick(row,"Kind","Group","List","Component","Campaign Component","अभियान घटक","कार्य समूह")
 text=explicit+" "+context
 if BAD.search(text):return ""
 if OLD.search(text):return "PRE_ABHIYAN"
 if NEW.search(text):return "CURRENT_JGSA3"
 return ""
def main():
 parsed=urllib.parse.urlparse(BASE)
 query=urllib.parse.parse_qs(parsed.query);explicit_date="date" in query
 requested_date=query.get("date",[TODAY])[0]
 try: snapshot_date=datetime.strptime(requested_date,"%Y-%m-%d")
 except ValueError: raise RuntimeError("invalid official JGSA snapshot date: "+requested_date)
 dated=BASE
 sep="&" if "?" in dated else "?"
 if "date=" not in dated:dated+=sep+urllib.parse.urlencode({"date":TODAY})
 body=None;url=None;errors=[]
 for candidate in dict.fromkeys((dated,BASE)):
  try:
   body=get(candidate);url=candidate;break
  except Exception as exc:errors.append(candidate+": "+str(exc))
 if body is None:raise RuntimeError("official JGSA 3.0 Work Monitor unavailable; "+"; ".join(errors))
 doc=html.fromstring(body)
 page_text=norm(" ".join(doc.xpath("//body//text()")))
 date_tokens=set(re.findall(r"(?:20\\d{2}[-/]\\d{2}[-/]\\d{2}|\\d{2}[-/]\\d{2}[-/]20\\d{2})",page_text))
 requested_alt={requested_date,snapshot_date.strftime("%d-%m-%Y"),snapshot_date.strftime("%d/%m/%Y")}
 if date_tokens and not (date_tokens & requested_alt):
  if explicit_date:raise RuntimeError("official Work Monitor does not match requested snapshot "+requested_date+": "+", ".join(sorted(date_tokens)))
  parsed_dates=[]
  for token in date_tokens:
   for form in ("%Y-%m-%d","%Y/%m/%d","%d-%m-%Y","%d/%m/%Y"):
    try:parsed_dates.append(datetime.strptime(token,form));break
    except ValueError:pass
  available=[d for d in parsed_dates if d.date()<=datetime.now(IST).date()]
  if not available:raise RuntimeError("official Works page has no usable snapshot date: "+", ".join(sorted(date_tokens)))
  snapshot_date=max(available)
 rows=[]
 for table in doc.xpath("//table"):
  heads=[norm(" ".join(x.xpath(".//text()"))) for x in table.xpath(".//thead//th")]
  if not heads:
   first=table.xpath(".//tr[1]/*[self::th or self::td]")
   heads=[norm(" ".join(x.xpath(".//text()"))) for x in first]
  if not heads:continue
  context=table_context(table)
  trs=table.xpath(".//tbody/tr") or table.xpath(".//tr[position()>1]")
  for tr in trs:
   cells=[norm(" ".join(x.xpath(".//text()"))) for x in tr.xpath("./th|./td")]
   if len(cells)<2:continue
   row=dict(zip(heads,cells));group=group_of(row,context)
   if not group:continue
   joined=" ".join(cells)
   if BAD.search(joined):continue
   status=pick(row,"Status","Work Status","कार्य स्थिति").upper()
   if status not in ELIGIBLE_STATUS:continue
   scheme_scope=pick(row,"VB-G RAM G Category","Scheme Category","Work Category Group","योजना श्रेणी")
   if scheme_scope and not WATER_SCOPE.search(scheme_scope):continue
   work_cell=pick(row,"Work","Work Name","कार्य")
   code=pick(row,"Work Code","कार्य कोड","Code")
   if not code:
    match=re.search(r"\b\d{10,}/[A-Z]{2}/(?:VB|MGNREGS)/[A-Z]{2}/\d+\b",work_cell,re.I)
    code=match.group(0) if match else ""
   janpad=pick(row,"Block","Janpad","जनपद","ब्लॉक").upper()
   district=pick(row,"District","जिला").upper()
   if not district:district="MAIHAR" if janpad in {"AMARPATAN","MAIHAR","RAMNAGAR"} else "SATNA"
   if district not in {"SATNA","MAIHAR"}:continue
   sanctioned=number(pick(row,"Sanctioned (₹L)","Sanctioned ₹L","Sanction Cost","Total Sanction","Sanctioned Amount","स्वीकृत राशि"))
   spent=number(pick(row,"Spent (₹L)","Spent ₹L","Total Booked","Booked Amount","Expenditure"))
   if any("₹L" in h or "₹ L" in h for h in heads):sanctioned*=100000;spent*=100000
   rows.append({
    "code":code,"district":district,
    "janpad":janpad,
    "panchayat":pick(row,"Gram Panchayat","GP","ग्राम पंचायत"),
    "engineer":pick(row,"Sub Engineer","Engineer","उपयंत्री") or "Unmapped",
    "workName":re.sub(re.escape(code)+r".*$","",work_cell,flags=re.I).strip() if code else work_cell,
    "workType":pick(row,"Work group","Work Type","Type of Work","कार्य प्रकार","Category") or "Unmapped",
    "status":status,
    "startDate":pick(row,"Work Start Date","Start Date","कार्य प्रारंभ दिनांक"),
    "takenUpDate":pick(row,"Taken Up Date","Work Taken Up Date","लिया गया दिनांक"),
    "list":group,"sanction":sanctioned,
    "wageSanction":number(pick(row,"Wage Sanction","Labour Sanction")),
    "materialSanction":number(pick(row,"Material Sanction")),
    "bookedWage":number(pick(row,"Booked Wage","Wage Expenditure")),
    "bookedMaterial":number(pick(row,"Booked Material","Material Expenditure")),
    "booked":spent
   })
 if not rows:raise RuntimeError("official page did not expose explicit JGSA 3.0 Old/New work groups; previous verified snapshot retained")
 groups={r["list"] for r in rows}
 if groups!={"PRE_ABHIYAN","CURRENT_JGSA3"}:raise RuntimeError("both official Pre-Abhiyan and New Work lists were not returned")
 if not any(r["code"] for r in rows):raise RuntimeError("official Work Monitor rows have no work codes")
 data={"verified":True,"campaign":"JGSA 3.0","campaignStart":"2026-11-15","campaignEnd":"2027-06-30","officialDate":snapshot_date.strftime("%d-%m-%Y"),"fetchedAt":datetime.now(IST).isoformat(),"source":url,"sourceLabel":"Official JGSA 3.0 Works — explicit Pre-Abhiyan and New Work groups","eligibility":"VB-G RAM G Category 1 water-security works; Ongoing, Completed or Physically Completed only","preAbhiyanBasis":"Fixed official list: Ongoing on 14-11-2026 plus works started 08-11-2026 to 14-11-2026","newWorksBasis":"Other official works taken up during JGSA 3.0 from 15-11-2026","budgetExpenditureExclusions":["Gully Plug","Recharge Pit","Retaining Wall","Loose Boulder Structure"],"rows":rows}
 OUT.parent.mkdir(parents=True,exist_ok=True);tmp=OUT.with_suffix(".tmp")
 tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8");tmp.replace(OUT)
 print("SUCCESS: official JGSA 3.0 works",sum(r["list"]=="PRE_ABHIYAN" for r in rows),"Pre-Abhiyan and",sum(r["list"]=="CURRENT_JGSA3" for r in rows),"New")
if __name__=="__main__":main()
