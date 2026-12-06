#!/usr/bin/env python3
"""Fail-closed official JGSA 3.0 work-detail discovery."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'jgsa3-work-monitor-data.js';HOME='https://jgsa.nregsmp.org/?district=1712'
def main():
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True);p=b.new_page(user_agent='Mozilla/5.0 Chrome/128 Safari/537.36');p.goto(HOME,wait_until='domcontentloaded',timeout=90000)
  links=p.locator('a').evaluate_all("els=>els.map(a=>({t:(a.innerText||'').trim(),h:a.href})).filter(x=>/work|monitor|कार्य/i.test(x.t))");b.close()
 if not links:raise RuntimeError('Official JGSA portal did not expose a Work Monitor link')
 raise RuntimeError('Official Work Monitor schema is not verified; no guessed rows written')
if __name__=='__main__':main()
