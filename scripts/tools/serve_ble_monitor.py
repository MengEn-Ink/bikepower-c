#!/usr/bin/env python3
"""启动 BikePower BLE 浏览器监控页面的本地服务（tools/web）。"""
import argparse
import functools
import os
import re
import tempfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from prepare_web_flash_site import initialize_site, write_unavailable

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "tools" / "web"


class NoCacheHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        self._range_remaining = None
        path = self.translate_path(self.path)
        range_header = self.headers.get("Range", "").strip()
        if not range_header or not os.path.isfile(path):
            return super().send_head()
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header)
        if not match or not any(match.groups()):
            return super().send_head()
        size = os.path.getsize(path)
        start_text, end_text = match.groups()
        if start_text:
            start = int(start_text)
            end = int(end_text) if end_text else size - 1
        else:
            length = int(end_text)
            start = max(0, size - length)
            end = size - 1
        if start >= size or end < start:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return None
        end = min(end, size - 1)
        length = end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.end_headers()
        handle = open(path, "rb")
        handle.seek(start)
        self._range_remaining = length
        return handle

    def copyfile(self, source, outputfile):
        remaining = getattr(self, "_range_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        while remaining > 0:
            chunk = source.read(min(64 * 1024, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description="BikePower BLE 浏览器监控本地服务")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1")
    parser.add_argument("--port", type=int, default=8766, help="监听端口，默认 8766")
    args = parser.parse_args()

    if not WEB_DIR.is_dir():
        raise SystemExit(f"目录不存在: {WEB_DIR}")

    with tempfile.TemporaryDirectory(prefix="bikepower-pages-preview-") as temporary:
        site = initialize_site(WEB_DIR, Path(temporary) / "site")
        write_unavailable(site, ["本地预览；正式固件请到在线工具站查看"])
        handler = functools.partial(NoCacheHandler, directory=str(site))
        server = ThreadingHTTPServer((args.host, args.port), handler)
        url = f"http://{args.host}:{args.port}/ble-monitor.html"
        print(f"BikePower BLE monitor: {url}")
        print("请用 Chrome / Edge 打开；Web Bluetooth 首次连接需要用户点击授权。")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n已停止")
        finally:
            server.server_close()


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
