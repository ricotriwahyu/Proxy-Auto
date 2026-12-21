import subprocess
import unittest
from unittest.mock import patch

from check_proxy import check


class CheckTests(unittest.TestCase):
    @patch('check_proxy.subprocess.run')
    def test_https_response_and_failure_modes(self, run):
        proxy = 'http://8.8.8.8:80'
        run.return_value = subprocess.CompletedProcess([], 0, '204 0.125')
        self.assertEqual(check(proxy), 'Live: HTTPS 204 in 125 ms.')
        self.assertNotIn(proxy, run.call_args.args[0])
        run.return_value = subprocess.CompletedProcess([], 0, '302 0.011')
        self.assertIn('Failed', check(proxy))
        run.return_value = subprocess.CompletedProcess([], 60, '204 0.010')
        self.assertIn('Failed', check(proxy))
        run.side_effect = subprocess.TimeoutExpired([], 15)
        self.assertIn('timed out', check(proxy))

    @patch('check_proxy.subprocess.run')
    def test_rejects_invalid_proxy_before_network_access(self, run):
        for value in ['http://localhost:8888', 'http://127.0.0.1:8080', 'http://user:pass@8.8.8.8:80',
                      'http://8.8.8.8:80\nhttp://8.8.8.8:81', '8.8.8.8:80']:
            self.assertIn('Invalid configuration', check(value))
        run.assert_not_called()
