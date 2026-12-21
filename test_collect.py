import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from collect import aggregate, download, endpoint, parse, publish


class ProxyTests(unittest.TestCase):
    def test_only_public_endpoints_without_credentials(self):
        for invalid in ['127.0.0.1:80', '10.0.0.1:3128', '169.254.169.254:80',
                        '239.1.2.3:80', '8.8.8.8:65536', '8.8.8.8:0', 'user:pwd@8.8.8.8:80',
                        '8.8.8.8:80/path', '999.1.1.1:1', 'ftp://8.8.8.8:80']:
            with self.subTest(invalid=invalid):
                self.assertIsNone(endpoint(invalid, 'http'))
        self.assertEqual(endpoint(' SOCKS5://8.8.8.8:01080 '), 'socks5://8.8.8.8:1080')

    def test_freshness_and_deduplication_by_protocol(self):
        row = {'ip': '8.8.8.8', 'port': 80, 'protocol': 'http'}
        data = [dict(row, last_checked=t) for t in (6400, 9900, 10001)]
        data += [dict(row, port=81, last_checked=6399), dict(row, port=82),
                 dict(row, port=83, last_checked=10001), dict(row, protocol='socks5', last_checked=6400)]
        entries = list(parse(json.dumps(data), 'json'))
        candidates, recent, live, _ = aggregate([
            ('checked', None, entries, []),
            ('published', 9999, list(parse('8.8.8.8:80\n8.8.8.8:82', 'http')), []),
            ('old', 6399, [('http://8.8.8.8:84', None)], []),
        ], 10000)
        self.assertEqual(len(candidates), 6)
        self.assertEqual(live, {'http://8.8.8.8:80': (9900, 'checked'),
                                'socks5://8.8.8.8:80': (6400, 'checked')})
        self.assertEqual(recent, {'http://8.8.8.8:80', 'http://8.8.8.8:82'})

    def test_corroboration_requires_fresh_publication_and_matching_protocol(self):
        http, socks = 'http://8.8.8.8:80', 'socks5://8.8.8.8:80'
        other = 'http://8.8.8.8:81'
        with TemporaryDirectory() as tmp, patch('builtins.print'):
            root = Path(tmp)
            publish([('checks', None, [(http, 9900), (socks, 9900)], []),
                     ('fresh', 9900, [(http, None), (other, None)], []),
                     ('stale', 1000, [(socks, None)], [])], 10000, root)
            self.assertEqual((root / 'proxies/corroborated.txt').read_text(), http + '\n')
            self.assertEqual((root / 'proxies/recent.txt').read_text(), other + '\n')

    def test_missing_feed_does_not_imply_recent_check(self):
        with patch('collect.fetch', side_effect=[TimeoutError(), 'http://8.8.8.8:80']):
            _, published, entries, errors = download('monosans/proxy-list')
        self.assertIsNone(published)
        self.assertTrue(errors)
        self.assertEqual(entries, [('http://8.8.8.8:80', None)])

    def test_failed_update_preserves_previous_snapshot(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            results = [('test', None, [('http://8.8.8.8:80', 1000)], [])]
            with patch('builtins.print'):
                publish(results, 1010, root)
            with self.assertRaises(ValueError):
                publish(results, 5000, root)
            self.assertEqual((root / 'proxies/live.txt').read_text(), 'http://8.8.8.8:80\n')
            self.assertEqual((root / 'proxies/http.txt').read_text(), '8.8.8.8:80\n')
