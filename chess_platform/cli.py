"""控制台客户端：解析输入、调用后端、显示反馈。"""
import sys
from .commands import CommandParser, help_text
from .model import GameError
from .service import GameService
from .views import ConsoleBuilder, ConsoleView, InterfaceDirector


class ConsoleClient:
    def __init__(self, service=None):
        self.service = service or GameService()
        self.parser = CommandParser()
        self.view = ConsoleView(InterfaceDirector().construct(ConsoleBuilder()))
        self.hints = True

    def handle(self, line):
        try:
            command = self.parser.parse(line)
            if command.name == "quit":
                return "已退出，未保存的局面将丢失", False
            if command.name == "help":
                return help_text(), True
            if command.name == "show":
                return "已显示当前局面", True
            if command.name == "hints":
                self.hints = command.args[0] == "on"
                return "操作提示已" + ("显示" if self.hints else "隐藏"), True
            reply = self.service.dispatch(command)
            return ("成功：" if reply.ok else "错误：") + reply.message, True
        except GameError as exc:
            return "错误：" + str(exc), True

    def run(self, source=sys.stdin, out=sys.stdout):
        print(self.view.render(self.service.session, self.hints), file=out)
        while True:
            print("chess> ", end="", file=out, flush=True)
            line = source.readline()
            if not line:
                print("输入结束", file=out)
                break
            message, keep_running = self.handle(line)
            print(message, file=out)
            if not keep_running:
                break
            print(self.view.render(self.service.session, self.hints), file=out)
