"""可选图形客户端。Canvas只负责画面，所有棋规与存档交给GameService。"""
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from .commands import CommandParser, help_text
from .model import GameError
from .service import GameService
from .views import GraphicalBuilder, InterfaceDirector, status_text


class GraphicalClient:
    def __init__(self, root, service=None):
        self.root = root
        self.service = service or GameService()
        self.parser = CommandParser()
        self.hints = tk.BooleanVar(value=True)
        self.root.title("棋类对战平台 · 连牛 2026214251 · 第一阶段")
        self.root.geometry("1120x850")
        self.root.minsize(1010, 780)
        self.root.configure(bg="#f5f2ea")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f2ea")
        style.configure("TLabel", background="#f5f2ea", font=("Microsoft YaHei", 10))
        style.configure("TButton", font=("Microsoft YaHei", 10), padding=(9, 6))
        style.configure("TCheckbutton", background="#f5f2ea", font=("Microsoft YaHei", 10))
        self.shell = ttk.Frame(root, padding=16)
        self.shell.pack(fill="both", expand=True)
        self.shell.columnconfigure(0, weight=1)
        self.shell.columnconfigure(1, weight=0)
        self.shell.rowconfigure(2, weight=1)
        plan = InterfaceDirector().construct(GraphicalBuilder())
        for component in plan.components:
            getattr(self, "build_"+component)()
        self.log("欢迎使用。选择棋类与大小，开始新局；或读取现有存档。")
        self.refresh()

    def build_header(self):
        ttk.Label(self.shell, text="棋类对战平台", font=("Microsoft YaHei", 22, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(self.shell, text="双人同屏 · 五子棋 / 围棋", foreground="#57616a").grid(row=0, column=1, sticky="e")

    def build_controls(self):
        bar = ttk.Frame(self.shell)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 14))
        self.kind = tk.StringVar(value="五子棋")
        self.size = tk.StringVar(value="15")
        ttk.Combobox(bar, textvariable=self.kind, values=("五子棋", "围棋"), state="readonly", width=8).pack(side="left", padx=(0, 8))
        ttk.Label(bar, text="棋盘").pack(side="left")
        ttk.Spinbox(bar, from_=8, to=19, textvariable=self.size, width=4).pack(side="left", padx=(6, 10))
        ttk.Button(bar, text="开始新局", command=self.new_game).pack(side="left", padx=3)
        for text, command in [("重新开始", "restart"), ("悔棋一步", "undo"), ("虚着", "pass"), ("认负", "resign")]:
            ttk.Button(bar, text=text, command=lambda c=command: self.execute(c)).pack(side="left", padx=3)
        ttk.Checkbutton(bar, text="操作提示", variable=self.hints, command=self.refresh).pack(side="right")

    def build_board(self):
        self.canvas = tk.Canvas(self.shell, width=650, height=650, bg="#dcc394", highlightthickness=0)
        self.canvas.grid(row=2, column=0, rowspan=3, sticky="nsew", padx=(0, 16))
        self.canvas.bind("<Configure>", lambda event: self.draw_board())
        self.canvas.bind("<Button-1>", self.click_board)

    def build_status(self):
        self.status = ttk.Label(self.shell, text="", wraplength=365, justify="left", font=("Microsoft YaHei", 11))
        self.status.grid(row=2, column=1, sticky="new", pady=(0, 170))

    def build_history(self):
        panel = ttk.Frame(self.shell, width=365)
        panel.grid(row=2, column=1, rowspan=3, sticky="sew", pady=(155, 0))
        ttk.Label(panel, text="操作记录", font=("Microsoft YaHei", 12, "bold")).pack(anchor="w", pady=(0, 6))
        self.history = ScrolledText(panel, width=38, height=14, font=("Microsoft YaHei", 10), wrap="word", bg="#fffef9", relief="flat")
        self.history.pack(fill="both", expand=True)
        self.history.configure(state="disabled")
        ttk.Label(panel, text="存档路径").pack(anchor="w", pady=(12, 4))
        default = Path(__file__).resolve().parents[1]/"local_saves/quick.json"
        default.parent.mkdir(exist_ok=True)
        self.path = tk.StringVar(value=str(default))
        ttk.Entry(panel, textvariable=self.path).pack(fill="x")
        row = ttk.Frame(panel)
        row.pack(fill="x", pady=6)
        ttk.Button(row, text="保存局面", command=lambda: self.file_command("save")).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(row, text="读取覆盖", command=lambda: self.file_command("load")).pack(side="left", fill="x", expand=True)
        ttk.Label(panel, text="也可输入命令，例如 play 3 4").pack(anchor="w", pady=(8, 4))
        self.command = ttk.Entry(panel)
        self.command.pack(fill="x")
        self.command.bind("<Return>", self.enter_command)
        ttk.Button(panel, text="执行命令", command=self.enter_command).pack(fill="x", pady=(6, 0))

    def build_hints(self):
        self.hint_label = ttk.Label(self.shell, text="", wraplength=1040, foreground="#5c6266")
        self.hint_label.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.message = tk.StringVar(value="准备就绪")
        ttk.Label(self.shell, textvariable=self.message, wraplength=1040, foreground="#173d55").grid(row=6, column=0, columnspan=2, sticky="w", pady=(7, 0))

    def log(self, text):
        self.message.set(text)
        self.history.configure(state="normal")
        self.history.insert("end", text+"\n")
        self.history.see("end")
        self.history.configure(state="disabled")

    def new_game(self):
        kind = "gomoku" if self.kind.get() == "五子棋" else "go"
        self.execute(f"new {kind} {self.size.get()}")

    def file_command(self, name):
        from .commands import Command
        reply = self.service.dispatch(Command(name, (self.path.get(),)))
        if name == "load" and reply.ok:
            config = self.service.session.config
            self.kind.set(config.title)
            self.size.set(str(config.size))
        self.log(("成功：" if reply.ok else "错误：")+reply.message)
        self.refresh()

    def enter_command(self, event=None):
        text = self.command.get()
        self.command.delete(0, "end")
        self.execute(text)

    def execute(self, text):
        try:
            command = self.parser.parse(text)
            if command.name == "quit":
                self.root.destroy()
                return
            if command.name == "help":
                self.log(help_text())
            elif command.name == "hints":
                self.hints.set(command.args[0] == "on")
                self.log("操作提示已"+("显示" if self.hints.get() else "隐藏"))
            elif command.name == "show":
                self.log("已显示当前局面")
            else:
                reply = self.service.dispatch(command)
                self.log(("成功：" if reply.ok else "错误：")+reply.message)
        except GameError as exc:
            self.log("错误："+str(exc))
        self.refresh()

    def refresh(self):
        self.status.configure(text=status_text(self.service.session))
        self.hint_label.configure(text=("点击交叉点落子，黑白双方交替操作。悔棋撤销最近一次落子、虚着或认负；次数按请求时的当前方计算。围棋连续虚着两次结算，死子请在结束前提净。" if self.hints.get() else ""))
        self.draw_board()

    def geometry(self):
        session = self.service.session
        size = session.config.size if session else 15
        width, height = max(100, self.canvas.winfo_width()), max(100, self.canvas.winfo_height())
        side = min(width, height)-74
        return size, (width-side)/2, (height-side)/2, side/(size-1)

    def draw_board(self):
        self.canvas.delete("all")
        size, left, top, step = self.geometry()
        endx, endy = left+step*(size-1), top+step*(size-1)
        for number in range(size):
            x, y = left+number*step, top+number*step
            self.canvas.create_line(left, y, endx, y, fill="#6c542f", width=1)
            self.canvas.create_line(x, top, x, endy, fill="#6c542f", width=1)
            self.canvas.create_text(left-20, y, text=str(number+1), font=("Consolas", 10), fill="#483d2d")
            self.canvas.create_text(x, top-19, text=str(number+1), font=("Consolas", 10), fill="#483d2d")
        for row, col in {(size//2, size//2), (2, 2), (2, size-3), (size-3, 2), (size-3, size-3)}:
            x, y = left+col*step, top+row*step
            self.canvas.create_oval(x-3, y-3, x+3, y+3, fill="#6c542f", outline="")
        if self.service.session is None:
            self.canvas.create_text((left+endx)/2, (top+endy)/2, text="请选择棋类，开始新局", font=("Microsoft YaHei", 18, "bold"), fill="#583f22")
            return
        p = self.service.session.position
        radius = step*.43
        for index, value in enumerate(p.board):
            if not value:
                continue
            row, col = divmod(index, size)
            x, y = left+col*step, top+row*step
            self.canvas.create_oval(x-radius+2, y-radius+3, x+radius+2, y+radius+3, fill="#ac9168", outline="")
            self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill="#22252a" if value == 1 else "#fbfaf5", outline="#11151a" if value == 1 else "#aaa89f", width=1)
            if p.last_move == (row+1, col+1):
                self.canvas.create_oval(x-3, y-3, x+3, y+3, fill="#e07540", outline="")

    def click_board(self, event):
        if self.service.session is None:
            self.log("错误：尚未开始游戏")
            return
        size, left, top, step = self.geometry()
        col, row = round((event.x-left)/step), round((event.y-top)/step)
        if not (0 <= row < size and 0 <= col < size) or abs(event.x-(left+col*step)) > step*.48 or abs(event.y-(top+row*step)) > step*.48:
            self.log("错误：请点击棋盘内的交叉点")
            return
        self.execute(f"play {row+1} {col+1}")


def run_gui():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError("无法初始化Tk，请使用带完整Tcl/Tk的Python，或改用--ui cli") from exc
    GraphicalClient(root)
    root.mainloop()
