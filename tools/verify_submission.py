"""离线复核提交材料，重放122条验收指令，不覆盖项目中的示例存档。"""
from pathlib import Path
from hashlib import sha256
import json
import os
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chess_platform.cli import ConsoleClient
from chess_platform.rules import GameFactory
from chess_platform.storage import JsonGameStore


def main():
    manifest_path = ROOT/"results/file_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for name, entry in manifest.items():
            path = ROOT/name
            assert path.is_file(), name
            data = path.read_bytes()
            if entry["mode"] == "lf":
                data = data.replace(b"\r\n", b"\n")
            assert sha256(data).hexdigest() == entry["sha256"], name
    trace = json.loads((ROOT/"results/acceptance_trace.json").read_text(encoding="utf-8"))
    previous = Path.cwd()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work/"samples/saves").mkdir(parents=True)
        os.chdir(work)
        try:
            client = ConsoleClient()
            for number, event in enumerate(trace, 1):
                message, keep = client.handle(event["command"])
                assert keep and message == event["feedback"], (number, message)
                game = client.service.session
                actual = {"config": {"kind": game.config.kind, "size": game.config.size}, "snapshot": game.summary()} if game else None
                assert actual == event["state"], number
                assert client.hints == event["hints"], number
        finally:
            os.chdir(previous)
    factory, store = GameFactory(), JsonGameStore()
    saves = list((ROOT/"samples/saves").glob("*.json"))
    for path in saves:
        store.load(path, factory)
    tests = (ROOT/"results/unit_tests.txt").read_text(encoding="utf-8")
    assert re.search(r"Ran 57 tests", tests) and tests.rstrip().endswith("OK")
    video = json.loads((ROOT/"media/video_metadata.json").read_text(encoding="utf-8"))
    assert video["duration_seconds"] < 300 and video["resolution"] == [1280, 720]
    assert video["frames"]/video["fps"] == video["duration_seconds"]
    assert (ROOT/"media/第一阶段演示.mp4").read_bytes()[4:8] == b"ftyp"
    gui = json.loads((ROOT/"results/gui_smoke.json").read_text(encoding="utf-8"))
    assert gui["status"] == "passed"
    print(f"离线核验通过：{len(trace)}条指令与局面一致，{len(saves)}个存档可重放，57项测试记录完整，视频小于5分钟。")


if __name__ == "__main__":
    main()
