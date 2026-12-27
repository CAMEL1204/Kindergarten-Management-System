"""Chạy trang ôn tập: `python on-tap/server.py`, rồi mở http://127.0.0.1:8100/"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from ontap.app import build  # noqa: E402
from ontap.domain.errors import ContentError, StoreError  # noqa: E402
from ontap.http_server import Server  # noqa: E402


def port_number(text):
    if not text.isascii() or not text.isdigit() or int(text) > 65535:
        raise argparse.ArgumentTypeError("cổng phải là số từ 0 đến 65535")
    return int(text)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Trang ôn tập OOP")
    parser.add_argument("--port", type=port_number, default=8100)
    parser.add_argument("--db", type=Path, default=HERE / "data" / "on-tap.db")
    args = parser.parse_args(argv)
    try:
        app = build(HERE / "content", args.db)
    except (ContentError, StoreError) as error:
        print(error, file=sys.stderr)
        return 1
    try:
        server = Server(app, args.port, HERE / "web", HERE / "content")
    except OSError:
        other = args.port + 1 if args.port < 65535 else 8100
        print(f"Cổng {args.port} đang có chương trình khác dùng. Thử: python on-tap/server.py --port {other}",
              file=sys.stderr)
        return 1
    print(f"Trang ôn tập: http://127.0.0.1:{server.server_address[1]}/  (Ctrl+C để dừng)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
        app.store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
