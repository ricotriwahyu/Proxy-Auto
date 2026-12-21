"""Collect public list files without connecting to the listed endpoints."""

import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from http.client import HTTPException
from ipaddress import IPv4Address
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

PROTOCOLS = ('http', 'https', 'socks4', 'socks5')
MAX_AGE = 3600
MAX_BYTES = 8 * 1024 * 1024
ENDPOINT = re.compile(r'(?:(http|https|socks4|socks5)://)?([0-9.]{7,15}):([0-9]{1,5})')
FETCH_ERRORS = (OSError, HTTPException, ValueError, ElementTree.ParseError)

# A dated publication is weaker evidence than a per-endpoint check.
# Only providers documenting checks are eligible for the recent publication list.
PLAIN = {f'{p}.txt': p for p in ('http', 'socks4', 'socks5')}
SOURCES = {
    'proxyscrape/free-proxy-list': ('main', 'checked', {'proxies/all/data.json': 'json'}),
    'monosans/proxy-list': ('main', 'published', {'proxies/all.txt': None}),
    'iplocate/free-proxy-list': ('main', 'published', {'all-proxies.txt': None}),
    'proxifly/free-proxy-list': ('main', 'published', {'proxies/all/data.txt': None}),
    'roosterkid/openproxylist': ('main', 'published', {
        'HTTPS_RAW.txt': 'http', 'SOCKS4_RAW.txt': 'socks4', 'SOCKS5_RAW.txt': 'socks5',
    }),
    'vakhov/fresh-proxy-list': ('master', 'published', {**PLAIN, 'https.txt': 'http'}),
    'TheSpeedX/PROXY-List': ('master', 'raw', PLAIN),
    'ALIILAPRO/Proxy': ('main', 'raw', PLAIN),
    'mmpx12/proxy-list': ('master', 'raw', {'proxies.txt': None}),
    'hookzof/socks5_list': ('master', 'raw', {'proxy.txt': 'socks5'}),
    'zloi-user/hideip.me': ('main', 'raw', {**PLAIN, 'https.txt': 'https', 'connect.txt': 'http'}),
    'sunny9577/proxy-scraper': ('master', 'raw', {
        f'generated/{p}_proxies.txt': p for p in ('http', 'socks4', 'socks5')
    }),
}


def fetch(url):
    request = Request(url, headers={'User-Agent': 'Proxy-Auto/1.0'})
    with urlopen(request, timeout=15) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('file too large')
    return data.decode('utf-8-sig')


def endpoint(line, default=None):
    match = ENDPOINT.fullmatch(line.strip().lower())
    if not match:
        return None
    protocol, host, port = match.groups()
    protocol = protocol or default
    if protocol not in PROTOCOLS or not 1 <= int(port) <= 65535:
        return None
    try:
        ip = IPv4Address(host)
    except ValueError:
        return None
    if ip.is_global and not ip.is_multicast and not ip.is_reserved:
        return f'{protocol}://{ip}:{int(port)}'
    return None


def parse(text, kind, country_suffix=False):
    if kind == 'json':
        rows = json.loads(text)
        if not isinstance(rows, list):
            raise ValueError('expected list')
        for row in rows:
            if not isinstance(row, dict) or row.get('username') or row.get('password'):
                continue
            proxy = endpoint(f"{row.get('protocol')}://{row.get('ip')}:{row.get('port')}")
            if proxy:
                ts = row.get('last_checked')
                yield proxy, ts if type(ts) in (int, float) else None
    else:
        for line in text.splitlines():
            if country_suffix:
                line = line.rsplit(':', 1)[0] if line.count(':') == 2 else line
            proxy = endpoint(line, kind)
            if proxy:
                yield proxy, None


def snapshot(repo, branch):
    feed = fetch(f'https://github.com/{repo}/commits/{branch}.atom')
    entry = ElementTree.fromstring(feed).find('{*}entry')
    if entry is None:
        raise ValueError('empty feed')
    sha = entry.findtext('{*}id', '').rsplit('/', 1)[-1]
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('invalid commit')
    stamp = datetime.fromisoformat(entry.findtext('{*}updated', ''))
    if not stamp.tzinfo:
        raise ValueError('missing timezone')
    return sha, stamp.timestamp()


def download(repo):
    branch, mode, files = SOURCES[repo]
    ref, published = branch, None
    errors = []
    if mode == 'published':
        try:
            ref, published = snapshot(repo, branch)
        except FETCH_ERRORS as exc:
            errors.append(f'feed: {type(exc).__name__}')
    entries = []
    for path, kind in files.items():
        try:
            data = fetch(f'https://raw.githubusercontent.com/{repo}/{ref}/{path}')
            entries.extend(parse(data, kind, repo == 'zloi-user/hideip.me'))
        except FETCH_ERRORS as exc:
            errors.append(f'{path}: {type(exc).__name__}')
    return repo, published, entries, errors


def utc(ts):
    return datetime.fromtimestamp(ts, UTC).isoformat(timespec='seconds').replace('+00:00', 'Z')


def fresh(ts, now):
    return ts is not None and 0 <= now - ts <= MAX_AGE


def aggregate(results, now):
    candidates, recent, live, sources = set(), set(), {}, {}
    for repo, published, entries, errors in results:
        proxies = {proxy for proxy, _ in entries}
        candidates.update(proxies)
        sources[repo] = {'count': len(proxies), 'errors': errors}
        if published is not None:
            sources[repo]['published_at'] = utc(published)
            if fresh(published, now):
                recent.update(proxies)
        for proxy, checked in entries:
            if fresh(checked, now) and (proxy not in live or checked > live[proxy][0]):
                live[proxy] = (checked, repo)
    if not live:
        raise ValueError('No fresh individual checks. Previous snapshot retained.')
    return candidates, recent, live, sources


def write_list(path, items):
    with path.open('w', encoding='utf-8', newline='\n') as f:
        f.writelines(item + '\n' for item in sorted(items))


def publish(results, now, root=Path('.')):
    candidates, recent, live, sources = aggregate(results, now)
    out, downloads = root / 'proxies', root / 'downloads'
    out.mkdir(exist_ok=True)
    downloads.mkdir(exist_ok=True)
    write_list(downloads / 'all.txt', candidates)
    corroborated = recent.intersection(live)
    write_list(out / 'corroborated.txt', corroborated)
    write_list(out / 'recent.txt', recent.difference(live))
    write_list(out / 'live.txt', live)
    counts = {}
    for protocol in PROTOCOLS:
        prefix = protocol + '://'
        items = [p.removeprefix(prefix) for p in live if p.startswith(prefix)]
        counts[protocol] = len(items)
        write_list(out / f'{protocol}.txt', items)
    with (out / 'checks.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['proxy', 'checked_at', 'source'])
        for proxy, (ts, repo) in sorted(live.items()):
            writer.writerow([proxy, utc(ts), repo])
    report = {
        'generated_at': utc(now), 'max_age_seconds': MAX_AGE,
        'all': len(candidates), 'recent_only': len(recent) - len(corroborated),
        'live': len(live), 'corroborated': len(corroborated),
        'live_by_protocol': counts, 'sources': sources,
    }
    summary = json.dumps(report, indent=2, allow_nan=False)
    (out / 'stats.json').write_text(summary + '\n', encoding='utf-8')
    print(summary)


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(download, SOURCES))
    publish(results, datetime.now(UTC).timestamp())
