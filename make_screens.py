#!/usr/bin/env python3
"""Make the combined trade screens from paper_trader.py's daily files.

    python make_screens.py                 # latest day found in ./alerts
    python make_screens.py 2026-12-22      # a chosen day
    python make_screens.py 2026-12-22 --dir alerts --no-video

Reads  paper_DATE.csv and premium_trace_DATE.csv
Writes trade_screens_DATE/ (one PNG per trade), trade_screens_DATE.xlsx and, if ffmpeg is installed, trade_screens_DATE.mp4
Needs  pip install pandas matplotlib openpyxl
"""
import argparse, glob, os, re, shutil, subprocess, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from openpyxl import Workbook
from openpyxl.drawing.image import Image

BG, FG, G, R, B, GREY = "#0f1420", "#e8ecf4", "#22c55e", "#ef4444", "#38bdf8", "#94a3b8"
RULES = ["fixed", "wide6", "wide8", "ladder", "vol2", "tpb", "hold90"]          # panel order
COL = dict(fixed="#f59e0b", wide6="#f472b6", wide8="#2dd4bf", ladder="#c084fc", vol2="#facc15", tpb="#a3e635", hold90="#ffffff")
FPS = 10


def mins(s):                       # minutes after 09:15
    h, m = map(int, str(s).split(":")[:2])
    return h * 60 + m - 555


def hhmm(m):
    m = int(m) + 555
    return f"{m // 60:02d}:{m % 60:02d}"


def money(v):
    return f"{'+' if v >= 0 else '-'}Rs {abs(v):,.0f}"


def style(ax, size=6.5):
    ax.set_facecolor(BG)
    ax.tick_params(colors=FG, labelsize=size)
    for s in ax.spines.values():
        s.set_color("#334155")


def candles(ax, w, lw):
    for m, o, h, l, c in w[["m", "open", "high", "low", "close"]].values:
        col = G if c >= o else R
        ax.vlines(m, l, h, color=col, lw=lw, alpha=.8)
        ax.add_patch(Rectangle((m - .35, min(o, c)), .7, max(abs(c - o), .05), color=col, alpha=.8))


def ladder_moves(text):
    return [(a, float(b), float(c)) for a, b, c in re.findall(r"(\d\d:\d\d) stop ([\d.]+) target ([\d.]+)", str(text))]


def tags(ax, items):               # values outside the right edge, pushed apart
    a, b = ax.get_ylim()
    gap, last = (b - a) * .062, None
    for val, label, col in sorted(items):
        y = val if last is None else max(val, last + gap)
        last = y
        ax.text(1.015, y, label, transform=ax.get_yaxis_transform(), color=col, fontsize=6.5, va="center", weight="bold", clip_on=False)


def panel(fig, slot, r, d, rule):
    e, x = mins(r.entry_time), mins(r[f"{rule}_exit_time"])
    price, net, col = float(r[f"{rule}_exit"]), float(r[f"{rule}_real_pnl_rs"]), COL[rule]
    has_sl = rule != "hold90"      # hold90 has no stop and no target
    levels = []
    if has_sl:
        tg = pd.to_numeric(r[f"{rule}_start_target"], errors="coerce")
        levels = [(e, float(r[f"{rule}_start_stop"]), tg)]
        if rule == "ladder":       # a move applies from the NEXT candle (paper_trader.simulate)
            levels += [(mins(t) + 1, s, g) for t, s, g in ladder_moves(r.ladder_moves) if mins(t) + 1 <= x]
    lo, hi = e - 5, max(x + 4, e + 10)
    w = d[(d.m >= lo) & (d.m <= hi)]
    ax = fig.add_axes([.03 + (slot % 4) * .245, .555 - (slot // 4) * .37, .19, .29])
    style(ax)
    candles(ax, w, .8)
    ys = [w.low.min(), w.high.max(), price, float(r.entry)] + [v for lv in levels for v in lv[1:] if pd.notna(v)]
    pad = (max(ys) - min(ys)) * .08 or 1
    ax.set_xlim(lo - 1, hi + 1)
    ax.set_ylim(min(ys) - pad, max(ys) + pad)
    ticks = [e, x] if x - e > (hi - lo) * .2 else [e]
    ax.set_xticks(ticks, [hhmm(t) for t in ticks])
    ax.axhline(r.entry, color=B, lw=1.3)
    ax.axvline(e, color=B, lw=1, ls=":")
    ax.axhline(price, color=col, lw=3, alpha=.65)
    ax.axvline(x, color=col, lw=1, ls=":")
    for k, (start, sl, tg) in enumerate(levels):
        t0 = ax.get_xlim()[0] if k == 0 else start - .5
        t1 = levels[k + 1][0] - .5 if k + 1 < len(levels) else ax.get_xlim()[1]
        for val, c, i in ((sl, R, 1), (tg, G, 2)):
            if pd.isna(val):
                continue
            ax.hlines(val, t0, t1, color=c, lw=1.5, ls="--", zorder=4)
            if k:
                ax.vlines(t0, levels[k - 1][i], val, color=c, lw=.8, ls=":")
    items = [(float(r.entry), f"IN {float(r.entry):.2f}", B), (price, f"OUT {price:.2f}", col)]
    if levels:
        last = levels[-1]
        items.append((last[1], f"SL {last[1]:.2f}", R))
        if pd.notna(last[2]):
            items.append((last[2], f"TGT {last[2]:.2f}", G))
        if len(levels) > 1:
            items.append((levels[0][1], f"SL0 {levels[0][1]:.2f}", R))
    tags(ax, items)
    ax.scatter(e, r.entry, s=50, marker="^", color=B, edgecolor="white", zorder=6)
    ax.scatter(x, price, s=50, marker="v", color=col, edgecolor="white", zorder=7)
    ax.set_title(f"{rule.upper()}   {money(net)}\nexit {r[f'{rule}_exit_time']}  {r[f'{rule}_reason']}" + ("" if has_sl else "  (no SL/target)"),
                 color=G if net >= 0 else R, fontsize=8.5, weight="bold")


def day_strip(fig, r, d):
    ax = fig.add_axes([.03, .033, .94, .085])
    style(ax)
    candles(ax, d, .5)
    ax.set_xlim(-2, 377)
    names = ["09:15", "10:00", "10:45", "11:30", "12:15", "13:00", "13:45", "14:30", "15:30"]
    ax.set_xticks([mins(n) for n in names], names)
    ax.axvline(mins(r.entry_time), color=B, lw=1.2)
    for rule in RULES:
        ax.axvline(mins(r[f"{rule}_exit_time"]), color=COL[rule], lw=.8)
    ax.set_title("FULL DAY 09:15-15:30  (entry and exit times)", color=FG, fontsize=8)


def trade_screen(fig, emit, r, d, title):
    fig.clear()
    fig.text(.015, .962, title, fontsize=15, color=FG, weight="bold")
    fig.text(.985, .962, f"ENTRY {r.entry_time} @ {float(r.entry):.2f}", fontsize=14, color=B, ha="right", weight="bold")
    for x, label, c in ((.015, "Lines:", FG), (.055, "blue = entry", B), (.125, "red dashed = stop", R),
                        (.22, "green dashed = target", G), (.335, "thick colour = exit", FG)):
        fig.text(x, .928, label, fontsize=9, color=c)
    day_strip(fig, r, d)
    for slot, rule in enumerate(RULES):
        if rule != "ladder":
            panel(fig, slot, r, d, rule)
            emit(3)
    panel(fig, RULES.index("ladder"), r, d, "ladder")
    # ladder step by step (under the ladder panel)
    x = .775
    start_sl = float(r.ladder_start_stop)
    fig.text(x, .455, "LADDER STEP BY STEP", fontsize=11, color=COL["ladder"], weight="bold")
    fig.text(x, .42, f"Start {r.entry_time}:  SL {start_sl:.2f}  TGT {float(r.ladder_start_target):.2f}", fontsize=9, color=FG)
    emit(FPS * 2)
    steps, prev = [], start_sl
    for k, (t, sl, tg) in enumerate(ladder_moves(r.ladder_moves), 1):
        steps.append(f"Step {k}  {t}:  SL {prev:.2f} → {sl:.2f}\n              TGT {tg:.2f}")
        prev = sl
    shown = []
    for k in range(len(steps)):    # keep the last 4 steps on screen when there are many
        for old in shown:
            old.remove()
        shown = [fig.text(x, .385 - j * .045, s, fontsize=8.5, color=FG, va="top") for j, s in enumerate(steps[max(0, k - 3):k + 1])]
        emit(FPS * 2)
    if not steps:
        fig.text(x, .385, "No stop loss change", fontsize=9, color=GREY, va="top")
    y = .385 - max(1, min(len(steps), 4)) * .045 - .01
    net = float(r.ladder_real_pnl_rs)
    fig.text(x, y, f"Exit {r.ladder_exit_time} @ {float(r.ladder_exit):.2f}\n{r.ladder_reason}  {money(net)}",
             fontsize=9, color=G if net >= 0 else R, va="top", weight="bold")
    emit(FPS * 6)


def main():
    ap = argparse.ArgumentParser(description="Combined paper-trade screens")
    ap.add_argument("day", nargs="?", help="YYYY-MM-DD (default: latest)")
    ap.add_argument("--dir", default=os.environ.get("ALERT_LOG_DIR", "alerts"))
    ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args()
    day = a.day
    if not day:
        files = sorted(glob.glob(os.path.join(a.dir, "paper_2???-??-??.csv")))
        if not files:
            sys.exit(f"No paper_YYYY-MM-DD.csv in {a.dir}")
        day = os.path.basename(files[-1])[6:16]
    paper, trace = (os.path.join(a.dir, f"{n}_{day}.csv") for n in ("paper", "premium_trace"))
    for f in (paper, trace):
        if not os.path.exists(f):
            sys.exit(f"Missing file: {f}")
    p, t = pd.read_csv(paper), pd.read_csv(trace)
    p = p[p.status == "DONE"].reset_index(drop=True)
    if p.empty:
        sys.exit("No finished (DONE) trades in this file")
    out = os.path.join(a.dir, f"trade_screens_{day}")
    os.makedirs(out, exist_ok=True)

    fig = plt.figure(figsize=(12.8, 7.2), dpi=150, facecolor=BG)
    video = None
    if not a.no_video:
        if shutil.which("ffmpeg"):
            video = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1920x1080",
                                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                                      out + ".mp4"], stdin=subprocess.PIPE)
        else:
            print("ffmpeg not found: making pictures and Excel only")

    def emit(n=1):
        if video:
            fig.canvas.draw()
            frame = bytes(fig.canvas.buffer_rgba())
            for _ in range(n):
                video.stdin.write(frame)

    wb = Workbook()
    ws = wb.active
    ws.title = "Screens"
    made = 0
    for _, r in p.iterrows():
        d = t[(t.strike == r.strike) & (t.opt_type == r.opt_type)].drop_duplicates("time").sort_values("time").copy()
        if d.empty:
            print(f"No candles for {r.strike} {r.opt_type} ({r.candle_time}): skipped")
            continue
        d["m"] = d.time.map(mins)
        made += 1
        mode = "" if pd.isna(r.get("mode")) else f" {r['mode']}"
        title = f"Trade {made}/{len(p)}  •  {r.signal} {int(r.strike)} {r.opt_type}{mode}  •  {r.kinds}"
        trade_screen(fig, emit, r, d, title)
        png = os.path.join(out, f"trade_{made:02d}.png")
        fig.savefig(png, dpi=150, facecolor=BG)
        row = 1 + (made - 1) * 40
        ws.cell(row, 1, title)
        im = Image(png)
        im.width, im.height = 1280, 720
        ws.add_image(im, f"A{row + 1}")

    # day result
    fig.clear()
    fig.text(.5, .88, f"{day}  result by rule (after charges)", fontsize=28, color=FG, ha="center", weight="bold")
    sm = wb.create_sheet("Summary")
    sm.append(["Rule", "Net after charges (Rs)", "Wins", "Losses"])
    for j, rule in enumerate(RULES):
        v = p[f"{rule}_real_pnl_rs"].astype(float)
        sm.append([rule.upper(), float(v.sum()), int((v > 0).sum()), int((v <= 0).sum())])
        y = .74 - j * .085
        fig.text(.22, y, rule.upper(), fontsize=22, color=COL[rule], weight="bold")
        fig.text(.45, y, money(v.sum()), fontsize=22, color=G if v.sum() >= 0 else R)
        fig.text(.66, y, f"{(v > 0).sum()} W / {(v <= 0).sum()} L", fontsize=22, color=FG)
    sm.column_dimensions["B"].width = 26
    emit(FPS * 6)
    if video:
        video.stdin.close()
        if video.wait():
            sys.exit("ffmpeg failed")
    wb.save(out + ".xlsx")
    print(f"Done: {made} trades -> {out}/ , {out}.xlsx" + (f" , {out}.mp4" if video else ""))


if __name__ == "__main__":
    main()
