import json
from pathlib import Path
import tempfile
import unittest

from datetime import date

from update_jgsa3_rankings import DISTRICTS, parse_rankings, update_snapshot

DAY = date(2026, 12, 5)


def ranking_html(day=DAY, blocks=tuple(DISTRICTS), heading='Jal Ganga 3.0', score_header='Score / 100'):
    rows = ''.join(f'<tr><td>{i}</td><td>{block}</td><td>7{i}.25</td></tr>'
                   for i, block in enumerate(blocks, 1))
    return (f'<h1>{heading}</h1><input name="date" value="{day}">'
            f'<table><tr><th>Rank</th><th>Janpad</th><th>{score_header}</th></tr>{rows}</table>')


class RankingSnapshotTests(unittest.TestCase):
    def test_requires_explicit_100_point_scope_and_requested_date(self):
        for page in (ranking_html(heading='Jal Ganga 2.0'), ranking_html(score_header='Score / 10'),
                     ranking_html(day=date(2026, 12, 4)), ranking_html(blocks=tuple(DISTRICTS)[:-1]),
                     ranking_html(blocks=(*tuple(DISTRICTS)[:-1], 'MAIHAR')),
                     ranking_html().replace('71.25', '101')):
            with self.subTest(page=page[:140]), self.assertRaises(ValueError):
                parse_rankings(page, DAY)

    def test_rolls_forward_once_and_rejects_older_data(self):
        old_date = date(2026, 12, 4)
        older = parse_rankings(ranking_html(day=old_date), old_date)
        current = parse_rankings(ranking_html(), DAY)
        self.assertEqual(sum(row['district'] == 'SATNA' for row in current['rows']), 5)
        self.assertEqual(sum(row['district'] == 'MAIHAR' for row in current['rows']), 3)
        with tempfile.TemporaryDirectory() as workdir:
            output = Path(workdir) / 'rankings.json'
            update_snapshot(older, output)
            update_snapshot(current, output)
            update_snapshot(current, output)
            expected = output.read_bytes()
            self.assertEqual(json.loads(expected), {'current': current, 'previous': older})
            with self.assertRaises(ValueError):
                update_snapshot(older, output)
            self.assertEqual(output.read_bytes(), expected)


if __name__ == '__main__':
    unittest.main()
