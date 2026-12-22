"""Apply the verified 695-GP cluster/Sub Engineer master to Ek Bagiya data."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / 'gp-sector-engineer-master-01-11-2026.csv'


def key(value):
    return re.sub(r'[^A-Z0-9]', '', str(value or '').upper()).replace('SATNA', 'SOHAWAL')


def load_master():
    with MASTER.open(encoding='utf-8-sig', newline='') as source:
        rows = list(csv.DictReader(source))
    if len(rows) != 695 or len({r['GP_LGD_Code'] for r in rows}) != 695:
        raise ValueError('Verified mapping must contain 695 unique GPs')
    gp = {}
    cluster = {}
    for row in rows:
        owner = dict(
            district=row['District'].upper(), janpad=row['Janpad'].upper(),
            cluster=row['Sector'], engineer=row['Sub_Engineer'])
        cluster[key(row['Janpad']), key(row['Sector'])] = owner
        for name in (row['Gram_Panchayat'], row['GP_20Sep_Name']):
            gp[key(row['Janpad']), key(name)] = owner
    return gp, cluster


def arrays(text):
    decoder = json.JSONDecoder()
    found = {}
    spans = {}
    for name in ('UPYANTRI_ROWS', 'WORK_DETAILS'):
        marker = 'const ' + name + '='
        start = text.index(marker) + len(marker)
        value, length = decoder.raw_decode(text[start:])
        found[name] = value
        spans[name] = (start, start + length)
    return found, spans


def remap(path, gp, clusters):
    text = path.read_text(encoding='utf-8-sig')
    values, spans = arrays(text)
    missing = []
    for row in values['WORK_DETAILS']:
        owner = gp.get((key(row.get('Janpad')), key(row.get('Panchayat Name'))))
        if not owner:
            missing.append(str(row.get('Work Code') or row.get('Panchayat Name')))
            continue
        row.update(Zila=owner['district'], Janpad=owner['janpad'],
                   Upyantri=owner['engineer'], Cluster=owner['cluster'])
    for row in values['UPYANTRI_ROWS']:
        owner = clusters.get((key(row.get('Janpad')), key(row.get('Cluster'))))
        if not owner:
            missing.append(str(row.get('Janpad')) + '/' + str(row.get('Cluster')))
            continue
        row.update(Zila=owner['district'], Janpad=owner['janpad'],
                   Upyantri=owner['engineer'], Cluster=owner['cluster'])
        row['Engineer/Cluster'] = owner['engineer'] + ' / ' + owner['cluster']
    if missing:
        raise ValueError('Unmapped Ek Bagiya rows: ' + ', '.join(missing[:10]))
    for name in ('WORK_DETAILS', 'UPYANTRI_ROWS'):
        start, end = spans[name]
        text = text[:start] + json.dumps(values[name], ensure_ascii=False, separators=(',', ':')) + text[end:]
        # Reparse before the second replacement because the first changes offsets.
        if name == 'WORK_DETAILS':
            _, spans = arrays(text)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(text, encoding='utf-8')
    temp.replace(path)
    return len(values['WORK_DETAILS']), len(values['UPYANTRI_ROWS'])


def main():
    gp, clusters = load_master()
    for path in (ROOT / 'ek-bagiya/data.js', ROOT / 'ek-bagiya/dashboard.html'):
        works, groups = remap(path, gp, clusters)
        print(f'REMAPPED: {path.relative_to(ROOT)}: {works} works, {groups} cluster rows')


if __name__ == '__main__':
    main()
