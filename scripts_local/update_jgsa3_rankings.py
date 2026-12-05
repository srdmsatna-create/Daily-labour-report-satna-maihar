"""Refresh the verified 100-point JGSA 3.0 block rankings for SRDM."""
import argparse
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import tempfile

from bs4 import BeautifulSoup
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'data/jgsa3-rankings.json'
PORTAL = 'https://jgsa.nregsmp.org/rankings.php'
IST = timezone(timedelta(hours=5, minutes=30))
DISTRICTS = {
    'MAJHGAWAN': 'SATNA', 'NAGOD': 'SATNA', 'RAMPUR BAGHELAN': 'SATNA',
    'SOHAWAL': 'SATNA', 'UNCHEHARA': 'SATNA', 'AMARPATAN': 'MAIHAR',
    'MAIHAR': 'MAIHAR', 'RAMNAGAR': 'MAIHAR',
}
ALIASES = {
    'UNCHAHARA': 'UNCHEHARA', 'MAJHAGAWAN': 'MAJHGAWAN',
    'मझगवां': 'MAJHGAWAN', 'मझगवाँ': 'MAJHGAWAN', 'नागौद': 'NAGOD',
    'रामपुर बघेलान': 'RAMPUR BAGHELAN', 'सोहावल': 'SOHAWAL',
    'उचेहरा': 'UNCHEHARA', 'उंचेहरा': 'UNCHEHARA', 'अमरपाटन': 'AMARPATAN',
    'मैहर': 'MAIHAR', 'रामनगर': 'RAMNAGAR',
}


def normalized(value):
    return ' '.join(value.replace('\u200b', '').split()).upper()


def source_url(day):
    return f'{PORTAL}?level=block&district=1712&date={day}'


def score(value):
    number = Decimal(str(value))
    if not number.is_finite() or not 0 <= number <= 100:
        raise ValueError(f'JGSA 3.0 score outside 0–100: {value}')
    return number


def validate_snapshot(snapshot):
    date.fromisoformat(snapshot['sourceDate'])
    if snapshot['source'] != source_url(snapshot['sourceDate']):
        raise ValueError('JGSA 3.0 source URL and date disagree')
    rows = snapshot['rows']
    if len(rows) != len(DISTRICTS) or {row['block'] for row in rows} != set(DISTRICTS):
        raise ValueError('JGSA 3.0 requires all eight Janpads exactly once')
    for row in rows:
        if row['district'] != DISTRICTS[row['block']] or type(row['rank']) is not int or row['rank'] < 1:
            raise ValueError(f"Invalid district or rank for {row['block']}")
        score(row['score'])


def parse_rankings(html, day):
    page = BeautifulSoup(html, 'html.parser')
    headings = ' '.join(tag.get_text(' ', strip=True) for tag in page.select('title, h1, h2, h3, caption'))
    if not re.search(r'\b3\s*\.\s*0\b', headings):
        raise ValueError('Official response is missing the JGSA 3.0 heading')
    dates = {day.isoformat(), day.strftime('%d-%m-%Y'), day.strftime('%d/%m/%Y'),
             day.strftime('%d.%m.%Y')}
    date_controls = [tag.get('value', '') for tag in page.select('input[name="date"], select[name="date"] option[selected]')]
    if date_controls:
        date_matches = set(date_controls) <= dates
    else:
        date_matches = any(re.search(rf'(?<!\d){re.escape(value)}(?!\d)', headings) for value in dates)
    if not date_matches:
        raise ValueError(f'Official response did not confirm source date {day}')

    candidates = []
    for table in page.find_all('table'):
        table_rows = [row for row in table.find_all('tr') if row.find_parent('table') is table]
        for index, row in enumerate(table_rows):
            headers = [normalized(cell.get_text(' ', strip=True)) for cell in row.find_all('th', recursive=False)]
            rank = [i for i, h in enumerate(headers) if re.fullmatch(r'(?:OFFICIAL\s+)?RANK[.#]?|रैंक|क्रमांक', h)]
            block = [i for i, h in enumerate(headers) if re.fullmatch(r'(?:BLOCK|JANPAD)(?: NAME)?|जनपद(?: का नाम)?|विकासखंड', h)]
            marks = [i for i, h in enumerate(headers) if re.search(r'(?<!\d)100(?!\d)', h) and re.search(r'MARKS?|SCORE|अंक|स्कोर', h)]
            if len(rank) == len(block) == len(marks) == 1:
                candidates.append((table_rows[index + 1:], rank[0], block[0], marks[0]))
    if len(candidates) != 1:
        raise ValueError('Expected one official block ranking table with an explicit 100-point score column')

    table_rows, rank_column, block_column, score_column = candidates[0]
    rows = []
    for row in table_rows:
        cells = [cell.get_text(' ', strip=True) for cell in row.find_all('td', recursive=False)]
        if len(cells) <= max(rank_column, block_column, score_column):
            continue
        block = normalized(cells[block_column])
        block = ALIASES.get(block, block)
        if block not in DISTRICTS:
            continue
        marks = re.sub(r'\s*/\s*100\s*$', '', cells[score_column])
        rows.append({'district': DISTRICTS[block], 'block': block,
                     'rank': int(cells[rank_column]), 'score': format(score(marks), 'f')})

    snapshot = {'sourceDate': day.isoformat(), 'source': source_url(day), 'rows': rows}
    validate_snapshot(snapshot)
    return snapshot


def update_snapshot(snapshot, output=OUTPUT):
    validate_snapshot(snapshot)
    previous = None
    if output.exists():
        existing = json.loads(output.read_text(encoding='utf-8'))
        current = existing['current']
        validate_snapshot(current)
        if current['sourceDate'] > snapshot['sourceDate']:
            raise ValueError('An older ranking cannot replace the latest verified snapshot')
        previous = current if current['sourceDate'] < snapshot['sourceDate'] else existing.get('previous')
        if previous is not None:
            validate_snapshot(previous)
            if previous['sourceDate'] >= snapshot['sourceDate']:
                raise ValueError('Previous ranking date must precede the current source date')

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent, delete=False) as handle:
        staged = Path(handle.name)
        try:
            json.dump({'current': snapshot, 'previous': previous}, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
            handle.close()
            staged.replace(output)
        finally:
            staged.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', type=date.fromisoformat, default=datetime.now(IST).date())
    parser.add_argument('--html', type=Path, help='Saved HTML from the official rankings page for the specified date')
    args = parser.parse_args()
    try:
        if args.html:
            html = args.html.read_text(encoding='utf-8-sig')
        else:
            with requests.Session() as session:
                retry = Retry(total=1, backoff_factor=1, status_forcelist=(429, 502, 503, 504),
                              respect_retry_after_header=False)
                session.mount('https://', HTTPAdapter(max_retries=retry))
                response = session.get(source_url(args.date), timeout=(15, 25))
                response.raise_for_status()
                response.encoding = 'utf-8'
                html = response.text
        snapshot = parse_rankings(html, args.date)
        update_snapshot(snapshot)
    except (OSError, ValueError, KeyError, InvalidOperation, requests.RequestException) as exc:
        parser.exit(1, f'JGSA 3.0 ranking refresh failed. Previous verified data retained. {exc}\n')
    print(f'JGSA 3.0: verified eight official Janpad rankings for {snapshot["sourceDate"]}')


if __name__ == '__main__':
    main()
