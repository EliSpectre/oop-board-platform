# 棋类对战平台 第一阶段

连牛 · 2026214251 · 计算机技术 · 深计硕61班

五子棋和围棋的双人对战平台，包含命令行和可选的 Tk 图形界面。两种界面共用同一后端，支持8到19路棋盘、悔棋、认负、重新开始、保存和读取。运行对战程序只需要 Python 3.9+ 标准库，GUI 额外要求 Python 安装中包含可用的 Tcl/Tk。

## 启动

```sh
python main.py --ui cli
python main.py --ui gui
```

Windows可双击 `launch_gui.pyw`（需要关联到带Tk的Python），或在本目录使用：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 -Task gui
```

`-Task cli` 启动命令行，`-Task test` 运行测试，`-Task demo` 执行完整演示命令。可用 `-Python '解释器完整路径'` 指定Python。脚本只为当前进程指定执行策略，不修改系统设置。GUI启动器会验证候选Python的Tk组件是否可用。

## 命令

| 指令 | 作用 |
| --- | --- |
| `new gomoku 15` / `new go 9` | 在未开始或已结束时开始指定类型和大小的新局 |
| `restart` | 对局进行中重开当前类型和大小，清空棋盘、历史及悔棋用量 |
| `play 3 4` | 当前方在第3行第4列落子，坐标从1开始 |
| `pass` | 围棋虚着；五子棋会拒绝 |
| `undo` | 撤销最近一步落子、虚着或认负，每方每局最多请求3次 |
| `resign` | 当前方认负，对方立即获胜 |
| `save "local_saves/slot 1.json"` | 保存到指定文件，父目录须存在 |
| `load "samples/saves/go_capture.json"` | 校验后读取覆盖当前对局，可跨棋种恢复 |
| `hints off` / `hints on` | 隐藏或重新显示操作提示 |
| `show` / `help` / `quit` | 显示局面、查看帮助、退出 |

文件路径含空格请加双引号，Windows路径使用正斜线。相对路径相对于当前工作目录；`run.ps1` 会切换到项目目录。图形界面有棋类和大小选择、鼠标落子、主要操作按钮、操作记录、存档路径输入框及命令输入框。

## 棋规约定

- 五子棋：黑先，交替落子，无禁手，横、竖、两条斜线中连续五子及以上获胜；无五连且棋盘占满为平局。
- 围棋：四方向气与棋块，先提对手无气棋块，再检查己方的气；禁止自杀。落子后的棋盘不能与本局当前分支的任何历史棋盘相同，防止立即回提及更长循环。虚着不受同形限制。
- 围棋连续两次虚着，或双方均没有合法落点时，按当前盘面面积计分。己方存活棋子与仅被己方围住的空点各计1分，公共空点不计分，白方加7.5分，提子数不重复加分。
- 本平台采用明确的简化中国式规则配置：面积计分、禁自杀、全局同形。结束前应通过继续行棋把有争议的死子提净；系统不猜测死活，不提供自动死子识别或赛后协商标记。双方虚着表示接受剩余盘面。该约定在界面、视频和文档中均说明。
- 悔棋额度按请求时的当前行棋方计数，不随局面回退而恢复；可以撤销刚结束的一步。认负时当前方不变，所以撤销认负消耗认负方的额度。重新开始重置额度。

规则参考：英国围棋协会的[规则比较](https://www.britgo.org/rules/compare.html)、John Tromp的[全局同形与面积计分说明](https://tromp.github.io/go.html)，以及[五子棋规则与变体说明](https://www.renju.se/rif/proof/chap5.pdf)。本平台没有采用连珠禁手、交换开局、让子或棋钟等比赛附加规则。

## 设计

`GameRules`策略隔离棋种；`GameFactory`在服务内部复用两种无状态策略；不可变`Position`保存悔棋备忘录；`Command`与解析器统一两种客户端的输入；`GameService`门面提供统一后端入口；`InterfaceDirector`安排组件构造顺序，由具体建造者返回界面规划，再构建或渲染界面。

JSON存档记录配置、棋规版本、合法操作事件和派生快照。读取时先在临时会话中重放全部事件，再核对棋盘、行棋方、连续虚着、提子、悔棋额度、历史长度和终局结果，成功后一次替换当前会话。拒绝重复JSON键、未知版本、越界与非法事件、快照不一致、超大文件等。保存使用同目录临时文件、刷新和原子替换，失败时保留旧文件。

存档没有加密或数字签名；能构成另一盘合法棋局的人工修改并不属于损坏。每个文件最多4 MiB，每局最多10000条状态变更事件。此阶段为同屏双人程序，不包含联网、登录、机器人或并发访问同一会话。

## 测试与演示

```sh
python -B -m unittest discover -s tests -v
python -B tools/run_acceptance.py
python -B main.py --script samples/demo_commands.txt
python -B tools/gui_smoke.py
```

57项回归测试通过；另有122条真实客户端验收指令，其中11次非法操作均未改变局面。`results/unit_tests.txt`保存完整测试输出，`acceptance_trace.json`保存逐条命令、反馈和局面。完整演示会写入` samples/saves/`下的示例文件，重新运行会更新这些演示存档。GUI检查需带Tk的Python。

演示视频为 `media/第一阶段演示.mp4`，**4分19.9秒，1280×720，H.264/AAC**。它由真实客户端逐条执行验收指令，再根据实际局面生成画面，配以离线通用中文语音；不是人工桌面录屏，也不模拟鼠标点击。视频画面底部明确说明来源。视频包含主要功能及异常处理，配音稿、章节、逐帧来源说明一并附上。

图形客户端已通过应用自身Tk事件循环中的构建、落子回调、悔棋、提子、提示开关和组件边界检查。当前环境的Computer Use原生连接不可用，没有将绘制的演示帧标作桌面截图。`results/gui_canvas.ps`是Tk Canvas自身导出的真实绘图组件。

## 提交

设计文档位于 `docs/设计文档.pdf`，首页已填写可点击的[公开代码仓库](https://github.com/EliSpectre/oop-board-platform)和[清华网盘演示视频](https://cloud.tsinghua.edu.cn/d/f29c8697422640b9896c/)链接，可以用于网络学堂提交。设计排版源文件在 `docs/report_source/`。

本目录是已经初始化并保留实际Commit记录的本地Git仓库，`.git/`是隐藏目录，请保留。本地已配置 `origin` 并推送至上述公开仓库；视频的清华网盘分享链接已补入设计文档。详细步骤见 `提交说明.txt`。本地提交作者使用姓名及`2026214251@local.invalid`占位邮箱，不冒用真实邮箱；后续可以为新提交设置自己的Git邮箱，既有历史保持原样即可。

## 构建文档或视频

对战程序不需要下面的构建依赖。重新排版PDF需要XeLaTeX和Windows中文字体；可选填写链接脚本需要pypdf。重新生成视频需要Pillow、FFmpeg及WAV配音，Windows可用`tools/narrate.ps1`调用已安装的Microsoft Huihui离线语音生成配音。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/narrate.ps1 -VoiceDirectory '<配音输出目录>'
python tools/make_demo.py --ffmpeg '<ffmpeg路径>' --voices '<配音输出目录>'
```

`docs/build/`、`local_saves/`和缓存不会进入Git。修改代码后应先重新执行验收，再同步更新文档与视频，避免提交过时结果。
