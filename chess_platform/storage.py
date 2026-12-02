"""JSON存档：严格结构校验、合法事件重放、原子替换；绝不反序列化任意对象。"""
import json
import os
from pathlib import Path
import tempfile
from .model import Action, GameConfig, GameError, integer
from .session import GameSession


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise GameError(f"存档含重复字段：{key}")
        result[key] = value
    return result


def exact_keys(value, names, label):
    if type(value) is not dict or set(value) != set(names):
        raise GameError(f"存档{label}字段不完整或含未知字段")


class JsonGameStore:
    max_bytes = 4 * 1024 * 1024
    rule_version = "area-psk-no-suicide-7.5/freestyle-v1"

    def document(self, session):
        return {"format": "ln-board-platform", "version": 1, "rule_version": self.rule_version,
                "config": {"kind": session.config.kind, "size": session.config.size},
                "events": [a.to_dict() for a in session.events], "snapshot": session.summary()}

    def save(self, session, path):
        path = Path(path)
        data = (json.dumps(self.document(session), ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8")
        if len(data) > self.max_bytes:
            raise GameError("存档超过4 MiB上限")
        temporary = None
        try:
            # 不自动建立拼错的目录，写入错误明确反馈给调用者。
            with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".chess-", suffix=".tmp", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        except (OSError, ValueError) as exc:
            raise GameError(f"保存失败：{exc}") from exc
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def load(self, path, factory):
        try:
            with Path(path).open("rb") as stream:
                data = stream.read(self.max_bytes+1)
        except (OSError, ValueError) as exc:
            raise GameError(f"读取失败：{exc}") from exc
        if len(data) > self.max_bytes:
            raise GameError("存档超过4 MiB上限")
        try:
            document = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                                  parse_constant=lambda x: (_ for _ in ()).throw(GameError("存档含非有限数值")))
            return self.decode(document, factory)
        except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
            raise GameError("存档不是合法UTF-8 JSON") from exc

    def decode(self, document, factory):
        exact_keys(document, ("format", "version", "rule_version", "config", "events", "snapshot"), "根节点")
        if document["format"] != "ln-board-platform" or type(document["version"]) is not int or document["version"] != 1:
            raise GameError("不支持的存档格式或版本")
        if document["rule_version"] != self.rule_version:
            raise GameError("存档棋规版本不匹配")
        config = document["config"]
        exact_keys(config, ("kind", "size"), "配置")
        config = GameConfig(config["kind"], config["size"])
        events = document["events"]
        if type(events) is not list or len(events) > GameSession.max_events:
            raise GameError("存档事件列表不合法或过长")
        candidate = GameSession(config, factory.rules_for(config.kind))
        for number, event in enumerate(events, 1):
            try:
                if type(event) is not dict or type(event.get("type")) is not str:
                    raise GameError("事件类型不合法")
                kind = event["type"]
                if kind == "play":
                    exact_keys(event, ("type", "row", "col"), "落子事件")
                    integer(event["row"], "行号", 1, config.size)
                    integer(event["col"], "列号", 1, config.size)
                    action = Action(kind, event["row"], event["col"])
                elif kind in ("pass", "undo", "resign"):
                    exact_keys(event, ("type",), "事件")
                    action = Action(kind)
                else:
                    raise GameError("未知事件")
                candidate.execute(action)
            except GameError as exc:
                raise GameError(f"存档第{number}条事件不合法：{exc}") from exc
        # 先验证事件是否合法，再核对派生快照；快照不能直接注入棋盘状态。
        expected = json.dumps(candidate.summary(), sort_keys=True, ensure_ascii=True, allow_nan=False)
        try:
            actual = json.dumps(document["snapshot"], sort_keys=True, ensure_ascii=True, allow_nan=False)
        except (ValueError, TypeError, RecursionError) as exc:
            raise GameError("存档快照不合法") from exc
        if actual != expected:
            raise GameError("存档快照与合法事件重放结果不一致")
        return candidate
