#!/usr/bin/env python3
"""Check an HTTP(S) endpoint directly, without following redirects."""
import argparse
import http.client
import ssl
import time
from urllib.parse import urlsplit


def check(a, ctx):
    u = a.url
    cls = http.client.HTTPSConnection if ctx else http.client.HTTPConnection
    opts = {'context': ctx} if ctx else {}
    conn = cls(u.hostname, u.port, timeout=a.timeout, **opts)
    start = time.monotonic()
    try:
        path = (u.path or '/') + ('?' + u.query if u.query else '')
        conn.request('GET', path, headers={'Connection': 'close'})
        res = conn.getresponse()
        ok = res.status == a.expect
        reason = f'HTTP {res.status}'
        if ok and a.contains:
            body = res.read(1048576)
            if a.contains.encode() not in body:
                ok = False
                reason += ' missing expected content'
    except (OSError, http.client.HTTPException, UnicodeError, ValueError) as exc:
        ok, reason = False, str(exc)
    finally:
        conn.close()
    print('UP' if ok else 'DOWN', reason, f'{time.monotonic()-start:.3f}s', flush=True)
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('url')
    p.add_argument('--ca', help='trusted PEM certificate for HTTPS')
    p.add_argument('--expect', type=int, default=200)
    p.add_argument('--contains', help='required text in first MiB of response')
    p.add_argument('--timeout', type=int, default=10, help='socket timeout in seconds')
    p.add_argument('--count', type=int, default=1)
    p.add_argument('--interval', type=int, default=1)
    a = p.parse_args()
    try:
        a.url = urlsplit(a.url)
        if a.url.scheme not in ('http', 'https') or not a.url.hostname or a.url.username is not None or a.url.port == 0:
            p.error('provide an HTTP(S) URL without credentials')
        if a.ca and a.url.scheme != 'https':
            p.error('--ca requires HTTPS')
        if min(a.timeout, a.count) < 1 or a.interval < 0 or not 100 <= a.expect <= 599:
            p.error('invalid timeout, count, interval or HTTP status')
        ctx = ssl.create_default_context(cafile=a.ca) if a.url.scheme == 'https' else None
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    passed = 0
    for i in range(a.count):
        if i:
            time.sleep(a.interval)
        passed += check(a, ctx)
    print(f'Passed {passed}/{a.count} ({100*passed/a.count:.1f}%)')
    return int(passed != a.count)


if __name__ == '__main__':
    raise SystemExit(main())
