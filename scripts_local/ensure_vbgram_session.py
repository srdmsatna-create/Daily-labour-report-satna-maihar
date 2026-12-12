"""Recover a VB-G RAM G browser session without asking for Enter.

If the signed report is refused, a normal Chromium window is opened.  The user
may complete the official login/CAPTCHA there.  The script detects successful
access, stores only portal cookies locally, closes the window and continues.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOST = 'vbgramgrep.dord.gov.in'
PROBE = os.environ.get('VBGRAM_AUTH_URL', '').strip() or (
    'https://vbgramgrep.dord.gov.in/VBGRAMG/dpc_sms_new.aspx?payload='
    'c_dCXx6L-IMkcEdlRICw87o-OWrumZUuTOVJCtXMwo49VCcKVJKknrfE_4qO0AT_WQTG3yWM7D1kNUU7DSpTx1H8j3SYUjwu3q4dQX_CfBdu4ni8Iou1EYozxNZb5rwNvD2JMp78Hx-qNCdsq3ux6X1MITBA5uUF3gtds07lUIHnl4ONcwgjtjtzvWYQ0UDGVInRFjvVbtwWWXI7s8-I3jU8QwBBMeYwU7dbbckRQbgR_S8b6XGjuQ6EwEUi4ba3pW06r3n-L-iVwCLbYfyloXs1UzJGGw9YBlOFBm-hlzE')
base = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'SRDM_DAILY_BACKUP'
state_file = base / 'vbgram_session.json'
profile = base / 'vbgram_browser_profile'


def usable(status, title, body):
    text = f'{title} {body}'
    return status < 400 and not re.search(r'unauthori[sz]ed|access denied|session expired|sign.?in|login', text, re.I)


def saved_cookie_header():
    try:
        data = json.loads(state_file.read_text(encoding='utf-8'))
        return '; '.join(f"{c['name']}={c['value']}" for c in data.get('cookies', [])
                         if c.get('domain', '').lstrip('.').endswith(HOST))
    except Exception:
        return ''


def probe_saved():
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36'}
    cookie = saved_cookie_header()
    if cookie:
        headers['Cookie'] = cookie
    try:
        with urllib.request.urlopen(urllib.request.Request(PROBE, headers=headers), timeout=90) as response:
            body = response.read(200000).decode('utf-8', 'ignore')
            return usable(response.status, '', body)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return False


def main():
    base.mkdir(parents=True, exist_ok=True)
    if probe_saved():
        print('VB-G RAM G session check: OK')
        return 0
    print('VB-G RAM G returned 401/403 or login page.')
    print('Opening official portal. Complete login/CAPTCHA in the opened window; no Enter is required here.')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(str(profile), headless=False, viewport={'width': 1360, 'height': 820})
        page = context.pages[0] if context.pages else context.new_page()
        response = page.goto(PROBE, wait_until='domcontentloaded', timeout=120000)
        deadline = time.time() + 900
        while time.time() < deadline:
            try:
                body = page.locator('body').inner_text(timeout=3000)[:12000]
                # After manual login Playwright's original navigation Response may
                # still be the old 401.  The live page content is authoritative.
                status = 200 if not re.search(r'unauthori[sz]ed|access denied|session expired|sign.?in|login', page.title()+' '+body, re.I) else (response.status if response else 401)
                if usable(status, page.title(), body):
                    cookies = [c for c in context.cookies() if c.get('domain', '').lstrip('.').endswith(HOST)]
                    if cookies:
                        temporary = state_file.with_suffix('.tmp')
                        temporary.write_text(json.dumps({'savedAt': time.time(), 'cookies': cookies}, ensure_ascii=False), encoding='utf-8')
                        temporary.replace(state_file)
                        print('VB-G RAM G authenticated session saved. Continuing automatically.')
                        context.close()
                        return 0
            except Exception:
                pass
            time.sleep(2)
        context.close()
    print('FAILED: portal login was not completed within 15 minutes; no report will be published as current.')
    return 3


if __name__ == '__main__':
    sys.exit(main())
