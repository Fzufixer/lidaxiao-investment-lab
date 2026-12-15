import unittest
from datetime import date
from unittest.mock import patch

import live


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id='a', title='测试', live_date='2026-12-14', status='published')
        self.today = date(2026, 12, 15)

    def test_no_silent_fallback(self):
        self.assertEqual(live.select([self.row], self.today, 1, False), ('2026-12-14', []))

    def test_same_day_and_duplicates(self):
        rows = [self.row, self.row, dict(self.row, id='b'),
                dict(self.row, id='c', status='pending')]
        self.assertEqual(len(live.select(rows, self.today, 1, True)[1]), 2)

    def test_range(self):
        rows = [self.row, dict(self.row, id='b', live_date='2026-12-13')]
        self.assertEqual(live.select(rows, self.today, 2, False)[1], [self.row])

    def test_full(self):
        live.attach(self.row, dict(self.row, content_blocks=[{'x': '标题'}, {'x': '内容'}]))
        self.assertEqual(self.row['paragraphs'], ['标题', '内容'])

    def test_truncation_or_mismatch(self):
        self.row.update(char_count=100)
        for article in [dict(self.row, content_blocks=[{'x': '短'}]), dict(self.row, id='b')]:
            with self.assertRaises(ValueError):
                live.attach(self.row, article)

    @patch.dict('os.environ', LIDAXIAO_COLUMN_URL='https://example.com/column.html?sharecode=x')
    def test_invalid_host(self):
        with self.assertRaises(ValueError):
            live.source()
