"""Test one configured proxy by fetching a fixed HTTPS endpoint."""

import os
import subprocess
from datetime import UTC, datetime

from collect import endpoint


def check(value):
    proxy = endpoint(value)
    if not proxy:
        return 'Invalid configuration: expected protocol://public-IPv4:port.'
    try:
        result = subprocess.run(
            ['curl', '--disable', '--silent', '--config', '-', '--connect-timeout', '6',
             '--max-time', '12', '--output', os.devnull, '--write-out', '%{http_code} %{time_total}',
             'https://www.google.com/generate_204'],
            input=f'proxy = "{proxy}"\nnoproxy = ""\n',
            capture_output=True, text=True, timeout=15,
        )
    except subprocess.TimeoutExpired:
        return 'Failed: timed out.'
    except OSError:
        return 'Check unavailable: curl could not start.'
    if result.returncode:
        return f'Failed: curl exit code {result.returncode}.'
    code, _, duration = result.stdout.strip().partition(' ')
    if code != '204':
        return 'Failed: unexpected HTTPS response.'
    return f'Live: HTTPS 204 in {float(duration) * 1000:.0f} ms.'


def main():
    value = os.environ.pop('PROXY_TO_CHECK', '')
    status = check(value) if value else 'Skipped: PROXY_TO_CHECK is not configured.'
    stamp = datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S UTC')
    message = f'**Direct proxy check** ({stamp}): {status}'
    print(message)
    if summary := os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(summary, 'a', encoding='utf-8') as f:
            print(message, file=f)
    if value and not status.startswith('Live:'):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
