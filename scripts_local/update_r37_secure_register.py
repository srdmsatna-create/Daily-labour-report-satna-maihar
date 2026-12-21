"""Refresh FY-wide SECURE register counts for the R-3.7 dashboard."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
import time

from update_secure_ts import Client, EXPECTED, FY, IST

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'data' / 'r37-secure-register.json'


class BrowserClient:
    """SECURE fallback for hosts where the public page rejects urllib (401)."""
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.browser = None
        for channel in ('chrome', 'msedge', None):
            try:
                self.browser = (self.pw.chromium.launch(channel=channel, headless=True)
                                if channel else self.pw.chromium.launch(headless=True))
                break
            except Exception:
                continue
        if self.browser is None:
            self.pw.stop()
            raise RuntimeError('SECURE register requires Chrome/Chromium')
        self.page = self.browser.new_page()
        self.page.goto('https://secure.dord.gov.in/reportv2/tsregister?mvsl=69',
                       wait_until='domcontentloaded', timeout=90000)
        return self

    def __exit__(self, *_):
        self.browser.close()
        self.pw.stop()

    def table(self, endpoint, expected_count=None, **extra):
        rows, total = [], None
        while total is None or len(rows) < total:
            params = dict(Scode='17', year=FY, draw='1', start=str(len(rows)),
                          length='1000', searchkey='', **{k: str(v) for k, v in extra.items()})
            payload = None
            for attempt in range(3):
                try:
                    payload = self.page.evaluate("""async ({endpoint,params}) => {
                      const token=document.querySelector('meta[name="_csrf"]')?.content;
                      const header=document.querySelector('meta[name="_csrf_header"]')?.content;
                      const headers={'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8',
                                     'X-Requested-With':'XMLHttpRequest'};
                      if(token&&header) headers[header]=token;
                      const response=await fetch('reports/'+endpoint,{method:'POST',headers,
                        body:new URLSearchParams(params),credentials:'same-origin'});
                      if(!response.ok) throw new Error('HTTP '+response.status);
                      return await response.json();
                    }""", {'endpoint': endpoint, 'params': params})
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(attempt + 1)
            page = payload.get('data')
            count = int(payload.get('recordsFiltered', -1))
            if not isinstance(page, list) or count < 0:
                raise ValueError('Invalid SECURE browser response: ' + endpoint)
            if total is not None and total != count:
                raise ValueError('SECURE register changed during pagination')
            total = count
            rows.extend(page)
            if expected_count is not None and len(rows) == expected_count:
                break
            if not page or len(rows) >= total:
                break
        return rows


def collect_register(kind, client=None):
    client = client or Client()
    column = f'current_{kind}count'
    blocks = client.table(f'{kind}registerbk', Dcode='1712')
    expected = {str(b['bcode']): int(b[column]) for b in blocks}
    if set(expected) != set(EXPECTED):
        raise ValueError(f'Incomplete {kind.upper()} block register')
    gps = {}
    for block, (_, _, size) in EXPECTED.items():
        rows = client.table(f'{kind}registerpt', expected_count=size, Bcode=block)
        counts = {}
        for row in rows:
            code = str(row['pcode'])
            count = int(row[column] or 0)
            if not code.startswith(block) or code in counts or count < 0:
                raise ValueError(f'Invalid {kind.upper()} GP register: {code}')
            counts[code] = {'gp': row['pname'], 'count': count,
                            'works': int(row['totalnrega']) if str(row.get('totalnrega') or '').strip() else None}
        if len(counts) != size or sum(r['count'] for r in counts.values()) != expected[block]:
            raise ValueError(f'{kind.upper()} GP totals differ from block {block}')
        gps.update(counts)
    return gps


def collect():
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            ts, admin = pool.map(collect_register, ('ts', 'as'))
    except Exception as direct_error:
        print('SECURE direct reader failed; using verified browser fallback: '
              + str(direct_error), flush=True)
        with BrowserClient() as client:
            ts = collect_register('ts', client)
            admin = collect_register('as', client)
    if ts.keys() != admin.keys():
        raise ValueError('SECURE TS and AS GP coverage differs')
    for code, row in ts.items():
        if row['count'] < admin[code]['count'] or row['works'] is None or row['works'] < row['count']:
            raise ValueError(f'Unreconciled SECURE Works/TS/AS for GP {code}; prior verified snapshot retained')
    return {
        'fy': FY,
        'updatedAt': datetime.now(IST).isoformat(),
        'gps': [{
            'code': code, 'gp': row['gp'], 'works': row['works'],
            'ts': row['count'], 'as': admin[code]['count'],
        } for code, row in sorted(ts.items())],
    }


if __name__ == '__main__':
    data = collect()
    tmp = OUTPUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    tmp.replace(OUTPUT)
    print(f"SECURE R-3.7: {len(data['gps'])} GPs verified", flush=True)

