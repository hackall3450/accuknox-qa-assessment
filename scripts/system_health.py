#!/usr/bin/env python3
"""Sample Linux health and alert on thresholds. No third-party modules."""
import argparse
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path


def ticks():
    with open('/proc/stat') as f:
        # Guest time is already included in user and nice.
        fields = list(map(int, f.readline().split()[1:9]))
    return sum(fields), fields[3] + fields[4]


def sample(path):
    total, idle = ticks()
    time.sleep(1)
    end, idle_end = ticks()
    if end <= total:
        raise ValueError('CPU counters did not advance')
    mem = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        mem[key] = int(value.split()[0])
    disk = shutil.disk_usage(path)
    names = []
    for pid in Path('/proc').iterdir():
        if pid.name.isdigit():
            try:
                names.append((pid / 'comm').read_text(errors='replace').rstrip())
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue  # Process exited or is inaccessible.
    return {
        'cpu': 100 * (1 - (idle_end - idle) / (end - total)),
        'memory': 100 * (1 - mem['MemAvailable'] / mem['MemTotal']),
        'disk': 100 * disk.used / disk.total,
        'processes': len(names)
    }, names


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name, default in [('cpu', 80), ('memory', 85), ('disk', 90)]:
        p.add_argument('--' + name, type=int, default=default, help=f'percent (default {default})')
    p.add_argument('--processes', type=int, default=500, help='maximum visible processes')
    p.add_argument('--require', action='append', default=[], help='required Linux comm name, repeatable')
    p.add_argument('--path', default='/')
    p.add_argument('--interval', type=int, default=0, help='seconds between samples, 0 for one check')
    a = p.parse_args()
    if min(a.interval, a.processes) < 0 or any(not 0 <= v <= 100 for v in (a.cpu, a.memory, a.disk)):
        p.error('use 0–100 for percentages and nonnegative counts and intervals')
    while True:
        try:
            values, names = sample(a.path)
        except (OSError, ValueError, KeyError, ZeroDivisionError) as exc:
            print('ERROR:', exc)
            return 2
        print(datetime.now(timezone.utc).isoformat(timespec='seconds'), 'path=' + a.path, flush=True)
        alerts = []
        for key, value in values.items():
            limit = getattr(a, key)
            label = str(value) if key == 'processes' else f'{value:.2f}%'
            print(f'{key}={label}')
            if value > limit:
                alerts.append(f'{key} exceeded {limit}')
        alerts.extend(f'missing process {name}' for name in a.require if name not in names)
        print('ALERT: ' + ', '.join(alerts) if alerts else 'OK', flush=True)
        if not a.interval:
            return int(bool(alerts))
        time.sleep(a.interval)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
