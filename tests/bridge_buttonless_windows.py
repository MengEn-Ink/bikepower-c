#!/usr/bin/env python3
"""Windows 双板桥接：临时刷自动配网镜像，结束恢复固件和 WiFi。"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

from bridge_board_acceptance import Portal, address_on_wire, poll, validate
from core_harness import DeviceLease, write_json


def command(*args, timeout=40):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f'{args[0]} exit={result.returncode}: {result.stdout[-400:]!r}')
    return result.stdout.decode('utf-8', 'replace')


def netsh(*args):
    return command('netsh', 'wlan', *args)


def flash_tool(port, *args):
    return command(sys.executable, '-m', 'esptool', '--chip', 'esp32c3', '--port', port,
                   '--baud', '921600', '--after', 'no_reset', *args, timeout=100)


def wlan_profile(ssid, name, key):
    return (f'<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">'
            f'<name>{escape(name)}</name><SSIDConfig><SSID><name>{escape(ssid)}</name></SSID></SSIDConfig>'
            '<connectionType>ESS</connectionType><connectionMode>manual</connectionMode>'
            '<MSM><security><authEncryption><authentication>WPA2PSK</authentication>'
            '<encryption>AES</encryption><useOneX>false</useOneX></authEncryption>'
            f'<sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{escape(key)}</keyMaterial>'
            '</sharedKey></security></MSM></WLANProfile>')


def image(build, auto):
    expected = 'ON' if auto else 'OFF'
    if not re.search(rf'^PORTAL_TEST_AUTO_CONFIG:[^=]+={expected}$',
                     (build / 'CMakeCache.txt').read_text(encoding='utf-8'), re.M):
        raise RuntimeError(f'镜像构建开关未证实为 {expected}: {build}')
    return build / 'bikepower-c.bin'


def nvs_records(path, parser_dir):
    sys.path.insert(0, str(parser_dir))
    try:
        from nvs_parser import NVS_Partition
    finally:
        sys.path.pop(0)
    pages = NVS_Partition('nvs', bytearray(path.read_bytes())).pages
    namespaces = {e.data['value']: e.key for p in pages for e in p.entries
                  if e.state == 'Written' and e.metadata['namespace'] == 0}
    records = {}
    indexes = {}
    chunks = {}
    for p in pages:
        if not p.is_empty and p.header['crc']['original'] != p.header['crc']['computed']:
            raise RuntimeError('NVS 页面 CRC 不一致')
        for e in p.entries:
            m = e.metadata
            if e.state != 'Written' or m['namespace'] == 0:
                continue
            if m['crc']['original'] != m['crc']['computed']:
                raise RuntimeError('NVS 记录 CRC 不一致')
            value = bytes(e.raw[24:])
            if m['type'] in ('blob_data', 'blob', 'string'):
                if m['crc']['data_original'] != m['crc']['data_computed']:
                    raise RuntimeError('NVS 数据 CRC 不一致')
                value = b''.join(bytes(x.raw) for x in e.children)[:e.data['size']]
            identity = (namespaces[m['namespace']], e.key)
            kind = m['type']
            if kind == 'blob_index':
                indexes[identity] = (e.data['size'], e.data['chunk_count'], e.data['chunk_start'])
            elif kind == 'blob_data':
                chunks[(*identity, m['chunk_index'])] = value
            else:
                records[identity] = (kind, hashlib.sha256(value).digest())
    for identity, (size, count, start) in indexes.items():
        value = b''.join(chunks[(*identity, start + i)] for i in range(count))
        if len(value) != size:
            raise RuntimeError('NVS Blob 分块长度不一致')
        records[identity] = ('blob', hashlib.sha256(value).digest())
    return records


def nvs_delta(left, right):
    changed = {k for k in left.keys() | right.keys() if left.get(k) != right.get(k)}
    return {'non_phy_nvs_unchanged': all(k[0] == 'phy' for k in changed),
            'nvs_changed_namespaces': sorted({k[0] for k in changed}),
            'bond_record_changes': {action: sorted(k[1] for k in changed if k[0] == 'nimble_bond'
                                                   and action == ('added' if k not in left else
                                                                  'removed' if k not in right else 'updated'))
                                    for action in ('added', 'removed', 'updated')}}


def compare_nvs(before, after, parser_dir):
    if before.read_bytes() == after.read_bytes():
        return {'nvs_identical': True, **nvs_delta({}, {})}
    left, right = (nvs_records(p, parser_dir) for p in (before, after))
    return {'nvs_identical': False, **nvs_delta(left, right)}


def run(args):
    from serial_capture import analyze_boot_log, capture

    test = image(args.test_build, True)
    restore = image(args.restore_build, False)
    if not args.restore_profile:
        raise RuntimeError('必须明确指定测试后的原 WiFi 配置')
    nvs_size = '0x6000'
    report = {'status': 'FAIL', 'errors': [], 'restoration': {}, 'test_sha256': hashlib.sha256(test.read_bytes()).hexdigest(),
              'restored_sha256': hashlib.sha256(restore.read_bytes()).hexdigest()}
    temp_name = f'BikePower-test-{uuid.uuid4().hex[:10]}'
    with tempfile.TemporaryDirectory(prefix='bp-board-test-') as d:
        folder = Path(d)
        xml = folder / 'wifi.xml'
        before, after, partition = (folder / n for n in ('before.nvs', 'after.nvs', 'partition.bin'))
        identified = written = profile = network = False
        flash = lambda *items: flash_tool(args.port, *items)
        try:
            identity = flash('read_mac').lower()
            if f'mac: {args.receiver_mac.lower()}' not in identity:
                raise RuntimeError('串口芯片不是预期接收板')
            identified = True
            flash('verify_flash', '0x10000', str(restore))
            flash('read_flash', '0x8000', '0x1000', str(partition))
            if any(not partition.read_bytes().startswith((b / 'partition_table' / 'partition-table.bin').read_bytes())
                   for b in (args.test_build, args.restore_build)):
                raise RuntimeError('两个构建的分区表必须与接收板一致')
            flash('read_flash', '0x9000', nvs_size, str(before))
            header = Path(__file__).resolve().parents[1] / 'main/bikepower_config.h'
            key = re.search(r'^#define\s+WIFI_PASSWORD\s+"([^"\n]+)"', header.read_text(encoding='utf-8'), re.M).group(1)
            xml.write_text(wlan_profile(args.ssid, temp_name, key), encoding='utf-8')
            netsh('add', 'profile', f'filename={xml}', f'interface={args.interface}', 'user=current')
            profile = True
            written = True
            flash('write_flash', '0x10000', str(test))
            flash('verify_flash', '0x10000', str(test))
            boot, detail = analyze_boot_log(capture(args.port, 8, None))
            if not boot:
                raise RuntimeError(detail)
            network = True
            netsh('connect', f'name={temp_name}', f'ssid={args.ssid}', f'interface={args.interface}')
            portal = Portal('192.168.4.1')
            def ready():
                reply = netsh('show', 'interfaces')
                if not re.search(rf'^\s*SSID\s*:\s*{re.escape(args.ssid)}\s*$', reply, re.M):
                    return None
                try:
                    return portal('state')
                except (OSError, ValueError):
                    return None
            poll(ready, 25, pause=.35)
            report['acceptance'] = validate(portal, address_on_wire(args.upstream), args.addr_type, args.rounds)
        except Exception as exc:
            report['errors'].append(f'{type(exc).__name__}: {exc}')
        finally:
            for name, needed, restore_action in (
                ('wifi', network, lambda: netsh('connect', f'name={args.restore_profile}', f'interface={args.interface}')),
                ('profile_cleanup', profile, lambda: netsh('delete', 'profile', f'name={temp_name}', f'interface={args.interface}')),
                ('firmware_write', written, lambda: flash('write_flash', '0x10000', str(restore))),
                ('firmware_verify', written, lambda: flash('verify_flash', '0x10000', str(restore))),
                ('nvs_read', written, lambda: flash('read_flash', '0x9000', nvs_size, str(after))),
            ):
                if needed:
                    try:
                        restore_action()
                        report['restoration'][name] = 'PASS'
                    except Exception as exc:
                        report['errors'].append(f'{name}: {exc}')
            if identified:
                try:
                    if written and 'nvs_read' in report['restoration']:
                        report['restoration'].update(compare_nvs(before, after, args.nvs_parser_dir))
                    report['restoration']['boot'] = analyze_boot_log(capture(args.port, 7, None))[0]
                except Exception as exc:
                    report['errors'].append(f'restore readback: {exc}')
            if network:
                try:
                    def on_original():
                        reply = netsh('show', 'interfaces')
                        return True if re.search(rf'^\s*Profile\s*:\s*{re.escape(args.restore_profile)}\s*$', reply, re.M) else None
                    poll(on_original, 20, pause=.5)
                    report['restoration']['wifi_verified'] = True
                except Exception as exc:
                    report['errors'].append(f'wifi readback: {exc}')
    done = report['restoration']
    if (not report['errors'] and report.get('acceptance', {}).get('status') == 'PASS'
            and done.get('non_phy_nvs_unchanged') and done.get('boot') and done.get('wifi_verified')):
        report['status'] = 'PASS'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('port', 'receiver-mac', 'interface', 'ssid', 'restore-profile', 'upstream'):
        parser.add_argument('--' + key, required=True)
    for key in ('test-build', 'restore-build', 'report', 'nvs-parser-dir'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--addr-type', type=int, choices=(0, 1), default=0)
    parser.add_argument('--rounds', type=int, choices=range(1, 21), default=5)
    args = parser.parse_args()
    try:
        with DeviceLease(args.report.parent / 'locks', args.port):
            report = run(args)
    except Exception as exc:
        report = {'status': 'FAIL', 'errors': [f'{type(exc).__name__}: {exc}']}
    write_json(args.report, report)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return report['status'] != 'PASS'


if __name__ == '__main__':
    raise SystemExit(main())
