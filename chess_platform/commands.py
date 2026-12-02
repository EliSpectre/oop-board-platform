"""命令对象与语法解析；不在客户端实现任何游戏规则。"""
from dataclasses import dataclass
import shlex
from .model import GameError


@dataclass(frozen=True)
class Command:
    name: str
    args: tuple = ()


class CommandParser:
    def parse(self, line):
        try:
            parts = shlex.split(line)
        except ValueError as exc:
            raise GameError("引号未闭合") from exc
        if not parts:
            raise GameError("指令为空；输入help查看用法")
        name, args = parts[0].lower(), parts[1:]
        if name == "new" and len(args) == 2:
            try:
                return Command(name, (args[0].lower(), int(args[1])))
            except ValueError:
                raise GameError("棋盘大小必须为整数") from None
        if name == "play" and len(args) == 2:
            try:
                return Command(name, tuple(int(x) for x in args))
            except ValueError:
                raise GameError("行号和列号必须为整数") from None
        if name in ("save", "load") and len(args) == 1 and args[0].strip():
            return Command(name, (args[0],))
        if name == "hints" and args in (["on"], ["off"]):
            return Command(name, tuple(args))
        if name in ("restart", "pass", "undo", "resign", "show", "help", "quit") and not args:
            return Command(name)
        raise GameError("未知指令或参数数量错误；输入help查看用法")


def help_text():
    return ("new gomoku|go 大小(8..19)  开始新局；进行中请用restart\n"
            "play 行 列  落子（坐标从1开始）  |  pass  围棋虚着\n"
            "undo  悔一步（每方每局最多3次）  |  resign  当前方认负\n"
            "restart  清空并重开当前类型/大小  |  show  显示局面\n"
            "save 文件  保存  |  load 文件  读取覆盖（含悔棋与历史）\n"
            "hints on|off  显示/隐藏提示  |  help  帮助  |  quit  退出\n"
            "路径有空格请用双引号，Windows路径请使用正斜线。")
