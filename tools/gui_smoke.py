"""在应用自身的Tk事件循环中检查构建、控件回调与布局；不操作其他应用。"""
from pathlib import Path
import json
import sys
import tkinter as tk
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chess_platform.gui import GraphicalClient


def run():
    root = tk.Tk()
    root.withdraw()
    try:
        ui = GraphicalClient(root)
        # 请求实际布局尺寸但保持窗口不呈现到桌面。
        root.update_idletasks()
        root.geometry("1120x850")
        ui.shell.configure(width=1088, height=818)
        root.update_idletasks()
        root.deiconify()
        root.update()
        ui.kind.set("五子棋")
        ui.size.set("8")
        ui.new_game()
        assert ui.service.session.config.size == 8
        ui.canvas.configure(width=650, height=650)
        # 与鼠标事件相同的回调，传入应用自己计算的交叉点。
        size, left, top, step = ui.geometry()
        ui.click_board(SimpleNamespace(x=left, y=top))
        assert ui.service.session.position.at(1, 1) == 1
        ui.execute("undo")
        assert ui.service.session.position.at(1, 1) == 0
        ui.execute("resign")
        ui.kind.set("围棋")
        ui.size.set("9")
        ui.new_game()
        for command in ["play 1 2", "play 2 2", "play 2 1", "play 1 3", "play 3 2", "play 3 3", "play 8 8", "play 2 4", "play 2 3"]:
            ui.execute(command)
        assert ui.service.session.position.captures == (1, 0)
        ui.hints.set(False)
        ui.refresh()
        assert ui.hint_label.cget("text") == ""
        ui.hints.set(True)
        ui.refresh()
        # Canvas可直接导出其自身绘图，作为图形组件的可复查产物。
        root.update_idletasks()
        geometry = {name: {"x": widget.winfo_rootx()-root.winfo_rootx(), "y": widget.winfo_rooty()-root.winfo_rooty(),
                            "width": widget.winfo_width(), "height": widget.winfo_height()}
                    for name, widget in [("board", ui.canvas), ("status", ui.status), ("history", ui.history), ("hints", ui.hint_label)]}
        for name, box in geometry.items():
            assert box["x"] >= 0 and box["y"] >= 0, (name, box)
            assert box["x"]+box["width"] <= root.winfo_width()+1, (name, box)
            assert box["y"]+box["height"] <= root.winfo_height()+1, (name, box)
        (ROOT/"results/gui_canvas.ps").write_text(ui.canvas.postscript(colormode="color"), encoding="utf-8")
        result = {"status": "passed", "mode": "application-owned Tk event loop and geometry checks",
                  "python": sys.version.split()[0], "construction": "passed", "mouse_callback": "passed",
                  "restart_and_game_switch": "passed", "undo_callback": "passed", "go_capture": "passed",
                  "hint_toggle": "passed", "canvas_items": len(ui.canvas.find_all()), "geometry": geometry,
                  "native_desktop_pixel_capture": "unavailable: Computer Use native pipe missing"}
        (ROOT/"results/gui_smoke.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        root.destroy()


if __name__ == "__main__":
    run()
