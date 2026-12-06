"""
alert_logger.py - forward-test log for the Nifty scanner (use with nifty_scanner_upstox.py v9.15).

v9.15: three extra columns day_type / vs_day_trend / vix, filled by the scanner (extra=...), and a tally split of WITH vs AGAINST the
day trend. BASELINE now has the replay win rates of every live alert type. An older log file is rewritten with the new columns.

What it does
  1. log_alert():   called by the scanner every time a live CALL/PUT alert is sent. Appends one row to that
                    day's own file alerts/alerts_YYYY-MM-DD.csv (entry, stop, target, context, and how many
                    seconds after the candle closed the alert was created). One CSV per trading day.
  2. resolve_day(): called once after 15:30. Fills in what happened next, from the day's 1-minute candles.
  (v9.4: each row also gets nth_today = alert number of the day and losses_before = earlier losses that day,
   filled in by resolve_day().)
  3. tally():       text summary by alert type (win rate with a 95% range, last-30 rolling rate, and the same
                    test with a 1- and 2-candle late entry). Appended to the end-of-day Telegram message.

How an outcome is decided (same idea as your replay: +risk before -risk within 60 minutes)
  W = target touched first, L = stop touched first, U = neither within 60 minutes (or the day ended).
  If one candle touches BOTH levels the order inside the candle is unknown, so it is counted as L (the
  conservative choice) and flagged in the *_ambig column.
  fixed_*  : +/-RISK_PTS around the entry (30 pts), directly comparable with the +30/-30 numbers in the scanner.
  own_*    : the alert's own stop and a 1R target (what the SUMMARY line at the top of the alert shows).
  d1_*/d2_*: the fixed test, but entering at the CLOSE of the 1st / 2nd candle after the signal candle.
             (An index candle opens almost exactly at the previous close, so "next open" is not a real delay;
             a later close is.)

Index points only: no spread, brokerage, STT or option decay. Subtract your own cost estimate.
"""
import math
import os

import glob

import pandas as pd

LOG_DIR = os.environ.get("ALERT_LOG_DIR", "alerts")      # one CSV per day: alerts/alerts_2026-11-19.csv
HORIZON_MIN = 60
RISK_PTS = 30
COST_PTS = float(os.environ.get("ALERT_COST_PTS", "3"))   # your own round-trip cost in INDEX points (a guess: set it from real charges)
BASELINE = {"OPENING BREAK": 67, "BREAKOUT": 70, "PULLBACK": 62, "VOLUME PRICE": 60, "SWING": 56, "SR BOUNCE": 59, "RANGE BREAKOUT": 50}   # win % from the v9.13 / v9.14 replays (+30 before -30 in 60 min, no costs)

COLS = ["date", "candle_time", "sent_at", "latency_s", "kinds", "signal", "entry", "stop", "target", "risk_pts",
        "ctx_for", "ctx_against",
        "fixed_result", "fixed_min", "fixed_ambig", "own_result", "own_min", "own_ambig",
        "d1_result", "d2_result", "net60", "mfe60", "mae60", "nth_today", "losses_before",
        "day_type", "vs_day_trend", "vix"]


def wilson(wins, n, z=1.96):
    """95% range for a win rate (Wilson interval). Returns (low, high) as fractions."""
    if n <= 0:
        return 0.0, 0.0
    p = wins / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return centre - half, centre + half


def first_touch(d, start, sign, stop, target, horizon=HORIZON_MIN):
    """Walk the candles d.iloc[start : start+horizon]. Returns (result, minutes, ambiguous).
    result: 'W' target first, 'L' stop first (or both in one candle), 'U' neither."""
    w = d.iloc[start:start + horizon]
    for k, (hi, lo) in enumerate(zip(w["High"].to_numpy(), w["Low"].to_numpy())):
        hit_t = hi >= target if sign > 0 else lo <= target
        hit_s = lo <= stop if sign > 0 else hi >= stop
        if hit_t and hit_s:
            return "L", k + 1, True
        if hit_s:
            return "L", k + 1, False
        if hit_t:
            return "W", k + 1, False
    return "U", len(w), False


def fixed_outcome(d, i, sign, entry, risk=RISK_PTS, horizon=HORIZON_MIN):
    """+/-risk test with the entry at `entry`, looking at candles after index i."""
    return first_touch(d, i + 1, sign, entry - sign * risk, entry + sign * risk, horizon)


def day_path(day, log_dir=None):
    """File that holds all alerts of one day (day = 'YYYY-MM-DD')."""
    return os.path.join(log_dir or LOG_DIR, f"alerts_{day}.csv")


def _read(path):
    if not os.path.exists(path):
        return pd.DataFrame(columns=COLS)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in COLS:
        if c not in df.columns:
            df[c] = ""
    return df[COLS]


def levels_for(grp, price, d, risk_pts):
    """Same entry / stop / target the SUMMARY line shows (an alert with its own stop uses it, otherwise +/-risk_pts)."""
    own = next((s for s in grp if "stop" in s and "entry" in s), None)
    entry = float(own["entry"]) if own else float(price)
    stop = float(own["stop"]) if own else entry - d * risk_pts
    risk = abs(entry - stop)
    if risk < 1:                              # a stop at / next to the entry would resolve instantly: use the fixed distance
        stop, risk = entry - d * risk_pts, float(risk_pts)
    return entry, stop, entry + d * risk, risk


def log_alert(candle_time, sent_at, grp, d, price, risk_pts=RISK_PTS, pro=(), con=(), path=None, extra=None):
    """Append one live alert. d = +1 CALL / -1 PUT. Never raises into the scanner's loop (the caller wraps it too).
    Skips an exact duplicate (same day, candle, kinds and direction), e.g. after a restart."""
    path = path or day_path(f"{candle_time:%Y-%m-%d}")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    entry, stop, target, risk = levels_for(grp, price, d, risk_pts)
    kinds = " + ".join(s["kind"] for s in grp)
    latency = (sent_at - (candle_time + pd.Timedelta(minutes=1))).total_seconds()
    row = {c: "" for c in COLS}
    row.update(date=f"{candle_time:%Y-%m-%d}", candle_time=f"{candle_time:%H:%M}", sent_at=f"{sent_at:%H:%M:%S}",
               latency_s=f"{latency:.0f}", kinds=kinds, signal="CALL" if d > 0 else "PUT",
               entry=f"{entry:.2f}", stop=f"{stop:.2f}", target=f"{target:.2f}", risk_pts=f"{risk:.1f}",
               ctx_for="; ".join(pro), ctx_against="; ".join(con))
    row.update({k: str(v) for k, v in (extra or {}).items() if k in COLS and v is not None})   # v9.15: day type, WITH / AGAINST, VIX
    cur = _read(path)
    if os.path.exists(path):                 # an older file with fewer columns: rewrite it with the current ones first
        with open(path, encoding="utf-8") as fh:
            if fh.readline().strip().split(",") != COLS:
                cur.to_csv(path, index=False)
    dup = ((cur["date"] == row["date"]) & (cur["candle_time"] == row["candle_time"])
           & (cur["kinds"] == kinds) & (cur["signal"] == row["signal"])).any()
    if dup:
        return False
    pd.DataFrame([row], columns=COLS).to_csv(path, mode="a", header=not os.path.exists(path), index=False)
    return True


def resolve_day(df, path=None, day=None):
    """Fill the outcome columns for `day` (default: the last day in df) from its 1-minute candles. Returns rows resolved."""
    if df is None or not len(df):
        return 0
    day = day or f"{df.index[-1]:%Y-%m-%d}"
    path = path or day_path(day)
    log = _read(path)
    if log.empty:
        return 0
    d = df[[f"{t:%Y-%m-%d}" == day for t in df.index]]
    n_done = 0
    before_cols = log[["nth_today", "losses_before"]].copy()
    for idx in log.index[(log["date"] == day) & (log["fixed_result"] == "")]:
        r = log.loc[idx]
        t = pd.Timestamp(f"{day} {r['candle_time']}")
        t = t.tz_localize(d.index.tz) if d.index.tz is not None and t.tzinfo is None else t
        if t not in d.index:
            continue
        i = d.index.get_loc(t)
        sign = 1 if r["signal"] == "CALL" else -1
        entry, stop, target = float(r["entry"]), float(r["stop"]), float(r["target"])
        close = float(d["Close"].iloc[i])
        res, mins, amb = fixed_outcome(d, i, sign, close)
        log.loc[idx, ["fixed_result", "fixed_min", "fixed_ambig"]] = [res, str(mins), "1" if amb else ""]
        res, mins, amb = first_touch(d, i + 1, sign, stop, target)
        log.loc[idx, ["own_result", "own_min", "own_ambig"]] = [res, str(mins), "1" if amb else ""]
        for k in (1, 2):
            col = f"d{k}_result"
            if i + k < len(d):
                log.loc[idx, col] = fixed_outcome(d, i + k, sign, float(d["Close"].iloc[i + k]))[0]
        w = d.iloc[i + 1: i + 1 + HORIZON_MIN]
        if len(w):
            best = (w["High"].max() - entry) if sign > 0 else (entry - w["Low"].min())
            worst = (entry - w["Low"].min()) if sign > 0 else (w["High"].max() - entry)
            log.loc[idx, ["net60", "mfe60", "mae60"]] = [f"{sign * (w['Close'].iloc[-1] - entry):.1f}",
                                                          f"{max(0.0, best):.1f}", f"{max(0.0, worst):.1f}"]
        n_done += 1
    # alert number of the day, and how many of the day's earlier alerts had already lost (also for older rows)
    day_rows = log[log["date"] == day].sort_values("candle_time")
    losses = 0
    for k, idx in enumerate(day_rows.index, start=1):
        log.loc[idx, ["nth_today", "losses_before"]] = [str(k), str(losses)]
        losses += int(log.loc[idx, "fixed_result"] == "L")
    if n_done or not before_cols.equals(log[["nth_today", "losses_before"]]):
        log.to_csv(path, index=False)
    return n_done


def _rate(rows, col):
    dec = rows[rows[col].isin(["W", "L"])]
    w = int((dec[col] == "W").sum())
    return w, len(dec), int((rows[col] == "U").sum())


def tally(path=None, last_n=30):
    """Forward-test summary text (empty string if nothing is resolved yet)."""
    files = [path] if path else sorted(glob.glob(os.path.join(LOG_DIR, "alerts_*.csv")))
    frames = [_read(p) for p in files]
    log = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLS)
    log = log[log["fixed_result"] != ""]
    if log.empty:
        return ""
    out = [f"FORWARD TEST ({len(files)} day files in {LOG_DIR}/): {len(log)} resolved alerts, {log['date'].iloc[0]} to {log['date'].iloc[-1]}",
           f"Win = +30 before -30 within 60 min, index points, entry at the signal close. No costs in the win rates; {log['date'].nunique()} distinct trading days."]
    kinds = sorted({k for ks in log["kinds"] for k in ks.split(" + ")})
    for kind in kinds + ["ALL"]:
        rows = log if kind == "ALL" else log[log["kinds"].apply(lambda s: kind in s.split(" + "))]
        w, n, u = _rate(rows, "fixed_result")
        if not n:
            continue
        lo, hi = wilson(w, n)
        line = f"{kind}: {w}/{n} won = {w / n:.0%} (95% range {lo:.0%}-{hi:.0%})" + (f", {u} undecided" if u else "")
        base = BASELINE.get(kind)
        if base is not None:
            line += f" | replay said {base}%"
        if n < 30:
            line += " | too few to judge"
        out.append(line)
        if kind == "ALL":
            for k in (1, 2):
                w2, n2, _ = _rate(rows, f"d{k}_result")
                if n2:
                    out.append(f"  entering {k} candle{'s' if k > 1 else ''} late: {w2}/{n2} = {w2 / n2:.0%}")
            w3, n3, _ = _rate(rows.tail(last_n), "fixed_result")
            if n3:
                out.append(f"  last {min(last_n, len(rows))} alerts: {w3}/{n3} = {w3 / n3:.0%}")
            nth = pd.to_numeric(rows["nth_today"], errors="coerce")
            wf, nf, _ = _rate(rows[nth == 1], "fixed_result")
            wl, nl, _ = _rate(rows[nth > 1], "fixed_result")
            if nf and nl:
                out.append(f"  first alert of the day: {wf}/{nf} = {wf / nf:.0%} | later alerts: {wl}/{nl} = {wl / nl:.0%} "
                           "(replay: 52% vs 70%)")
            lat = pd.to_numeric(rows["latency_s"], errors="coerce").dropna()
            if len(lat):
                out.append(f"  alert latency after candle close: median {lat.median():.0f}s, worst {lat.max():.0f}s "
                           "(before Telegram delivery and your own reaction)")
            vs = rows["vs_day_trend"] if "vs_day_trend" in rows else pd.Series(dtype=str)
            ww, nw, _ = _rate(rows[vs == "WITH"], "fixed_result")
            wa, na, _ = _rate(rows[vs == "AGAINST"], "fixed_result")
            if nw or na:
                out.append(f"  WITH the day trend: {ww}/{nw} = {ww / nw:.0%}" if nw else "  WITH the day trend: none yet")
                out[-1] += (f" | AGAINST: {wa}/{na} = {wa / na:.0%}" if na else " | AGAINST: none yet")
                out[-1] += " (replay: PULLBACK 73% with, 56% against; 18 against alerts only)"
            wa_, na_, _ = _rate(rows, "fixed_result")
            if na_:
                p_ = wa_ / na_
                out.append(f"  expectancy: {p_ * RISK_PTS - (1 - p_) * RISK_PTS - COST_PTS:+.1f} pts/trade after an assumed {COST_PTS:g} pts cost "
                           f"(break-even win rate {0.5 + COST_PTS / (2 * RISK_PTS):.0%}; index points, an option moves less and decays)")
            amb = int((rows["fixed_ambig"] == "1").sum())
            if amb:
                out.append(f"  {amb} alerts touched both levels in one candle (counted as losses)")
    return "\n".join(out)


if __name__ == "__main__":      # python alert_logger.py  -> print the summary of the current log
    print(tally() or "No resolved alerts yet.")
