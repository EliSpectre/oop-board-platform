"""python main.py --ui cli 或 python main.py --ui gui。"""
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description="双人棋类对战平台：五子棋与围棋")
    parser.add_argument("--ui", choices=["cli", "gui"], default="cli")
    parser.add_argument("--script", type=Path, help="向真正的命令行客户端传入UTF-8命令文件")
    args = parser.parse_args()
    if args.ui == "gui":
        if args.script:
            parser.error("--script只用于命令行")
        try:
            from chess_platform.gui import run_gui
            run_gui()
        except (ImportError, RuntimeError) as exc:
            print(f"GUI需要带Tk支持的Python：{exc}", file=sys.stderr)
            return 1
    else:
        from chess_platform.cli import ConsoleClient
        client = ConsoleClient()
        if args.script:
            try:
                with args.script.open(encoding="utf-8-sig") as source:
                    client.run(source)
            except (OSError, UnicodeError) as exc:
                print(f"脚本读取失败：{exc}", file=sys.stderr)
                return 1
        else:
            try:
                client.run()
            except KeyboardInterrupt:
                print("\n已中止，未保存的局面将丢失")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
