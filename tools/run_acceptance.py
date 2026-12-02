"""从真实客户端执行验收场景，保存逐条反馈、局面和原始控制台输出。"""
from pathlib import Path
import hashlib
import io
import json
import os
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chess_platform.cli import ConsoleClient
from chess_platform.views import board_text, status_text


def chapters():
    return [
        {"title": "启动、配置和非法输入", "note": "棋盘8至19路；所有指令都有反馈；非法操作不改变局面。", "dwell": 3,
         "speech": "这是第一阶段的棋类对战平台，包含五子棋和围棋两种双人对战。命令行和可选图形界面共用同一个后端。首先检查未开局操作和错误的棋盘大小。程序给出提示后仍然可以正常开始游戏，还可以隐藏和重新显示操作帮助。",
         "commands": ["play 1 1", "new gomoku 7", "new gomoku 8", "hints off", "hints on", "hints off", "play 1 1", "play 1 1", "play 0 9", "pass", "unknown"]},
        {"title": "五子棋交替落子与五连获胜", "note": "先重开清空棋盘，再由黑白双方交替下子，系统自动判断五连。", "dwell": 2,
         "speech": "重新开始会清空棋盘和历史记录。接着演示黑白双方交替落子。黑方逐渐连成一条横线，最后形成五连，系统立即宣布黑方获胜，并拒绝继续落子。竖线和两条斜线也有独立的回归测试。",
         "commands": ["restart", "play 3 1", "play 8 1", "play 3 2", "play 8 3", "play 3 3", "play 8 5", "play 3 4", "play 8 7", "play 3 5", "play 1 8"]},
        {"title": "悔棋、文件存档、恢复与认负", "note": "悔棋恢复完整局面；存档为实际写入磁盘的JSON。", "dwell": 3,
         "speech": "结束后仍可悔棋一步，恢复到获胜前的状态。现在将局面保存到磁盘，重开后再读取，棋盘和行棋方均完整恢复。认负立即结束本局。每方每局最多请求三次悔棋，额度不会因为继续撤销而恢复。",
         "commands": ["undo", 'save "samples/saves/gomoku.json"', "restart", 'load "samples/saves/gomoku.json"', "resign", "new gomoku 8", "play 1 1", "undo", "play 1 1", "undo", "play 1 1", "undo", "play 1 1", "undo", "resign"]},
        {"title": "围棋交替落子与提子", "note": "9路围棋；逐步收紧白棋的气，黑方在(2,3)落子提走一子。", "dwell": 2,
         "speech": "现在切换到九路围棋。棋块采用四方向连通搜索计算气。这里黑方逐步包围白棋，最后在二行三列落子，提走已经无气的白子，界面同步显示提子数。程序也支持一次提走多个棋块。",
         "commands": ["new go 9", "play 1 2", "play 2 2", "play 2 1", "play 1 3", "play 3 2", "play 3 3", "play 8 8", "play 2 4", "play 2 3"]},
        {"title": "劫争、禁入点与加载后继续对战", "note": "立即回提会重复历史棋盘；自杀着法也被拒绝，当前行棋方保持不变。", "dwell": 4,
         "speech": "白方立即回提会重复历史棋盘，因此被全局同形禁着规则拒绝。在角部无气的位置落子，同样会收到禁入点提示。保存后悔棋会恢复刚被提掉的白子；重新读取存档，又回到提子后的状态，而且历史同形禁着仍然有效。",
         "commands": ["play 2 2", "play 1 1", 'save "samples/saves/go_capture.json"', "undo", 'load "samples/saves/go_capture.json"', "play 2 2"]},
        {"title": "双方虚着与面积计分", "note": "黑7分，白3+7.5=10.5分；白方获胜。盘面死子须在结束前提净。", "dwell": 5,
         "speech": "围棋允许虚着。双方连续两次虚着后，系统按当前盘面进行面积计分，计算棋子和仅被一方围住的空点，公共空点不算双方得分，白方加七点五贴目。本例黑方七分，白方十点五分，系统判白方获胜。结束前双方应把需要移除的死子实际提净。",
         "commands": ["pass", "pass", 'save "samples/saves/go_finished.json"']},
        {"title": "8路五子棋满盘平局", "note": "以下64次落子均由后端逐步验证；完整命令和局面记录随源码提交。", "dwell": .15,
         "speech": "最后快速展示满盘平局。下面的六十四次落子全部经过相同的后端规则检查，没有预先注入棋盘。棋盘占满并且双方都没有五连时，系统自动给出平局结果。",
         "commands": ["new gomoku 8"] + draw_commands()},
        {"title": "验收结果与可扩展设计", "note": "57项测试通过；策略、工厂、备忘录、命令对象、门面和界面建造者。", "dwell": 3,
         "speech": "平台已通过五十七项规则、会话、存档和客户端测试。策略模式隔离棋规，备忘录保存悔棋状态，工厂复用规则对象，门面向两种客户端提供统一入口，建造者先规划界面组件再构建。源码、测试记录、设计文档和本视频均已整理好，后续扩展可以继续沿用这些接口。",
         "commands": ["show"]},
    ]


def draw_commands():
    colors = {1: [], 2: []}
    for row in range(8):
        for col in range(8):
            colors[(row//2+col) % 2+1].append((row+1, col+1))
    return [f"play {p[0]} {p[1]}" for black, white in zip(colors[1], colors[2]) for p in (black, white)]


def run():
    os.chdir(ROOT)
    for name in ["results", "samples/saves", "media", "docs/diagrams"]:
        (ROOT/name).mkdir(parents=True, exist_ok=True)
    client, trace, plain = ConsoleClient(), [], []
    chapter_list = chapters()
    for chapter_index, chapter in enumerate(chapter_list):
        for command_index, command in enumerate(chapter["commands"]):
            before = client.service.session.summary() if client.service.session else None
            message, keep = client.handle(command)
            game = client.service.session
            after = game.summary() if game else None
            if message.startswith("错误："):
                assert before == after, command
            state = {"config": {"kind": game.config.kind, "size": game.config.size}, "snapshot": after} if game else None
            trace.append({"chapter": chapter_index, "index": command_index, "command": command,
                          "feedback": message, "ok": not message.startswith("错误："),
                          "state": state, "hints": client.hints})
            plain += [f"[{chapter['title']}] chess> {command}", message,
                      client.view.render(game, client.hints), ""]
    (ROOT/"results/acceptance_trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    (ROOT/"results/acceptance_output.txt").write_text("\n".join(plain), encoding="utf-8")
    (ROOT/"samples/demo_commands.txt").write_text("\n".join(item["command"] for item in trace)+"\nquit\n", encoding="utf-8")
    (ROOT/"media/demo_chapters.json").write_text(json.dumps(chapter_list, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    test = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
                          cwd=ROOT, env=env, capture_output=True, encoding="utf-8")
    (ROOT/"results/unit_tests.txt").write_text(test.stdout+test.stderr, encoding="utf-8")
    assert test.returncode == 0
    import re
    count = int(re.search(r"Ran (\d+) tests", test.stderr).group(1))
    summary = {"status": "passed", "test_count": count, "acceptance_commands": len(trace),
               "invalid_operations_rejected_without_state_changes": sum(not x["ok"] for x in trace),
               "python": platform.python_version(), "system": platform.system(),
               "final_outcome": trace[-1]["state"]["snapshot"]["outcome"],
               "application_dependencies": "Python standard library; GUI additionally needs Tk"}
    (ROOT/"results/verification.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
