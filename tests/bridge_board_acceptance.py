#!/usr/bin/env python3
"""双板桥接真机验收；只操作临时会话，不保存配置。"""
import argparse
import json
import re
import time
import urllib.request
from pathlib import Path

from core_harness import write_json


def address_on_wire(mac):
    if not re.fullmatch(r'(?:[\da-fA-F]{2}:){5}[\da-fA-F]{2}', mac):
        raise ValueError('上游地址应为冒号分隔的 BLE MAC')
    return bytes.fromhex(mac.replace(':', ''))[::-1].hex()


class Portal:
    def __init__(self, host):
        self.base = f'http://{host}/api/'
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def __call__(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={'Content-Type': 'application/json', 'Connection': 'close'})
        try:
            with self.opener.open(req, timeout=4) as response:
                return json.load(response)
        except OSError as exc:
            raise OSError(f'{req.get_method()} /api/{path}: {exc}') from exc


def accepted(portal, path, body):
    response = portal(path, body)
    if response.get('ok') is not True:
        raise RuntimeError(f'{path}: {response.get("error", "设备未接受命令")}')


def poll(read, timeout, pause=.35, clock=time.monotonic, sleep=time.sleep):
    deadline = clock() + timeout
    while clock() < deadline:
        observation = read()
        if observation is not None:
            return observation
        sleep(min(pause, max(0, deadline - clock())))
    raise TimeoutError('等待设备状态超时')


def read_during_poll(portal, path, errors):
    try:
        return portal(path)
    except OSError as exc:
        errors.append(str(exc))
        return None


def matches(peer, address, addr_type):
    return peer.get('address', '').lower() == address and peer.get('addr_type') == addr_type


def reached_data(bridge):
    return (bridge.get('connected') is True and bridge.get('tested') is True
            and bridge.get('valid') is True and bridge.get('test_samples', 0) >= 2
            and bridge.get('raw_power', 0) > 0 and 0 < bridge.get('cadence', 0) <= 300)


def run_trial(portal, address, addr_type, index, wait=poll, clock=time.monotonic):
    row = {'round': index, 'status': 'FAIL', 'phase': 'scan', 'read_errors': []}
    errors = row['read_errors']
    scan_start = clock()

    def find():
        scan = read_during_poll(portal, 'bridge/scan', errors)
        return next((d for d in scan['devices'] if d['candidate'] not in previous
                     and matches(d, address, addr_type)), None) if scan is not None else None

    try:
        previous = {d['candidate'] for d in wait(lambda: read_during_poll(portal, 'bridge/scan', errors), 8)['devices']}
        scan_start = clock()
        accepted(portal, 'bridge/scan', {})
        peer = wait(find, 12)
        row.update(phase='test', scan_s=round(clock() - scan_start, 3), rssi=peer['rssi'])
        accepted(portal, 'bridge/control', {'action': 'test', 'candidate': peer['candidate']})
        test_start = clock()
        observations = []
        last_age = None

        def observe():
            nonlocal last_age
            runtime = read_during_poll(portal, 'runtime', errors)
            if runtime is None:
                return None
            bridge = runtime['bridge']
            if not bridge.get('temporary') or not matches(bridge, address, addr_type):
                return None
            row['last'] = {k: bridge.get(k) for k in ('state', 'failure', 'error', 'test_samples',
                            'invalid_samples', 'raw_power', 'cadence', 'age_ms')}
            if bridge.get('state') == 9:
                return False
            if not reached_data(bridge):
                return None
            age = bridge['age_ms']
            if last_age is None or age < last_age:
                observations.append({'power_w': bridge['raw_power'], 'cadence_rpm': bridge['cadence']})
            last_age = age
            if len(observations) == 3:
                return True
            return None

        ok = wait(observe, 31)
        row.update(status='PASS' if ok else 'FAIL', test_s=round(clock() - test_start, 3),
                   fresh_observations=observations)
    except (OSError, RuntimeError, ValueError) as exc:
        row['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        try:
            accepted(portal, 'bridge/control', {'action': 'stop'})
            def stopped():
                b = portal('runtime')['bridge']
                return True if not b['connected'] and b['state'] == 0 else None
            wait(stopped, 5)
        except (OSError, RuntimeError, ValueError) as exc:
            row.update(status='FAIL', cleanup_error=f'{type(exc).__name__}: {exc}')
    return row


def validate(portal, address, addr_type, rounds):
    runtime = portal('runtime')
    if 'test_samples' not in runtime['bridge']:
        raise RuntimeError('固件不支持桥接测试计数')
    original = portal('state')['config']
    report = {'scope': '双实板门户临时桥接，不代表其他型号兼容性', 'rounds': [], 'errors': []}
    try:
        for i in range(1, rounds + 1):
            remaining = portal('renew', {})
            if type(remaining) is not int or remaining <= 0:
                raise RuntimeError('热点续期未确认')
            result = run_trial(portal, address, addr_type, i)
            report['rounds'].append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
    except (OSError, ValueError, RuntimeError) as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
    finally:
        try:
            action = 'resume' if original.get('cycling_source') == 1 else 'stop'
            accepted(portal, 'bridge/control', {'action': action})
            report['configuration_unchanged'] = portal('state')['config'] == original
        except (OSError, ValueError, RuntimeError) as exc:
            report['errors'].append(f'恢复回读: {exc}')
    report['status'] = ('PASS' if report.get('configuration_unchanged') and not report['errors']
                        and len(report['rounds']) == rounds
                        and all(x['status'] == 'PASS' for x in report['rounds']) else 'FAIL')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--address', required=True)
    p.add_argument('--addr-type', choices=(0, 1, 2, 3), type=int, default=0)
    p.add_argument('--rounds', type=int, default=5, choices=range(1, 21), metavar='1..20')
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--host', default='192.168.4.1')
    args = p.parse_args()
    try:
        report = validate(Portal(args.host), address_on_wire(args.address), args.addr_type, args.rounds)
    except (OSError, ValueError, RuntimeError) as exc:
        report = {'status': 'FAIL', 'rounds': [], 'errors': [f'{type(exc).__name__}: {exc}']}
    write_json(args.report, report)
    return report['status'] != 'PASS'


if __name__ == '__main__':
    raise SystemExit(main())
