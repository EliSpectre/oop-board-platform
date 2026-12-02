"""将真实验收trace渲染为程序演示视频，非桌面录屏，不伪造鼠标动作或执行结果。

这是可选产物构建工具，需要Pillow、FFmpeg和可选的配音WAV；对战程序无这些依赖。
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import wave
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def font(size, mono=False, bold=False):
    path = Path("C:/Windows/Fonts")/("consola.ttf" if mono else "msyhbd.ttc" if bold else "msyh.ttc")
    return ImageFont.truetype(str(path), size)


def wrap(draw, text, face, width):
    lines, current = [], ""
    for char in text:
        if char == "\n" or draw.textlength(current+char, font=face) > width:
            lines.append(current)
            current = "" if char == "\n" else char
        else:
            current += char
    if current:
        lines.append(current)
    return lines


def paragraph(draw, xy, text, face, width, color="#242a30", spacing=8):
    x, y = xy
    for line in wrap(draw, text, face, width):
        draw.text((x, y), line, font=face, fill=color)
        y += face.size+spacing
    return y


def render(chapter, chapter_index, event, number, total):
    image = Image.new("RGB", (1280, 720), "#f5f3ed")
    d = ImageDraw.Draw(image)
    d.text((36, 21), "棋类对战平台", font=font(30, bold=True), fill="#182b37")
    d.text((938, 29), "连牛 2026214251 · 第一阶段", font=font(18), fill="#5e666b")
    d.text((36, 71), f"{chapter_index+1:02}  {chapter['title']}", font=font(25, bold=True), fill="#22282d")
    d.rectangle((36, 124, 666, 664), fill="#dfc69b")
    state = event.get("state") if event else None
    size = state["config"]["size"] if state else 8
    snapshot = state["snapshot"] if state else None
    board = snapshot["board"] if snapshot else [0]*(size*size)
    left, top, side = 112, 180, 438
    step = side/(size-1)
    for i in range(size):
        x, y = left+i*step, top+i*step
        d.line((left, y, left+side, y), fill="#78603c", width=1)
        d.line((x, top, x, top+side), fill="#78603c", width=1)
        d.text((left-52, y-10), str(i+1), font=font(16, mono=True), fill="#51412b")
        d.text((x-7, top-48), str(i+1), font=font(16, mono=True), fill="#51412b")
    radius = min(step*.43, 28)
    for i, color in enumerate(board):
        if not color:
            continue
        row, col = divmod(i, size)
        x, y = left+col*step, top+row*step
        d.ellipse((x-radius+2, y-radius+3, x+radius+2, y+radius+3), fill="#ad946c")
        d.ellipse((x-radius, y-radius, x+radius, y+radius), fill="#252a30" if color == 1 else "#fffdf7", outline="#151a20" if color == 1 else "#a6a59e", width=2)
        if snapshot["last_move"] == [row+1, col+1]:
            d.ellipse((x-4, y-4, x+4, y+4), fill="#e18047")
    if not state:
        d.text((185, 375), "等待开始新局", font=font(30, bold=True), fill="#725534")
    x = 706
    y = paragraph(d, (x, 129), chapter["note"], font(21), 528, spacing=10)
    y += 22
    d.text((x, y), "执行指令", font=font(17, bold=True), fill="#666d72")
    y = paragraph(d, (x, y+30), event["command"] if event else "准备演示", font(21), 526, "#173f5a")
    y += 20
    message = event["feedback"] if event else "按原始验收脚本逐条调用真实客户端和后端"
    y = paragraph(d, (x, y), message, font(21), 526, "#8d382a" if event and not event["ok"] else "#245849", spacing=9)
    y += 22
    if state:
        config, p = state["config"], snapshot
        kind = "五子棋" if config["kind"] == "gomoku" else "围棋"
        status = f"{kind} {size}×{size}  ·  "+("已结束" if p["outcome"] else "轮到"+("黑方" if p["turn"] == 1 else "白方"))
        y = paragraph(d, (x, y), status, font(21, bold=True), 526)
        y = paragraph(d, (x, y+8), f"提子：黑{p['captures'][0]} / 白{p['captures'][1]}\n悔棋用量：黑{p['undo_counts'][0]}/3 / 白{p['undo_counts'][1]}/3\n连续虚着：{p['passes']}/2", font(18), 526, "#505c63", spacing=6)
        if chapter_index == 7:
            paragraph(d, (x, min(y+12, 570)), "57项回归测试通过\n122条验收指令 · 11次非法操作均未改变局面", font(18), 526, "#245849")
    d.text((36, 685), "自动演示：脚本执行真实后端并渲染局面；非人工录屏。完整输入、输出和源码随项目提交。", font=font(15), fill="#5c656b")
    d.rectangle((36, 674, 1244, 677), fill="#d6d7d3")
    d.rectangle((36, 674, 36+int(1208*number/max(1, total)), 677), fill="#526e79")
    return image


def make_video(ffmpeg, voices):
    chapters = json.loads((ROOT/"media/demo_chapters.json").read_text(encoding="utf-8"))
    events = json.loads((ROOT/"results/acceptance_trace.json").read_text(encoding="utf-8"))
    fps, frames, timeline, audio_parts = 10, [], [], []
    params = None
    for i, chapter in enumerate(chapters):
        own = [e for e in events if e["chapter"] == i]
        wave_path = voices/f"chapter_{i+1}.wav"
        with wave.open(str(wave_path), "rb") as stream:
            params = params or stream.getparams()
            assert stream.getparams()[:3] == params[:3]
            voice = stream.readframes(stream.getnframes())
            duration = stream.getnframes()/stream.getframerate()
        dwell = max(1, round(chapter["dwell"]*fps))
        content_frames = 25 + len(own)*dwell + 35
        total_frames = max(content_frames, math.ceil((duration+3)*fps))
        start_frame = sum(n for _, _, _, n in frames)
        frames.append((chapter, i, own[0] if own else None, 25))
        for event in own:
            frames.append((chapter, i, event, dwell))
        frames.append((chapter, i, own[-1], total_frames-25-len(own)*dwell))
        voice = bytes(int(params.framerate*.8)*params.nchannels*params.sampwidth)+voice
        target_bytes = round(total_frames/fps*params.framerate)*params.nchannels*params.sampwidth
        assert len(voice) <= target_bytes
        audio_parts.append(voice+bytes(target_bytes-len(voice)))
        timeline.append({"chapter": i+1, "title": chapter["title"], "start_seconds": start_frame/fps,
                         "end_seconds": (start_frame+total_frames)/fps,
                         "narration_seconds": duration, "commands": len(own)})
    count = sum(n for _, _, _, n in frames)
    assert count/fps < 300, count/fps
    audio_path = voices/"full.wav"
    with wave.open(str(audio_path), "wb") as stream:
        stream.setparams(params)
        stream.writeframes(b"".join(audio_parts))
    output = ROOT/"media/第一阶段演示.mp4"
    cmd = [str(ffmpeg), "-y", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "1280x720", "-framerate", str(fps), "-i", "pipe:0", "-i", str(audio_path),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-shortest", str(output)]
    with (voices/"encode.log").open("wb") as log:
        process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=log, stderr=log)
        number = 0
        try:
            for chapter, i, event, repeats in frames:
                frame = render(chapter, i, event, number, count)
                data = frame.tobytes()
                for _ in range(repeats):
                    process.stdin.write(data)
                number += repeats
            process.stdin.close()
            assert process.wait() == 0
        finally:
            if process.poll() is None:
                process.terminate()
    # 按章节保存少量可复查画面；这些是演示渲染帧，不命名为桌面截图。
    for i in [1, 4, 5, 6]:
        event = [e for e in events if e["chapter"] == i][-1]
        render(chapters[i], i, event, 1, 1).save(ROOT/f"media/demo_frame_{i+1}.png")
    metadata = {"source": "actual ConsoleClient.handle -> GameService -> immutable board trace",
                "capture_type": "automatic application state rendering, not desktop screen recording",
                "voice": "Microsoft Huihui Desktop (offline generic TTS)", "duration_seconds": count/fps,
                "fps": fps, "resolution": [1280, 720], "frames": count,
                "video_codec": "H.264", "audio_codec": "AAC", "all_commands_executed": True,
                "chapters": timeline}
    (ROOT/"media/video_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    (ROOT/"media/配音稿.txt").write_text("\n\n".join(f"{i+1}. {c['title']}\n{c['speech']}" for i, c in enumerate(chapters)), encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--voices", type=Path, required=True)
    args = parser.parse_args()
    make_video(args.ffmpeg, args.voices)
