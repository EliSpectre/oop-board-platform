"""门面：统一后端入口，命令行与GUI共享同一服务与状态。"""
from dataclasses import dataclass
from .model import Action, GameConfig, GameError
from .rules import GameFactory
from .session import GameSession
from .storage import JsonGameStore


@dataclass(frozen=True)
class Reply:
    ok: bool
    message: str


class GameService:
    def __init__(self, factory=None, store=None):
        self.factory = factory or GameFactory()
        self.store = store or JsonGameStore()
        self.session = None

    def require_session(self):
        if self.session is None:
            raise GameError("尚未开始游戏")
        return self.session

    def start(self, kind, size):
        config = GameConfig(kind, size)
        if self.session and not self.session.position.outcome:
            raise GameError("当前对局尚未结束；如需清空，请使用restart")
        self.session = GameSession(config, self.factory.rules_for(kind))
        return f"开始{config.title}，棋盘{size}×{size}，黑方先行"

    def restart(self):
        config = self.require_session().config
        self.session = GameSession(config, self.factory.rules_for(config.kind))
        return f"已重新开始{config.title}，清空棋盘、历史和悔棋用量"

    def act(self, action):
        return self.require_session().execute(action)

    def save(self, path):
        self.store.save(self.require_session(), path)
        return f"已保存局面：{path}"

    def load(self, path):
        # 只有全部读取与重放成功后，才一次性替换当前会话。
        candidate = self.store.load(path, self.factory)
        self.session = candidate
        return f"已读取并覆盖局面：{path}；{candidate.config.title} {candidate.config.size}×{candidate.config.size}"

    def dispatch(self, command):
        try:
            name, args = command.name, command.args
            if name == "new":
                message = self.start(*args)
            elif name == "restart":
                message = self.restart()
            elif name in ("play", "pass", "undo", "resign"):
                message = self.act(Action(name, *args))
            elif name in ("save", "load"):
                message = getattr(self, name)(*args)
            else:
                raise GameError("未知后端指令")
            return Reply(True, message)
        except GameError as exc:
            return Reply(False, str(exc))
