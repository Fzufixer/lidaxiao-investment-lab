"""Read published WorkBuddy column transcripts. No persistent browser profile."""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

HOST = 'https://qunyou.app.workbuddy.host'
CONFIG = Path.home() / '.config/lidaxiao-investment-lab/column.url'
CST = timezone(timedelta(hours=8))


def source():
    value = os.getenv('LIDAXIAO_COLUMN_URL') or (
        CONFIG if CONFIG.exists() else Path(__file__).resolve().parents[1] / 'references/column.url'
    ).read_text().strip()
    url = urlsplit(value)
    code = parse_qs(url.query).get('sharecode', [''])[0]
    if (url.scheme != 'https' or url.netloc != HOST[8:] or
            url.path != '/column.html' or not re.fullmatch('[a-zA-Z0-9_-]+', code)):
        raise ValueError('invalid column')
    version = parse_qs(url.query).get('v', [''])[0]
    params = {'v': version} if version.isdigit() else {}
    return urlencode({'sharecode': code}), urlencode(dict(params, sharecode=code))


def select(rows, end, days, latest):
    valid = {}
    if not isinstance(rows, list):
        raise ValueError('invalid index')
    for row in rows:
        if row['status'] != 'published':
            continue
        day = date.fromisoformat(row['live_date'])
        if day <= end and re.fullmatch('[a-zA-Z0-9_-]+', row['id']):
            valid[row['id']] = row
    ordered = sorted(valid.values(), key=lambda x: x['live_date'], reverse=True)
    newest = ordered[0]['live_date'] if ordered else None
    if latest and newest:
        end = date.fromisoformat(newest)
    start = end - timedelta(days=days - 1)
    return newest, [r for r in ordered if r['live_date'] >= start.isoformat()]


def attach(row, article):
    if any(row[k] != article[k] for k in ('id', 'title', 'live_date')):
        raise ValueError('article changed')
    blocks = article['content_blocks']
    if not blocks or not all(isinstance(b['x'], str) for b in blocks):
        raise ValueError('missing paragraphs')
    parts = [b['x'].strip() for b in blocks]
    size = sum(len(x) for x in parts)
    if not size or size < int(row.get('char_count') or 0) * 0.8:
        raise ValueError('possibly truncated')
    row.update(coverage='full', paragraphs=parts)


def read_all(rows, query):
    client = build_opener(HTTPCookieProcessor())
    html = client.open(HOST + '/column.html?' + query, timeout=60).read().decode()
    key = re.search(r"""publishableKey\s*:\s*['"](wbpk_[\w-]+)['"]""", html)
    if not key:
        raise ValueError('column unavailable')
    for row in rows:
        url = (HOST + '/.cloud/database/rest/manuscripts?select=id,title,live_date,content_blocks'
               '&status=eq.published&id=eq.' + row['id'])
        req = Request(url, headers={'x-wb-webapp-access-key': key[1]})
        try:
            with client.open(req, timeout=60) as response:
                article, = json.load(response)
            attach(row, article)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            row['error'] = type(exc).__name__ + str(getattr(exc, 'code', ''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--date', type=date.fromisoformat)
    mode.add_argument('--latest', action='store_true')
    parser.add_argument('--days', type=int, choices=range(1, 32), default=1)
    parser.add_argument('--list', action='store_true', help='index only')
    args = parser.parse_args()
    end = args.date or datetime.now(CST).date()
    try:
        query, page_query = source()
        with urlopen(HOST + '/snap/column.json?' + query, timeout=60) as resp:
            newest, rows = select(json.load(resp), end, args.days, args.latest)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit('专栏读取失败，请检查网络、分享链接及配置。' + type(exc).__name__)
    keys = ('id', 'title', 'live_date', 'submitter_name', 'topics', 'summary', 'char_count')
    items = [dict({k: r.get(k) for k in keys}, coverage='index') for r in rows]
    for item in items:
        title_date = re.search(r'\d{4}-\d{2}-\d{2}', item['title'])
        if title_date and title_date[0] != item['live_date']:
            item['date_conflict'] = title_date[0]
    result = dict(as_of=datetime.now(CST).isoformat(), latest_available=newest, items=items)
    if items and not args.list:
        try:
            read_all(items, page_query)
        except (OSError, ValueError) as exc:
            result['error'] = '正文加载失败，请核对专栏可用性。' + type(exc).__name__
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not args.list and any(i['coverage'] != 'full' for i in items):
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
