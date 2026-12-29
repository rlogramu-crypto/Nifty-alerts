"""
Nifty 50 multi-signal scanner v9.18 (Upstox) -> Telegram alerts. Places NO orders.
Educational tool only. Not financial advice.

v9.18 change: NEW live alert TREND PULLBACK (paper-trade it first; TPB_ENABLED = False turns it off).
On a TREND day (the 10:15 DAY TYPE rule: first hour bigger than DAYTYPE_MIN_FH_PTS AND futures on the same side of VWAP) a pullback to EMA21 that
closes back in the trend direction is sent as a CALL / PUT idea, 10:30 to 14:00, one idea at a time (TPB_COOLDOWN_MIN). Needs EMA21 vs EMA50 and
futures vs VWAP on the trend side. Stop idea 25 pts, target idea 40 pts, time exit idea 90 min (ATM option moves roughly half of that).
Replay of 47 days (1 Oct - 11 Dec 2026), next-candle entry, 2 pts cost, one position at a time: 50 trades, 52% hit +40 before -25 (90 min),
+6.8 pts a trade; other exits (30/30/60: 67%, +8.0 on 61) were also positive. The same trigger on NON-trend days: 42% won, about 0 a trade, so the
day-type filter is what matters. Weak points: only 24 trend days, the top 3 days gave most of the profit, max drawdown about 220 pts, no option
premiums in the test. Chosen on the same data it was measured on: expect less live. TPB is not chop-filtered and not flip-blocked (as tested).

v9.15 change (DAY TYPE, VWAP combine rule, India VIX, option / OI context; tested on the 38 days 1 Oct - 27 Nov 2026, no costs):
(1) DAY TYPE message at 10:15: first-hour move (open to the 10:15 close) and futures-vs-VWAP side. TREND UP / DOWN = first hour bigger than
DAYTYPE_MIN_FH_PTS (91, the median) AND futures on the same side of VWAP. Otherwise SMALL FIRST HOUR or MIXED. In the 38 days the trend days had the
first-hour direction right about 92% (12 days, avg 262 pts in that direction); all other days 77% (26 days, avg 89 pts).
(2) DAY TREND alert (once a day, 10:15 to 10:45): the combined rule above as a BUY CALL / BUY PUT idea, entry at the 10:15 close, stop idea at the
opposite end of the first-15-minute range, exit idea 15:15. Backtest: hold to 15:15 +87 pts avg, 79% won, 19 trades; with the range stop 74% won. The
threshold was the median of the same days, so expect less live. DAYTREND_ALERT = False turns it off. Results go to alerts/daytype_results.csv.
(3) Other alerts after 10:15 get a line saying whether they are WITH or AGAINST the day trend. PULLBACK won 73% with it (90 alerts) and 56% against
(18 alerts). DAYTYPE_MODE = "tag" (default) only labels; "block" drops DAYTYPE_BLOCK_KINDS alerts that go against a TREND day; "off" = nothing.
(4) India VIX (previous close, today's value) as an information line. In the 38 days it did NOT predict trend or range (correlation about 0), so it is never a filter.
(5) Futures OI at 10:15 (rising / falling over 15 candles) and the option line (PCR, OI walls, IV) are added to the DAY TYPE message. Rising OI days were bigger
(313 vs 113 pts avg) but that is only 9 days with option data: information, not a filter. (6) DAY TREND CHANGE (information only): "DAY TREND WEAKENING" when a trend day's price is back through the day open for DAYTREND_FLIP_HOLD candles, and
"DAY TREND REVERSED" when the other side then meets the trend rule. Not a trade idea and not paper-traded: following the reversal lost in the 38 days.
(10) v9.17 S/R CHECK line on every CALL / PUT alert: the nearest opposing support / resistance now also includes the India VIX 1-sigma day range (SR_USE_VIX), and is read together with futures OI, PCR and the option OI walls. SR_ROOM_MODE = "tag" (default) only labels; "block" holds back WEAK alerts and saves them to alerts/sr_heldback.csv.
(8) v9.16 NEW live alert NR BREAKOUT (narrow-range day): when yesterday's range was among the NR_RANK smallest of the last NR_LOOKBACK sessions, the FIRST 5-minute close beyond the
09:15-09:29 range (09:30-11:30) is sent as a CALL / PUT idea (once a day, paper-traded). NOT back-tested: judge it on paper first. (9) v9.16 BREAKOUT now needs futures open interest
NOT falling over the last OI_WINDOW candles (BREAKOUT_OI_CONFIRM = False turns it off; no OI data = allowed). Held-back alerts are printed in the log.
(7) NEW live alert RANGE BREAKOUT (chart pattern, all days): the last six 5-minute bars (30 minutes) fit inside RB_MAX_RANGE (60) points and the
5-minute bar that just closed finishes above their high (CALL) or below their low (PUT). 10:16-14:00, one alert per 30 minutes. 38-day test, ATM option,
stop 15 / target 30 / 45-minute hold, costs included: 128 trades, 45% won, +Rs 8,675, only Rs 68 a trade. WITH the day trend 53% won (43 trades, +Rs 6,555), on days
with no trend 38% (61 trades, -Rs 3,623). It is sent and paper-traded on every day as asked; the alert says which kind of day it is. Not exposed to the chop / flip filters.
Everything has its own switch in the v9.15 settings block.

v9.14 change (rule changes, from a replay of 33 days 1 Oct - 30 Nov 2026, +30/-30 within 60 min, index points, no costs):
(1) NEW live alert SR BOUNCE (price-action support / resistance): swing highs / lows on 5-minute candles (3 candles each side, today
only, plus yesterday's high / low) are merged into zones (12 pts); a zone needs SRB_MIN_TOUCHES (2) touches. CALL = a candle dips into a
support zone and closes back above it green; PUT = the mirror at resistance. CALL needs EMA21 > EMA50 and futures above VWAP, PUT the
reverse. 09:30 to 14:00. Stop / target +/-30 like BREAKOUT / PULLBACK. Paper-traded like every other alert.
(2) PULLBACK start is unchanged (10:00). A 11:00 start looked better on the raw signals but lost 135 pts in the full replay.
(3) BREAKOUT stops 14:00 (was 14:30): 14:xx+ breakouts lost 38 pts on 14 trades (full replay: BREAKOUT +266 -> +304).
(4) SWING needs EMA21/EMA50 and futures VWAP on the signal's side (SWING_TREND_CONFIRM); it replaces the old against-the-open block for
SWING. Swings with trend + VWAP agreeing made +232 pts on 41, the rest lost 99 on 75 (November only: small sample).
(5) PAPER_ONLY_KINDS is empty: every live alert is paper-traded, so the paper record is complete.
(6) SAME_DIR_COOLDOWN_MIN: optional, default 0 = off. Full replay: a 15-minute same-direction cooldown cut profit from +2,229 to +1,595 pts, so it stays off.
(7) Telegram errors no longer print the request URL (it contains the bot token).
All of this was chosen on the same data it was measured on: expect less live. Every change has its own switch / setting.
v9.13 change: SUPPORT / RESISTANCE line in every live CALL/PUT alert (information only, nothing is blocked, no signal rule changed).
Levels used: previous day high / low / close, today's high / low so far (before the signal candle), opening-range high / low, round
numbers every SR_ROUND_STEP (100) points, and the biggest call / put OI strikes from the option chain. The alert shows the nearest
support below and resistance above with the distance in points, and warns when the opposing level is within SR_NEAR_PTS (25) points
(CALL with resistance close, PUT with support close). SR_ENABLED = False turns it off. Levels that fail to load are skipped silently.
v9.13 also: PULL_NO_ENTRY_AFTER 14:30 -> 14:00; new VP_LAST (default 15:30 = no limit, same as before). Full replay of all alerts, 37 days
(1 Oct - 27 Nov 2026, +30 before -30 within 60 min): BREAKOUT 70% (33) | PULLBACK 62% (74) | OPENING BREAK 67% (9) | VOLUME PRICE 60% (190) |
SWING 56% (72, held-to-next-swing result differs) | TREND REVERSE 54% (54) | INDICATION 32% (19). Futures candles were rebuilt from the CSV
(close only), so the numbers are close to, not identical with, the live ones. No costs or slippage.
v9.12 change (SWING is back, merged into the v9.11 scanner, with time cut-offs; nothing else changed):
(1) SWING alert restored exactly as in v9.7 (40-pt reversal off a day top / bottom, stop 5 pts beyond the extreme, held to the next
swing signal or 15:00, stop-hit / exit messages, end-of-day swing lines). SWING_LAST = (14, 0): no new SWING alert from 14:00.
(2) BREAKOUT_LAST = (14, 30): no new BREAKOUT alert from 14:30.
(3) After those times there is NO paper trade for them: PAPER_ONLY_KINDS = (BREAKOUT, SWING) opens simulated trades only for alerts that
include one of these two types, so from 14:30 the remaining alerts (e.g. VOLUME PRICE, PULLBACK) are alert-only. An already open swing
idea still gets its stop-hit / exit message after 14:00. SWING settings are TUNED on 37 days (1 Oct - 27 Nov 2026): buffer 15, min bars 3, cooldown 15 (was 5 / 5 / 10), pts stay 40.
With the 14:00 cut-off: all days +1,932 pts, 46% won, max drawdown 450 (old settings +1,757, 44%, 648); held-out last 13 days +213 vs +114.
Small sample, no costs, chosen on the same data: expect less live. With a 13:30 cut-off the same settings did better (+2,210).
v9.10 change (two additions, no signal rule changed, nothing is blocked):
(1) EXPIRY DAY line. On the day of the Nifty weekly (or monthly) option expiry every live CALL/PUT alert gets one extra
information line (option premiums decay fast, spreads can be wide). The expiry date comes from the same instruments file
as the option chain, so holiday shifts (e.g. Monday 23 Nov 2026) are handled. In the 35-day replay expiry days did as well
as other days (66% vs 62% won on 35 alerts), so nothing is blocked. EXPIRY_NOTE = False turns the line off.
(2) DRIFT CHECK for the VOLUME PRICE alert. After the close the day's VOLUME PRICE alerts are scored (+30 before -30 within
60 min, else the 60-minute net, same test as the replay) and added to alerts/vp_drift.json. The end-of-day message gets one
line with the win rate of the last DRIFT_WINDOW (30) alerts, and when that is below DRIFT_MIN_WIN_PCT (50) a separate
warning message is sent. Keep the alerts/ folder between days (like the alert CSVs), otherwise the history restarts.
The replay was about 62% won, so a live reading below 50% over 30 alerts is a sign the edge has gone, or a market change.

v9.9 change: VOLUME PRICE accuracy upgrade, and NO time block (it can fire any time from the 31st candle, about 09:46, to the
close). Two new filters: (a) 30-minute momentum must agree with the signal by at least VP_MOVE30_MIN (30) points;
(b) the 3-candle move must be smaller than VP_MOVE_MAX (20) points, so the alert does not chase an already stretched move.
Replay of 35 days (1 Oct - 25 Nov 2026), the real detector + 15-min cooldown, +30 / -30 within 60 min, whole session:
  before (v9.8 rules, no time block): 396 signals, 58.3% won, +5.3 pts per trade (Oct 57% / Nov 60%)
  after  (v9.9):                      181 signals, 62.4% won, +7.5 pts per trade (Oct 59% / Nov 67%)
Honest read: a modest gain (about +4 points of win rate, +2 pts per trade), not statistically proven on 35 days. Many
other filter combinations (VWAP distance, position in the day range, EMA21/50, 15-min net volume) were tried and all
landed on the same 62-64% plateau, so there is no hidden better combination in this data. Caveats: one strongly rising
period (Nifty ~22,400 to ~25,800), no costs or slippage, filters chosen on the same data: expect less live.
The 14:30 cut-off and 09:20 start of v9.8 are removed; the first alerts need 31 candles of history.

v9.8 change: (1) SWING alert removed completely (detection, stop / exit messages, settings, end-of-day swing lines).
(2) NEW live alert VOLUME PRICE: volume + price move with futures-VWAP confirmation. CALL = price up over the last 3
candles with volume UP (avg >= 1.5x) or DOWN (avg <= 0.7x) AND futures above VWAP; PUT is the mirror image. Also needs
RSI in a sane zone, no volume spike above 15x in the last 3 candles (rollover / data spikes), 09:20 to 14:30 only,
15 min cooldown, stop / target 30 pts (same as BREAKOUT / PULLBACK). Replay of 35 days (1 Oct - 25 Nov 2026, +30 / -30
within 60 min): about 6 in 10 won on ~357 signals, average about +6 pts per trade before costs, positive in both October
and November. Thin edge: use your own stop. Not chop-filtered and not "against the open"-filtered (the replay did not
use those). Tune the VP_* settings.

v9.7 change: the day's PREMIUM TRACE file (alerts/premium_trace_YYYY-MM-DD.csv: each paper trade's 1-minute option
prices) is sent to Telegram after the close, next to the paper-trade CSV and the alerts CSV. Nothing else changed.

v9.6 / v9.5 change: PAPER TRADING (no real orders, no signal rule changed). Every live CALL/PUT alert (SWING included,
unless listed in PAPER_SKIP_KINDS) also opens simulated option trades: one on the CE (CALL) or PE (PUT) priced 20-25 in the
option chain and one on the ATM option. Each is replayed four ways (fixed stop 3 / target 10; a ladder; wide 6/15;
wide 8/20; ATM stops scaled by delta / 0.3), after the close, from the option's 1-minute candles. Saved to
alerts/paper_YYYY-MM-DD.csv, added to the end-of-day message (with a breakdown by alert type) and sent as a file.
See paper_trader.py. If paper_trader.py is missing, or PAPER_TRADING is False, the scanner runs as before.

v9.4 change: (1) LATE-CANDLE WAIT. On 19-20 Nov, 6 of 9 alerts were created ~69 s after their candle closed
instead of ~9 s, because the feed often has the just-closed minute late and the scanner only caught it on the next pass.
Now, if the index or futures feed is missing the candle that just closed, it re-fetches every 4 s (until second 45 of the
minute) before judging. No signal rule changed. (2) The alert log gets two columns, nth_today and losses_before, and the
forward-test summary compares the first alert of the day with the later ones.

v9.3 change: FORWARD-TEST LOG (no signal rule changed). Every live CALL/PUT alert is appended to that day's own file
alerts/alerts_YYYY-MM-DD.csv by alert_logger.py (the same CSV is also sent to Telegram after the close) (entry, stop, target, context, seconds after the candle closed). After 15:30 the outcomes are filled in
(+30/-30 in 60 min, the alert's own stop/1R, and the same test with a 1- and 2-candle late entry) and a FORWARD TEST
summary is added to the end-of-day Telegram message. If alert_logger.py is missing the scanner runs as before.
Also: version labels in the startup message fixed.

v9.1 change: replay of 28 days (1 Oct - 16 Nov 2026, +30 before -30 within 60 min, same-code replay):
  live set (OPENING BREAK 60% on 10, BREAKOUT 67% on 27, PULLBACK 70% on 46) = 67% on 83 decided alerts (95% range 57-78%).
  - CONTEXT_GATE is now OFF. In the replay only 2 of 89 alerts had 2+ readings against, so it changed nothing, and alerts with
    flow against them won 81% (17) vs 64% with flow for: no sign that flow, combos or the old A/B/C grade predict anything.
    The grade was removed from the summary for that reason (grade A won 63%, no context 71%).
  - the SUMMARY now carries the OPTION PARAMETERS (PCR, biggest call/put OI strikes, OI change today, ATM IV) and the FUTURES OI
    read (long/short buildup, covering, unwinding over 15 candles). Option and OI data exist for one day only (16 Nov, no live-kind
    alert that day), so these are information, never a filter.
  - nothing else was changed: time-of-day and direction splits of the 83 alerts were noise, not worth fitting to.

v9.0 change: ACCURACY + TELEGRAM SUMMARY.
  - every CALL/PUT alert now opens with a 4-line SUMMARY (direction, entry, stop, target, context for/against, grade A/B/C)
    so the decision fits on one phone screen; the detail lines follow below it
  - CONTEXT GATE: a live alert is dropped when CONTEXT_MAX_AGAINST (2) or more independent context readings (net volume flow,
    volume+price combination, option chain) point against it. Flow, combos and options were never validated as filters, so
    two-against is a deliberately high bar. Set CONTEXT_GATE = False to turn it off. Replay/summary does not apply it.
  - PULLBACK back to 10:00-14:30 only (the v8.4 replay: 45% before 10:00, 40% after 14:00; v8.5 removed it by accident)
  - STALE FEED GUARD: no live alert if the newest candle is more than STALE_MAX_MIN (4) minutes old
  - stop / target idea: OPENING BREAK and SWING keep their own stop; BREAKOUT and PULLBACK use +/-ALERT_RISK_PTS (30), the same
    +30/-30 test the win rates above were measured with
  - Telegram messages longer than 4,000 characters (the end-of-day summary can be) are split instead of rejected

v8.9 change: every option reading is saved to option_YYYY-MM-DD.csv (OPTION_CSV, every 5 minutes, one file a day) with
time, expiry, spot, ATM strike, near-the-money call/put OI, PCR (near and whole chain), biggest call/put OI strikes,
ATM IV and the call/put OI change since the first reading of the day. Send these files with the nifty_ CSVs to backtest.

v8.8 change: OPTION CHAIN context on CALL/PUT alerts (information only): near-the-money PCR, biggest call/put OI
strikes (resistance/support), OI change since the first reading of the day, ATM IV. Flags "against this signal" when a
CALL sits just under big call OI, a PUT just over big put OI, or OI is building against the signal. Fetched from the
Upstox option chain (v2/option/chain) every 5 minutes. NOT backtested (your CSV files have no option data) and the
live API call was not tested here, so it is context only. If the fetch fails the line is just left out.

v8.7 change: VOLUME + PRICE combination (6 cases: volume up/down x price up/flat/down), information only.
It adds one line to CALL/PUT, TREND and VOLUME SPIKE messages and sends its own message when the combination
changes and holds 3 candles (about 6 a day). A line says "against this signal" when the combination points the
other way. Replay of 27 days: on their own the combinations did NOT predict the next 15 minutes (about 50% up
in every case), so they are context, never a signal. Settings: COMBO_* below.

v8.6 change: VOLUME SPIKE alert to Telegram (information only). Sent when a candle's futures volume is at least
VOL_ALERT_X (4.0) times the 20-candle average, at most one per 15 minutes, not in the first 15 minutes. It says
whether the candle was buying (up) or selling (down), the volume, net volume and RSI. It never changes a CALL/PUT signal.
Edit the VOLUME SPIKE settings below (VOLUME_ALERT = False turns it off).
v8.5 change: no time blocks, alerts from 09:15 to 15:30.

v8.4 change: accuracy tuning from a replay of 27 trading days (1 Oct - 13 Nov 2026). Win = +30 pts before -30 pts
within 60 minutes (a symmetric test, so ~50% is chance). Same-code replay, raw signals before any filter:
  BREAKOUT 63% (39) | PULLBACK 62% (86) | OPENING BREAK 60% (10) | SWING 54% (246) | FAKE BREAKOUT 42% | TREND REVERSE 51% | INDICATION 50%
  - PULLBACK is now sent live (best signal in the replay), only 10:00-14:30 (before 10:00 it won 45%, after 14:00 40%)
  - the chop filter (3+ VWAP or EMA9/21 crosses in 30 candles) now also blocks BREAKOUT and PULLBACK:
    BREAKOUT 63% -> 72%, PULLBACK 62% -> 69%
  - the opposite-direction cooldown (30 min) now also applies to BREAKOUT
  - live set after filters: about 3 alerts a day, about 68% won, Nov 2-13 (7 days) 91% on 11 alerts
  SWING, FAKE BREAKOUT, TREND REVERSE and INDICATION stay summary-only. Small sample, no costs or slippage, index points.

v8.3 change: ACCURACY MODE (ACCURACY_MODE = True). Fewer, stricter alerts, built for a range day like 9 Nov 2026 where
the older rules flipped CALL/PUT about 20 times. Not back-tested yet, so check it on your CSV days before trusting it.
  - only OPENING BREAK and BREAKOUT are sent live (the two with the best past numbers); SWING, PULLBACK and FAKE
    BREAKOUT are counted in the end-of-day summary only
  - OPENING BREAK is skipped when its stop (range middle) is more than OB_MAX_RISK_PTS from the entry (a spiky
    first candle makes the range far too wide)
  - no alert in the opposite direction within FLIP_COOLDOWN_MIN minutes of the last live alert (BREAKOUT is exempt and always sends)
  - SWING / PULLBACK / FAKE BREAKOUT are blocked when the last CHOP_WINDOW candles crossed VWAP or EMA9/EMA21
    CHOP_MAX_CROSSES times or more (only matters if you add them back to LIVE_KINDS)
  - SWING / PULLBACK / FAKE BREAKOUT against price vs the day's open are blocked instead of tagged (BREAKOUT is exempt)
  Set ACCURACY_MODE = False to get the v8.2 behaviour back.

v8.2 change: NET BUYING / SELLING VOLUME (context only, no signal rule changed). Futures volume of each 1-minute
candle is counted as buying if the futures candle closed above the previous close and as selling if below.
  - alerts and the TREND message carry "Net volume last 15m" and say when the flow is against the signal
  - the per-candle console line shows the same figure
  - the end-of-day summary lists net volume hour by hour next to the price move, and the high-volume candles
    (2x+) that came at an RSI extreme (possible exhaustion)
  Why: on 9 Nov 2026 the volume spikes alone did not give direction (correlation with the move's direction about
  0.06), the sustained net flow did. One day only, a rough proxy (a whole candle is given to one side), so it is
  shown, not used as a filter. Tune the FLOW_* settings.

v8.1 changes (checked on 23 trading days, 1 Oct - 9 Nov 2026):
  - TREND REVERSE is no longer sent live: 33 alerts, 36% won, -286 pts (the last 5 on 9 Nov all lost). Still counted in the summary.
  - SWING alerts that go against price vs the day's open are tagged "lower odds" (51% won with the open, 38% against).

v8 change: new SWING alert (top/bottom reversal). Replay of the 12 days (8-26 Oct 2026), held until the next swing
signal or 15:00, stop 5 pts beyond the swing extreme, no new swing alert after 13:30:
  - a 40-pt reversal off a swing bottom = BUY CALL, off a swing top = BUY PUT (the two sides must alternate)
  - 89 signals, about 44% won, +1,121 pts in total; positive on 10 of 12 days. Small sample, chosen on the same
    12 days, no costs or slippage, index points (not option premium). The profit comes from a few big runs.
  - it is late by design: a top or bottom is only confirmed after SWING_PTS of reversal. Tune the SWING_* settings.
  - a swing alert also tells you when it flips an open swing idea, a "SWING STOP HIT" alert follows if the stop
    is touched, and an exit idea is sent at 15:00.
  Everything else is unchanged from v7.

v7 changes, all based on a replay of 12 trading days (8-26 Oct 2026). Small sample, so re-test on new days:
  1. TIME RULES   no new alert after 13:30 (25 signals after 13:30 lost 317 pts net at 60 min),
                  and no BREAKOUT after 12:00 (before 12:00: 10 of 13 won; after 12:00 it was flat or negative).
  2. INDICATION   no longer sent live (10 signals, 3 won, -637 pts at 60 min). Still counted in the end-of-day summary.
  3. OPENING BREAK now sent live, with a stop at the middle of the first-15-minute range and an exit idea at 15:15
                  (10 trades, 7 won, +1,179 pts held to 15:15). A "stop hit" alert follows if price touches the stop.
  4. The day's high or low was set by 09:48 on all 12 days, so the opening-range extremes are the levels that matter.

Alert types (each labelled with a confidence level):
  OPENING BREAK  MEDIUM   first close beyond the 09:15-09:29 range before 10:00 (earliest entry, has a stop idea)
  BREAKOUT       HIGH     strong, high-volume break of the day's range that holds 2 candles (before 12:00 only)
  FAKE BREAKOUT  LOWER    high-volume break that fails and closes back inside the range
  PULLBACK       LOWER    trend continuation: bounce against the trend fails
  TREND REVERSE  summary only (not sent live since v8.1)  fresh EMA cross + VWAP flip + break of recent structure
  SWING          MEDIUM   40-pt reversal off a day top (PUT) or bottom (CALL), held to the next swing signal, none from 14:00 (v9.12)
  VOLUME PRICE   MEDIUM   3-candle move with volume up/down + futures VWAP + 30-min momentum confirmation, any time (v9.9)
  INDICATION     summary  early read on 8-24 candles, counted at end of day only
  TREND          info     UP / DOWN status when the weak-trend score holds 10 min (context, not an entry)

Env vars: UPSTOX_ACCESS_TOKEN, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
"""
import gzip
import json
import math
import os
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests

try:
    import alert_logger          # v9.3 forward-test log; optional
except ImportError:
    alert_logger = None
try:
    import paper_trader          # v9.5 paper trading on options; optional
except ImportError:
    paper_trader = None
PAPER_TRADING = True             # v9.6: simulate an option trade for every live alert (no real orders)
PAPER_ONLY_KINDS = ()   # v9.14: empty = paper-trade every live alert. Old value was ("BREAKOUT", "SWING"). # v9.11: paper-trade ONLY alerts that include one of these types (empty tuple = all live alerts). SWING is back in v9.12; from 14:00 (SWING) and 14:30 (BREAKOUT) those types stop, so later alerts are alert-only
PAPER_SKIP_KINDS = ("VOLUME PRICE", "SWING", "PULLBACK")   # alert types that get NO paper trade (the alert is still sent). 23 Nov-10 Dec, 134 ATM paper trades: VOLUME PRICE (59) and SWING (22) lost on all 4 exit rules, PULLBACK (28) was about break-even. () = every live alert is paper-traded

INDEX_KEY = "NSE_INDEX|Nifty 50"
INSTR_URL = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
REFRESH_SECONDS = 60

# ---- v7 time rules (edit to tune) ----
NO_NEW_AFTER = (15, 30)      # alerts allowed through the whole session (09:15 to 15:30)
BREAKOUT_LAST = (14, 0)       # v9.14: no new BREAKOUT alert from 14:00 (was 14:30)

# ---- v8 SWING top/bottom settings (edit to tune) ----
SWING_PTS = 40               # reversal, in points, off the extreme that confirms a top or bottom
SWING_MIN_BARS = 3           # the extreme must be at least this many candles old (v9.12 tuned, was 5)
SWING_COOLDOWN_MIN = 15      # minutes between swing signals (v9.12 tuned, was 10)
SWING_STOP_BUFFER = 15       # stop idea = swing extreme +/- this many points (v9.12 tuned, was 5)
SWING_EMA_CONFIRM = False    # True: CALL needs close above EMA9, PUT needs close below (no consistent gain in the replay)
SWING_START = (9, 20)        # swing tracking starts here (the first 5 candles are ignored)
SWING_EXIT = (15, 0)         # exit idea for an open swing idea; also the last candle used in the end-of-day result
VP_LAST = (15, 30)           # v9.13: no NEW VOLUME PRICE alert from this time. 15:30 = no limit (as v9.9). Replay: 154 alerts before 14:00 won 65%, 36 from 14:00 won 42% -> (14, 0) is worth trying
SR_ENABLED = True            # v9.13: support / resistance line in live alerts (information only)
SR_NEAR_PTS = 25             # warn when the opposing level is this close (CALL: resistance above, PUT: support below)
SR_ROUND_STEP = 100          # round-number levels every this many points (100 -> 25,800 / 25,900 / 26,000 ...)
SR_USE_OI_WALLS = True       # also use the biggest call (resistance) / put (support) OI strikes from the option chain
SR_MERGE_PTS = 5             # levels this close to the nearest one are shown together
SWING_LAST = (14, 0)           # v9.12: no NEW SWING alert from this time (an open swing idea still gets its stop / exit message)
SWING_TREND_CONFIRM = True   # v9.14: SWING needs EMA21/EMA50 and futures-vs-VWAP on the signal's side (replaces the against-the-open block for SWING)
SRB_ENABLED = True           # v9.14: SR BOUNCE alert (price-action support / resistance)
SRB_FIRST = (9, 30)          # no SR BOUNCE before this time
SRB_LAST = (14, 0)           # no NEW SR BOUNCE from this time (14:xx won 41% in the replay)
SRB_SWING_N = 3              # a swing high / low = highest / lowest of this many 5-minute candles on each side
SRB_ZONE_PTS = 12            # swing levels this close together are one zone
SRB_MIN_TOUCHES = 2          # a zone needs this many swing touches
SRB_BUF = 6                  # the candle must reach within this many points of the zone (and not pierce it by more than 2x)
# ---- v9.15 DAY TYPE / VWAP combine rule / India VIX (edit to tune) ----
DAYTYPE_ENABLED = True       # day type message at DAYTYPE_AT + WITH / AGAINST line on live alerts
DAYTYPE_AT = (10, 15)        # first-hour read happens on the candle at this time
DAYTYPE_MIN_FH_PTS = 91      # first-hour move must be bigger than this (the median of 38 days) AND futures on the same side of VWAP = TREND day
DAYTYPE_MODE = "tag"         # "tag" = label only (default), "block" = drop DAYTYPE_BLOCK_KINDS against a TREND day, "off"
DAYTYPE_BLOCK_KINDS = ("PULLBACK", "SWING")   # used only in "block" mode. PULLBACK: 73% with the trend, 56% against (18 against alerts). SWING tops / bottoms: 62% with, 33% against (30 vs 40 alerts, +30 before -30 in 60 min)
DAYTREND_ALERT = True        # once a day BUY CALL / PUT idea on a TREND day (entry 10:15 close, exit 15:15)
DAYTREND_LAST = (10, 45)     # no DAY TREND alert if the scanner only sees the day type after this time (entry would be stale)
DAYTREND_EXIT = (15, 15)     # exit idea time (also used for the end-of-day result)
DAYTREND_CHANGE_ALERT = True # information alerts when a TREND day changes direction: WEAKENING (first-hour move erased) and REVERSED. Never a trade idea, never paper-traded
DAYTREND_FLIP_HOLD = 3       # candles the change must hold before the alert is sent
RB_ENABLED = True            # RANGE BREAKOUT alert (chart pattern): 30-minute tight range, then a 5-minute close beyond it
RB_BARS = 6                  # 5-minute bars that must fit inside the range (6 = 30 minutes); also the minimum gap between two alerts
RB_MAX_RANGE = 60            # the whole range may be at most this many index points
RB_FIRST = (10, 16)          # first alert time
RB_LAST = (14, 0)            # last alert time
# ---- v9.16: NR BREAKOUT (narrow-range day) and the BREAKOUT open-interest check ----
NR_ENABLED = True            # NR BREAKOUT alert: yesterday was a narrow day, today's FIRST 5-minute close beyond the 09:15-09:29 range
NR_LOOKBACK = 7              # yesterday's range is ranked against the last 7 sessions (yesterday included)
NR_RANK = 2                  # narrow day = yesterday's range is among the NR_RANK smallest of those (1 = the smallest, a classic NR7)
NR_FIRST = (9, 30)           # first alert time
NR_LAST = (11, 30)           # last alert time (the first breakout of the day only; one alert a day)
# ---- v9.18: TREND PULLBACK (trend day + pullback to EMA21) ----
TPB_ENABLED = True           # TREND PULLBACK alert (paper trade first)
TPB_FIRST = (10, 30)         # first alert time (the day type is known from 10:15)
TPB_LAST = (14, 0)           # last alert time
TPB_SLACK_PTS = 3            # the candle's low (CALL) / high (PUT) must reach within this many points of EMA21
TPB_COOLDOWN_MIN = 90        # one idea at a time: no new TREND PULLBACK within this many minutes of the last one (= the 90-minute hold in the test)
TPB_STOP_PTS = 25            # stop idea
TPB_TARGET_PTS = 40          # target idea
TPB_HOLD_MIN = 90            # time exit idea
SR_USE_VIX = True            # v9.17: add yesterday's close +/- the India VIX 1-sigma day range (close x VIX% / sqrt(252)) as support / resistance levels
SR_ROOM_MODE = "tag"         # v9.17: "tag" = S/R CHECK line only (default); "block" = hold back alerts the S/R CHECK calls WEAK; "off" = no S/R CHECK line
SR_ROOM_PTS = 60             # v9.17: a level closer than this counts as "little room" when futures OI is falling or PCR is against the signal (closer than SR_NEAR_PTS is always WEAK)
BREAKOUT_OI_CONFIRM = True   # BREAKOUT alert only when futures open interest is NOT falling over OI_WINDOW candles (no OI data = allowed)
DAYTREND_PAPER = True        # paper-trade the DAY TREND idea too (needs paper_trader.py and PAPER_TRADING; shows up as its own kind in the paper tally)
DAYTYPE_LOG_DIR = "alerts"   # alerts/daytype_results.csv: one row per day, keep the folder between days
VIX_ENABLED = True           # India VIX information line (never a filter: no link to trend or range in 38 days)
VIX_KEY = "NSE_INDEX|India VIX"

SAME_DIR_COOLDOWN_MIN = 0    # v9.14: 0 = off. N = no second live alert in the SAME direction within N minutes of the last one (other types)

# ---- v9.8 VOLUME PRICE signal (live CALL / PUT alert, futures-VWAP confirmed; edit to tune) ----
VP_WINDOW = 3                # candles used: average volume ratio and price move over the last 3 candles
VP_MIN_MOVE_PTS = 12         # minimum Nifty move over the window, in points
VP_VOL_UP_X = 1.5            # volume UP = average volume ratio at or above this
VP_VOL_DOWN_X = 0.7          # volume DOWN = at or below this (in between = no signal)
VP_SPIKE_MAX = 15            # skip when any candle in the window is above this x average (rollover / data spike; 15x+ lost money in the replay)
VP_VWAP_CONFIRM = True       # CALL needs futures above VWAP, PUT needs futures below VWAP
VP_CALL_RSI = (45, 75)       # CALL only with RSI between these
VP_PUT_RSI = (25, 55)        # PUT only with RSI between these
EXPIRY_NOTE = True           # v9.10: add an "expiry day" line to live alerts on the option expiry day (information only)
DRIFT_CHECK = True           # v9.10: after the close, track the live win rate of the VOLUME PRICE alert
DRIFT_WINDOW = 30            # last this many VOLUME PRICE alerts are used for the live win rate
DRIFT_MIN_WIN_PCT = 50       # warn when the live win rate of the last DRIFT_WINDOW alerts is below this
DRIFT_FILE = "alerts/vp_drift.json"   # keep this folder between days, or the history restarts
VP_MOVE30_MIN = 30           # v9.9: 30-minute move in the signal's direction must be at least this many points
VP_MOVE_MAX = 20             # v9.9: skip when the 3-candle move is this big or bigger (already stretched, do not chase)

# ---- v8.2 net buying/selling volume (context only, edit to tune) ----
FLOW_WINDOW = 15             # candles used for the rolling "net volume" figure in alerts
FLOW_DOM_PCT = 25            # net volume of this % of total or more = buyers (or sellers) dominating
FLOW_HV_X = 2.0              # a "high-volume" candle is at least this many times the 20-candle average
FLOW_RSI_LOW, FLOW_RSI_HIGH = 25, 80   # high volume at these RSI extremes is listed as possible exhaustion

# ---- v8.6 VOLUME SPIKE alert to Telegram (information only, not a CALL/PUT signal) ----
VOLUME_ALERT = True          # send a Telegram message when futures volume spikes
VOL_ALERT_X = 4.0            # candle volume >= this many times the 20-candle average (3.0 = about 9 a day, 4.0 = about 6)
VOL_ALERT_COOLDOWN_MIN = 15  # minutes between volume alerts
VOL_ALERT_MIN_CANDLES = 15   # not in the first 15 minutes (the open is always heavy)

# ---- v8.7 VOLUME + PRICE combination (6 cases, information only) ----
COMBO_WINDOW = 3             # candles used: average volume ratio and price change over the last 3 candles
COMBO_VOL_UP_X = 1.5         # volume UP = average volume ratio at or above this
COMBO_VOL_DOWN_X = 0.7       # volume DOWN = at or below this (in between = normal volume, no combination)
COMBO_FLAT_PCT = 0.05        # price FLAT = move within +/- this % (about 12 pts)
COMBO_IN_ALERTS = True       # add the combination line to CALL/PUT, TREND and VOLUME SPIKE messages
COMBO_ALERT = True           # also send a Telegram message when the combination changes
COMBO_HOLD = 3               # the new combination must last this many candles before it is sent
COMBO_GAP_MIN = 15           # minutes between combination messages
COMBO_SEND = ("UU", "UF", "UD", "DU", "DD")   # U/D = volume up/down, then u/f/d = price up/flat/down; "Df" (quiet) is not sent
COMBOS = {
    "Uu": ("Volume UP + price UP", "strong buying, the rise has support", 1),
    "Uf": ("Volume UP + price FLAT", "heavy trading but price is stuck: big players absorbing at this level, a breakout either way may follow", 0),
    "Ud": ("Volume UP + price DOWN", "strong selling, the fall has support", -1),
    "Du": ("Volume DOWN + price UP", "weak rise, few buyers behind it, it can fade", 0),
    "Df": ("Volume DOWN + price FLAT", "quiet, no interest, wait", 0),
    "Dd": ("Volume DOWN + price DOWN", "weak fall, few sellers behind it, may pause or bounce", 0),
}

# ---- v9.0 summary + context gate + guards ----
ALERT_SUMMARY = True         # 4-line summary at the top of every CALL/PUT alert
ALERT_RISK_PTS = 30          # stop and target distance for BREAKOUT / PULLBACK (matches the +30/-30 replay test)
CONTEXT_GATE = False         # drop a live alert when enough context readings point against it
CONTEXT_MAX_AGAINST = 2      # this many "against" readings (flow, combo, options) = dropped
STALE_MAX_MIN = 4            # live alerts need a candle no older than this many minutes

# ---- v8.8 OPTION CHAIN context: OI, PCR, IV (information only, never blocks or creates a signal) ----
OPTION_DATA = True           # add an options line to CALL/PUT alerts (silently skipped if the option data cannot be fetched)
OPTION_CSV = True            # v8.9: save every option reading to option_YYYY-MM-DD.csv (for backtesting OI / PCR later)
OPTION_CSV_DIR = "."         # folder for the option CSV
OPT_REFRESH_SEC = 300        # fetch the option chain at most every 5 minutes
OPT_NEAR_STRIKES = 6         # strikes on each side of the money used for near-the-money OI and PCR
OPT_WALL_NEAR_PTS = 40       # a CALL this close under the biggest call OI strike (or a PUT this close over the biggest put OI strike) is flagged
OPT_PCR_BULL, OPT_PCR_BEAR = 1.2, 0.8   # near-the-money PCR at or above / below these = put / call writers dominating
OPT_OI_SHIFT_PCT = 5         # call or put OI change since the first reading of the day must differ by this many % points to be called out

# ---- Strong-breakout settings ----
OPENING_RANGE_MIN = 15       # first 15 minutes = opening range
LEVEL_WINDOW = 30            # also must break the last 30 candles' high/low
BREAKOUT_BUFFER_PCT = 0.05   # close must be this % beyond the level (~11 pts)
BODY_FRAC = 0.60             # breakout candle body >= 60% of its range
RANGE_MULT = 1.2             # breakout candle range >= 1.2x average
VOL_BREAKOUT_RATIO = 1.5     # futures volume >= 1.5x average on breakout candle
HOLD_MIN = 2                 # candles that must hold beyond the level after breakout
MAX_EXTENSION_PCT = 0.25     # skip if price already ran this % past the level
RANGE_WINDOW = 30            # candles used for the 'is it moving' check
MIN_RANGE_PCT = 0.15         # skip if last 30-min range is below this %
COOLDOWN_MIN = 15            # minutes between alerts
LATE_GRACE = 2               # still accept a breakout candle up to 2 candles older (covers skipped minutes)
OBSERVE_TELEGRAM_EVERY = 0   # silent price+volume update to Telegram every N minutes (0 = off)

# ---- Early INDICATION (summary only in v7) ----
IND_MIN_CANDLES = 8
FULL_CANDLES = 25
IND_EXT_WINDOW = 8
IND_FLIP_WINDOW = 6
IND_INVALID_WINDOW = 6
IND_COOLDOWN_MIN = 3

# ---- Extra signal types ----
FAKE_WINDOW = 8
FAKE_VOL_RATIO = 1.5
FAKE_MARGIN_PCT = 0.05
PULL_BOUNCE_WINDOW = 6
PULL_NO_ENTRY_AFTER = (14, 0)     # v9.13: was 14:30 (5 pullbacks from 14:00 on won 0 of 5 in the 37-day replay; v8.4 saw 40% after 14:00)
PULL_NO_ENTRY_BEFORE = (10, 0)    # pullbacks only 10:00-14:00. v9.14 tried 11:00: the full replay made 135 pts LESS, so it stays 10:00
PULL_MIN_RANGE_PCT = 0.20
REV_CROSS_WINDOW = 10
REV_VWAP_WINDOW = 15
REV_STRUCT_WINDOW = 15
REV_VOL_RATIO = 1.2
WATCH_PCT = 0.08
WATCH_VOL_RATIO = 3.0
WATCH_TIMEOUT_MIN = 10
WATCH_COOLDOWN_MIN = 15

# ---- TREND status message (context only, not an entry signal) ----
SEND_TREND = True
TREND_HOLD_MIN = 10

# ---- GitHub relay: a GitHub job is stopped after 6 hours, so the scanner hands over to a fresh run ----
MAX_RUN_MIN = float(os.environ.get("SCAN_MAX_MINUTES", "0") or 0)   # 0 = never hand over (server use)

# ---- What is sent live vs only counted in the end-of-day summary ----
# ---- v8.3 ACCURACY MODE: fewer, stricter alerts (False = v8.2 behaviour) ----
ACCURACY_MODE = True
LIVE_KINDS = (("OPENING BREAK", "BREAKOUT", "PULLBACK", "SWING", "VOLUME PRICE", "SR BOUNCE") if ACCURACY_MODE
              else ("OPENING BREAK", "BREAKOUT", "FAKE BREAKOUT", "PULLBACK", "SWING", "VOLUME PRICE", "SR BOUNCE"))
if not SRB_ENABLED:
    LIVE_KINDS = tuple(k for k in LIVE_KINDS if k != "SR BOUNCE")
if RB_ENABLED:
    LIVE_KINDS = LIVE_KINDS + ("RANGE BREAKOUT",)      # v9.15
if NR_ENABLED:
    LIVE_KINDS = LIVE_KINDS + ("NR BREAKOUT",)         # v9.16
if TPB_ENABLED:
    LIVE_KINDS = LIVE_KINDS + ("TREND PULLBACK",)      # v9.18
PDB_ENABLED = True           # PREV DAY BREAK (TEST alert): 1-minute close crosses yesterday's high / low with futures on the same side of VWAP
PDB_FIRST = (9, 45)          # first alert time
PDB_LAST = (14, 30)          # last alert time (one per side per day)
if PDB_ENABLED:
    LIVE_KINDS = LIVE_KINDS + ("PREV DAY BREAK",)
OB_MAX_RISK_PTS = 60         # skip OPENING BREAK if the stop (range middle) is further than this from the entry
FLIP_COOLDOWN_MIN = 30       # no live alert in the opposite direction within this many minutes of the last live alert
CHOP_WINDOW = 30             # candles checked for chop
CHOP_MAX_CROSSES = 3         # this many VWAP or EMA9/21 crosses in the window = choppy, block
CHOP_KINDS = ("BREAKOUT", "PULLBACK", "SWING", "FAKE BREAKOUT")   # v8.4: BREAKOUT and PULLBACK are chop-filtered too
SEND_WAIT_NOTES = False

# ---- Alignment filter: signals that go against price vs the day's open ----
ALIGN_MODE = "block" if ACCURACY_MODE else "tag"   # "tag" = send but mark "against the open"; "block" = skip them; "off" = ignore
ALIGN_KINDS = tuple(k for k in ("INDICATION", "BREAKOUT", "FAKE BREAKOUT", "PULLBACK", "SWING")
                    if not (ACCURACY_MODE and k == "BREAKOUT") and not (SWING_TREND_CONFIRM and k == "SWING"))   # a BREAKOUT already needs price on the right side of VWAP and EMAs

# ---- Opening read (09:30) and OPENING BREAK ----
SEND_OPENING_READ = True
OPENING_BREAK_UNTIL = (10, 0)   # first close beyond the first-15-minute range, before this time
OB_EXIT = (15, 15)              # exit idea for an opening break

CALL, PUT, WAIT = "BUY CALL (CE)", "BUY PUT (PE)", "WAIT / NO TRADE"
IST = timezone(timedelta(hours=5, minutes=30))
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")


def send_telegram(text: str, silent: bool = False) -> None:
    if not (TG_TOKEN and TG_CHAT_ID):
        print("  (Telegram not configured, skipping alert)")
        return
    chunks, cur = [], ""
    for line in text.split("\n"):             # Telegram rejects messages over 4096 characters
        if len(cur) + len(line) + 1 > 4000 and cur:
            chunks.append(cur)
            cur = ""
        cur += line + "\n"
    chunks.append(cur.rstrip("\n"))
    for ch in chunks:
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                json={"chat_id": TG_CHAT_ID, "text": ch, "disable_notification": silent},
                timeout=10,
            )
            if not r.ok:
                print(f"  Telegram error {r.status_code}: {r.text}")
        except requests.RequestException as e:
            print(f"  Telegram send failed: {type(e).__name__}")


def send_telegram_file(path: str, caption: str = "") -> None:
    """v9.3: send a file (the day's alerts CSV) to the same Telegram chat."""
    if not (TG_TOKEN and TG_CHAT_ID) or not os.path.exists(path):
        return
    try:
        with open(path, "rb") as fh:
            r = requests.post(
                f"https://api.telegram.org/bot{TG_TOKEN}/sendDocument",
                data={"chat_id": TG_CHAT_ID, "caption": caption[:1000]},
                files={"document": (os.path.basename(path), fh, "text/csv")},
                timeout=30,
            )
        if not r.ok:
            print(f"  Telegram file error {r.status_code}: {r.text}")
    except (requests.RequestException, OSError) as e:
        print(f"  Telegram file send failed: {type(e).__name__}")


def fetch_candles(key: str) -> pd.DataFrame:
    token = os.environ.get("UPSTOX_ACCESS_TOKEN")
    if not token:
        print("Set the UPSTOX_ACCESS_TOKEN environment variable first.")
        raise SystemExit(3)
    url = f"https://api.upstox.com/v3/historical-candle/intraday/{quote(key, safe='')}/minutes/1"
    headers = {"Accept": "application/json", "Authorization": f"Bearer {token}"}
    r = requests.get(url, headers=headers, timeout=10)
    if r.status_code == 401:
        print("Token expired or invalid. Generate a new Upstox access token.")
        send_telegram("Upstox token expired or invalid, so the scanner stopped. "
                      "Update the token and it will restart by itself.")
        raise SystemExit(3)
    r.raise_for_status()
    candles = r.json()["data"]["candles"]  # [ts, o, h, l, c, volume, oi], newest first
    if not candles:  # no candles yet (before the first one, or no trading today)
        return pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"],
                            index=pd.DatetimeIndex([], tz=IST))
    raw = pd.DataFrame(candles)
    df = raw.iloc[:, :6].copy()
    df.columns = ["Time", "Open", "High", "Low", "Close", "Volume"]
    if raw.shape[1] > 6:
        df["OI"] = pd.to_numeric(raw.iloc[:, 6], errors="coerce")   # v9.1: futures open interest
    df["Time"] = pd.to_datetime(df["Time"])
    df = df.sort_values("Time").set_index("Time")
    now_min = datetime.now(IST).replace(second=0, microsecond=0)
    if len(df) and df.index[-1].to_pydatetime() >= now_min:
        df = df.iloc[:-1]  # drop the still-forming candle
    return df


def get_future_key():
    """Nifty index futures contract: nearest expiry, skipping the last 2 days."""
    r = requests.get(INSTR_URL, timeout=60)
    r.raise_for_status()
    data = json.loads(gzip.decompress(r.content))
    cutoff = (datetime.now(IST) + timedelta(days=2)).timestamp() * 1000
    futs = [i for i in data
            if i.get("segment") == "NSE_FO" and i.get("instrument_type") == "FUT"
            and i.get("underlying_symbol") == "NIFTY" and i.get("expiry", 0) > cutoff]
    if not futs:
        return None, None
    f = min(futs, key=lambda i: i["expiry"])
    return f["instrument_key"], f.get("trading_symbol", "NIFTY FUT")


_OPT = {"expiry": None, "day": None, "t": None, "snap": None, "first": None}


def option_expiry():
    """Nearest NIFTY option expiry that is today or later (from the same instruments file as the futures)."""
    today = datetime.now(IST).date()
    if _OPT["day"] == today and _OPT["expiry"]:
        return _OPT["expiry"]
    r = requests.get(INSTR_URL, timeout=60)
    r.raise_for_status()
    data = json.loads(gzip.decompress(r.content))
    start = datetime.combine(today, datetime.min.time(), tzinfo=IST).timestamp() * 1000
    exps = sorted({i["expiry"] for i in data
                   if i.get("segment") == "NSE_FO" and i.get("instrument_type") in ("CE", "PE")
                   and i.get("underlying_symbol") == "NIFTY" and i.get("expiry", 0) >= start})
    if not exps:
        return None
    _OPT["expiry"] = datetime.fromtimestamp(exps[0] / 1000, IST).strftime("%Y-%m-%d")
    _OPT["day"] = today
    return _OPT["expiry"]


def parse_option_chain(rows, spot=None):
    """rows: Upstox option-chain data list. Returns a dict of near-the-money OI, PCR, walls and ATM IV, or None."""
    recs = []
    for x in rows or []:
        k = x.get("strike_price")
        c, p = x.get("call_options") or {}, x.get("put_options") or {}
        cm, pm = c.get("market_data") or {}, p.get("market_data") or {}
        if k is None:
            continue
        recs.append(dict(k=float(k), c_oi=float(cm.get("oi") or 0), p_oi=float(pm.get("oi") or 0),
                         c_iv=(c.get("option_greeks") or {}).get("iv"), p_iv=(p.get("option_greeks") or {}).get("iv"),
                         spot=x.get("underlying_spot_price")))
    if not recs:
        return None
    t = pd.DataFrame(recs).sort_values("k").reset_index(drop=True)
    sp = spot or next((v for v in t["spot"] if v), None)
    if not sp:
        return None
    atm = int((t["k"] - sp).abs().idxmin())
    near = t.iloc[max(0, atm - OPT_NEAR_STRIKES): atm + OPT_NEAR_STRIKES + 1]
    c_near, p_near = near["c_oi"].sum(), near["p_oi"].sum()
    above, below = t[t["k"] >= sp], t[t["k"] <= sp]
    ivs = [v for v in (t.loc[atm, "c_iv"], t.loc[atm, "p_iv"]) if v]
    return dict(spot=sp, atm=float(t.loc[atm, "k"]), c_near=c_near, p_near=p_near,
                pcr_near=p_near / c_near if c_near else None,
                pcr_all=t["p_oi"].sum() / t["c_oi"].sum() if t["c_oi"].sum() else None,
                call_wall=float(above.loc[above["c_oi"].idxmax(), "k"]) if len(above) and above["c_oi"].max() > 0 else None,
                put_wall=float(below.loc[below["p_oi"].idxmax(), "k"]) if len(below) and below["p_oi"].max() > 0 else None,
                iv=sum(ivs) / len(ivs) if ivs else None)


def log_option_csv(snap, now):
    """Append one row per reading to option_YYYY-MM-DD.csv (header written once). Never raises."""
    if not OPTION_CSV:
        return
    try:
        first = _OPT["first"] or {}
        def chg(a, b):
            return round((a / b - 1) * 100, 2) if b else ""
        row = {"Time": now.strftime("%Y-%m-%d %H:%M:%S"), "expiry": snap.get("expiry"), "spot": snap["spot"],
               "atm": snap["atm"], "call_oi_near": snap["c_near"], "put_oi_near": snap["p_near"],
               "pcr_near": round(snap["pcr_near"], 3) if snap["pcr_near"] is not None else "",
               "pcr_all": round(snap["pcr_all"], 3) if snap["pcr_all"] is not None else "",
               "call_wall": snap["call_wall"] or "", "put_wall": snap["put_wall"] or "",
               "atm_iv": round(snap["iv"], 2) if snap["iv"] else "",
               "call_oi_chg_pct": chg(snap["c_near"], first.get("c_near")),
               "put_oi_chg_pct": chg(snap["p_near"], first.get("p_near"))}
        path = os.path.join(OPTION_CSV_DIR, f"option_{now:%Y-%m-%d}.csv")
        new = not os.path.exists(path)
        pd.DataFrame([row]).to_csv(path, mode="a", header=new, index=False)
    except Exception as e:
        print(f"  Option CSV not saved: {e}")


def paper_chain():
    """v9.5: a fresh option chain (not the 5-minute cache) for the paper trader. Returns (expiry, rows)."""
    exp = option_expiry()
    token = os.environ.get("UPSTOX_ACCESS_TOKEN")
    if not exp or not token:
        raise ValueError("no option expiry or no token")
    r = requests.get("https://api.upstox.com/v2/option/chain",
                     params={"instrument_key": INDEX_KEY, "expiry_date": exp},
                     headers={"Accept": "application/json", "Authorization": f"Bearer {token}"}, timeout=10)
    r.raise_for_status()
    return exp, r.json().get("data")


def option_snapshot(spot):
    """Cached option-chain summary, refreshed every OPT_REFRESH_SEC. None if anything fails (never raises)."""
    try:
        now = datetime.now(IST)
        if _OPT["snap"] and _OPT["t"] and (now - _OPT["t"]).total_seconds() < OPT_REFRESH_SEC:
            return _OPT["snap"]
        if _OPT.get("fail_t") and (now - _OPT["fail_t"]).total_seconds() < OPT_REFRESH_SEC:
            return _OPT["snap"]      # a recent fetch failed: do not retry on every candle
        _OPT["fail_t"] = now
        exp = option_expiry()
        token = os.environ.get("UPSTOX_ACCESS_TOKEN")
        if not exp or not token:
            return None
        r = requests.get("https://api.upstox.com/v2/option/chain",
                         params={"instrument_key": INDEX_KEY, "expiry_date": exp},
                         headers={"Accept": "application/json", "Authorization": f"Bearer {token}"}, timeout=10)
        r.raise_for_status()
        snap = parse_option_chain(r.json().get("data"), spot)
        if snap:
            snap["expiry"] = exp
            if _OPT["first"] is None or _OPT["first"].get("day") != now.date():
                _OPT["first"] = dict(day=now.date(), c_near=snap["c_near"], p_near=snap["p_near"])
            _OPT["snap"], _OPT["t"] = snap, now
            _OPT["fail_t"] = None
            log_option_csv(snap, now)
        return snap
    except Exception as e:     # option data is optional context: never break the scanner
        print(f"  Option chain unavailable: {e}")
        return None


def option_note(price, signal=None) -> str:
    """Options line(s) for a CALL/PUT alert, ending in a newline; empty if the option data is unavailable."""
    if not OPTION_DATA:
        return ""
    o = option_snapshot(price)
    if not o:
        return ""
    parts = []
    if o["pcr_near"] is not None:
        who = ("put writers dominating (support)" if o["pcr_near"] >= OPT_PCR_BULL
               else "call writers dominating (resistance)" if o["pcr_near"] <= OPT_PCR_BEAR else "balanced")
        parts.append(f"PCR near the money {o['pcr_near']:.2f}, {who}")
    if o["call_wall"] or o["put_wall"]:
        parts.append(f"Biggest OI: call {o['call_wall']:,.0f} (resistance), put {o['put_wall']:,.0f} (support)"
                     if o["call_wall"] and o["put_wall"] else
                     f"Biggest OI: {'call ' + format(o['call_wall'], ',.0f') if o['call_wall'] else 'put ' + format(o['put_wall'], ',.0f')}")
    first = _OPT["first"]
    flags = []
    if first and first["c_near"] and first["p_near"]:
        dc = (o["c_near"] / first["c_near"] - 1) * 100
        dp = (o["p_near"] / first["p_near"] - 1) * 100
        parts.append(f"Near-the-money OI since first reading today: calls {dc:+.0f}%, puts {dp:+.0f}%")
        if dp - dc >= OPT_OI_SHIFT_PCT and signal == PUT:
            flags.append("put OI is building faster than call OI (support) <- against a PUT")
        if dc - dp >= OPT_OI_SHIFT_PCT and signal == CALL:
            flags.append("call OI is building faster than put OI (resistance) <- against a CALL")
    if signal == CALL and o["call_wall"] and 0 <= o["call_wall"] - price <= OPT_WALL_NEAR_PTS:
        flags.append(f"price is only {o['call_wall'] - price:.0f} pts under the big call OI at {o['call_wall']:,.0f} <- against a CALL")
    if signal == PUT and o["put_wall"] and 0 <= price - o["put_wall"] <= OPT_WALL_NEAR_PTS:
        flags.append(f"price is only {price - o['put_wall']:.0f} pts over the big put OI at {o['put_wall']:,.0f} <- against a PUT")
    if o["iv"]:
        parts.append(f"ATM IV {o['iv']:.1f}")
    return f"Options ({o['expiry']}): " + " | ".join(parts) + "\n" + "".join(f"  {f}\n" for f in flags)


def context_votes(df, fut, ind, signal, price):
    """v9.0: independent context readings for a CALL/PUT. Returns (for_list, against_list) of short labels."""
    d = 1 if signal == CALL else -1
    pro, con = [], []
    fs = flow_stats(df, fut)
    if fs is not None:
        pct = fs[2]
        if d * pct >= FLOW_DOM_PCT:
            pro.append("flow")
        elif d * pct <= -FLOW_DOM_PCT:
            con.append("flow")
    k = combo_state(df, ind)
    if k:
        bias = COMBOS[k][2]
        if bias * d > 0:
            pro.append("vol+price")
        elif bias * d < 0:
            con.append("vol+price")
    if OPTION_DATA:
        o = option_snapshot(price)
        if o:
            opt_for = opt_against = False
            if o.get("pcr_near") is not None:
                opt_for = (d > 0 and o["pcr_near"] >= OPT_PCR_BULL) or (d < 0 and o["pcr_near"] <= OPT_PCR_BEAR)
                opt_against = (d > 0 and o["pcr_near"] <= OPT_PCR_BEAR) or (d < 0 and o["pcr_near"] >= OPT_PCR_BULL)
            cw, pw = o.get("call_wall"), o.get("put_wall")
            if d > 0 and cw and 0 <= cw - price <= OPT_WALL_NEAR_PTS:
                opt_against = True
            if d < 0 and pw and 0 <= price - pw <= OPT_WALL_NEAR_PTS:
                opt_against = True
            if opt_against:
                con.append("options")
            elif opt_for:
                pro.append("options")
    return pro, con


def context_ok(df, fut, ind, signal, price) -> bool:
    """False when CONTEXT_MAX_AGAINST or more readings point against the signal."""
    if not CONTEXT_GATE:
        return True
    return len(context_votes(df, fut, ind, signal, price)[1]) < CONTEXT_MAX_AGAINST


OI_WINDOW = 15               # candles used for the futures OI buildup read


def oi_buildup(df, fut):
    """v9.1: futures OI read over OI_WINDOW candles: price and OI up = LONG BUILDUP, price down and OI up = SHORT BUILDUP,
    price up and OI down = SHORT COVERING, both down = LONG UNWINDING. None when there is no OI."""
    if fut is None or "OI" not in fut or not len(df):
        return None
    f = fut[fut.index <= df.index[-1]]
    f = f[["Close", "OI"]].dropna()
    if len(f) <= OI_WINDOW:
        return None
    dp = float(f["Close"].iloc[-1] - f["Close"].iloc[-1 - OI_WINDOW])
    do = float(f["OI"].iloc[-1] - f["OI"].iloc[-1 - OI_WINDOW])
    if dp == 0 or do == 0:
        return None
    name = ("LONG BUILDUP" if dp > 0 and do > 0 else "SHORT BUILDUP" if dp < 0 < do
            else "SHORT COVERING" if dp > 0 > do else "LONG UNWINDING")
    return name, do


def oi_ok(df, fut, s, say=False) -> bool:
    """v9.16: a BREAKOUT is sent only when futures open interest is not falling over OI_WINDOW candles (new positions, not short covering /
    unwinding). No OI data = allowed. Other alert types are never touched. say=True prints a line when an alert is held back."""
    if not BREAKOUT_OI_CONFIRM or s["kind"] != "BREAKOUT":
        return True
    r = oi_buildup(df, fut)
    if r is None or r[1] > 0:
        return True
    if say:
        print(f"  BREAKOUT {s['signal']} held back: futures OI {r[1]:+,.0f} over {OI_WINDOW} candles ({r[0].lower()})")
        try:                              # saved so the filter can be checked later against the 1-minute data (never stops anything)
            os.makedirs(DAYTYPE_LOG_DIR, exist_ok=True)
            path = os.path.join(DAYTYPE_LOG_DIR, "breakout_oi_heldback.csv")
            new = not os.path.exists(path)
            with open(path, "a", encoding="utf-8") as f:
                if new:
                    f.write("time,signal,price,oi_change,oi_read\n")
                f.write(f"{df.index[-1]:%Y-%m-%d %H:%M},{s['signal']},{float(df['Close'].iloc[-1]):.1f},{r[1]:.0f},{r[0]}\n")
        except Exception as e:
            print(f"  held-back log failed: {e}")
    return False


def option_line(price) -> str:
    """One compact line of option parameters for the summary; empty when option data is unavailable."""
    if not OPTION_DATA:
        return ""
    o = option_snapshot(price)
    if not o:
        return ""
    bits = []
    if o.get("pcr_near") is not None:
        bits.append(f"PCR {o['pcr_near']:.2f}")
    if o.get("call_wall"):
        bits.append(f"call wall {o['call_wall']:,.0f}")
    if o.get("put_wall"):
        bits.append(f"put wall {o['put_wall']:,.0f}")
    first = _OPT.get("first")
    if first and first.get("c_near") and first.get("p_near") and o.get("c_near") and o.get("p_near"):
        bits.append(f"OI today calls {(o['c_near'] / first['c_near'] - 1) * 100:+.0f}% puts {(o['p_near'] / first['p_near'] - 1) * 100:+.0f}%")
    if o.get("iv"):
        bits.append(f"IV {o['iv']:.1f}")
    return ("Options: " + " | ".join(bits) + "\n") if bits else ""


def alert_summary(df, fut, ind, signal, grp, price, ts) -> str:
    """v9.1: the short summary at the top of a CALL/PUT alert: levels, context for/against, option parameters, futures OI."""
    d = 1 if signal == CALL else -1
    own = next((s for s in grp if "stop" in s and "entry" in s), None)
    entry = float(own["entry"]) if own else float(price)
    stop = float(own["stop"]) if own else entry - d * ALERT_RISK_PTS
    risk = abs(entry - stop)
    target = entry + d * risk
    pro, con = context_votes(df, fut, ind, signal, price)
    kinds = " + ".join(s["kind"] for s in grp)
    out = (f"SUMMARY: {'CALL' if d > 0 else 'PUT'} ({'UP' if d > 0 else 'DOWN'}) - {kinds}\n"
           f"Entry {entry:,.1f} | Stop {stop:,.1f} | Target {target:,.1f} ({risk:.0f} pts risk)\n"
           f"Context (info only): for {', '.join(pro) if pro else 'none'} | against {', '.join(con) if con else 'none'}\n")
    out += sr_note(df, price, signal)
    if SR_ROOM_MODE != "off":                      # v9.17
        txt = sr_check(df, fut, price, signal)[1]
        if txt:
            out += f"S/R check: {txt}\n"
    out += option_line(price)
    ob = oi_buildup(df, fut)
    if ob:
        out += f"Futures OI {OI_WINDOW}m: {ob[0]} ({ob[1] / 1000:+,.0f}k)\n"
    return out + f"Time {ts} IST\n---\n"


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss.replace(0, 1e-9))


def side_checks(df: pd.DataFrame, fut, d: int, lag: int = 0):
    """Checklist for one side. d=+1 breakout up (CALL), d=-1 breakdown (PUT).
    Each check is (True/False/None, text); None = informational only."""
    n = len(df)
    t = n - 1 - HOLD_MIN - lag                # index of the breakout candle
    if t <= OPENING_RANGE_MIN:
        return None, [(False, "Waiting for enough candles after the opening range")]
    word = "above" if d > 0 else "below"
    last, trig = df.iloc[-1], df.iloc[t]
    before = df.iloc[:t]
    orng = df.iloc[:OPENING_RANGE_MIN]
    look = before.iloc[-LEVEL_WINDOW:]
    level = (max(orng["High"].max(), look["High"].max()) if d > 0
             else min(orng["Low"].min(), look["Low"].min()))
    checks = []

    # 1. Breakout beyond the level by a buffer
    past = d * (trig.Close - level)
    checks.append((past >= level * BREAKOUT_BUFFER_PCT / 100,
                   f"Breakout candle closed {past:+.0f} pts past level {level:,.0f}"))

    # 2. Strong candle
    rng_t = trig.High - trig.Low
    avg_rng = (before["High"] - before["Low"]).iloc[-20:].mean()
    body = d * (trig.Close - trig.Open)
    if rng_t > 0 and avg_rng > 0:
        checks.append((body >= BODY_FRAC * rng_t and rng_t >= RANGE_MULT * avg_rng,
                       f"Strong candle: body {body / rng_t:.0%} of range, size {rng_t / avg_rng:.1f}x avg"))
    else:
        checks.append((False, "Breakout candle has no range"))

    # 3. Futures volume on the breakout candle
    has_fut = fut is not None and len(fut) >= 25 and fut["Volume"].sum() > 0
    if has_fut and trig.name in fut.index:
        pos = fut.index.get_loc(trig.name)
        base = fut["Volume"].iloc[max(0, pos - 20):pos].mean()
        if base > 0:
            ratio = fut["Volume"].iloc[pos] / base
            checks.append((ratio >= VOL_BREAKOUT_RATIO, f"Breakout volume {ratio:.1f}x average (futures)"))
        else:
            checks.append((None, "Volume unverified (no base volume)"))
    else:
        checks.append((None, "Volume unverified (no futures data)"))

    # 4. Hold beyond the level, 5. not chasing
    held = (all(d * (x - level) > 0 for x in df["Close"].iloc[t + 1:])
            and d * (last.Close - (trig.Open + trig.Close) / 2) > 0)
    checks.append((held, f"Held {word} the level for {HOLD_MIN + lag} candles"))
    ext = d * (last.Close - level)
    checks.append((ext <= level * MAX_EXTENSION_PCT / 100, f"Not chasing ({ext:+.0f} pts past level now)"))

    # 6. Trend, VWAP, RSI
    ema9 = df["Close"].ewm(span=9, adjust=False).mean().iloc[-1]
    ema21 = df["Close"].ewm(span=21, adjust=False).mean().iloc[-1]
    checks.append((d * (ema9 - ema21) > 0, f"EMA9 {word} EMA21"))
    if has_fut:
        tp = (fut["High"] + fut["Low"] + fut["Close"]) / 3
        vwap = (tp * fut["Volume"]).cumsum() / fut["Volume"].cumsum()
        checks.append((d * (fut["Close"].iloc[-1] - vwap.iloc[-1]) > 0, f"Futures {word} VWAP"))
    r = rsi(df["Close"]).iloc[-1]
    lo, hi = (55, 88) if d > 0 else (12, 45)
    checks.append((lo <= r <= hi, f"RSI {r:.0f} (healthy zone {lo}-{hi})"))

    # 7. Market is moving
    win = df.iloc[-RANGE_WINDOW:]
    rp = (win["High"].max() - win["Low"].min()) / last.Close * 100
    checks.append((rp >= MIN_RANGE_PCT, f"30-min range {rp:.2f}% (min {MIN_RANGE_PCT}%)"))
    return trig.name, [(None if c is None else bool(c), txt) for c, txt in checks]


def analyze(df: pd.DataFrame, fut: pd.DataFrame = None):
    """Returns (signal, score, reasons, breakout_candle_time).
    Looks for a breakout candle HOLD_MIN..HOLD_MIN+LATE_GRACE candles ago, so a skipped
    minute can't make us miss an alert."""
    if len(df) < 25:
        return WAIT, 0, ["Not enough candles yet (need ~25)."], None
    fmt = lambda checks: [("✓" if c is True else "✗" if c is False else "•") + " " + txt
                          for c, txt in checks]
    passes = lambda cs: sum(1 for ok, _ in cs if ok is True)
    sides = {1: side_checks(df, fut, 1), -1: side_checks(df, fut, -1)}   # lag 0, used for display
    for lag in range(LATE_GRACE + 1):
        for d in (1, -1):
            t_time, checks = sides[d] if lag == 0 else side_checks(df, fut, d, lag)
            if t_time is not None and all(c is not False for c, _ in checks):
                return (CALL if d > 0 else PUT), d * passes(checks), fmt(checks), t_time
    d = 1 if passes(sides[1][1]) >= passes(sides[-1][1]) else -1
    t_time, checks = sides[d]
    return WAIT, d * passes(checks), fmt(checks), t_time


def observation(df: pd.DataFrame, fut) -> str:
    """One-line price + volume summary of the last closed 1-minute candle."""
    k = df.iloc[-1]
    move = k.Close - k.Open
    line = (f"{df.index[-1]:%H:%M} Nifty O {k.Open:,.1f} H {k.High:,.1f} L {k.Low:,.1f} "
            f"C {k.Close:,.1f} ({move:+.1f}, {'UP' if move > 0 else 'DOWN' if move < 0 else 'FLAT'})")
    if fut is not None and len(fut) >= 22:
        v = float(fut["Volume"].iloc[-1])
        base = fut["Volume"].iloc[-21:-1].mean()
        ratio = f"{v / base:.1f}x avg" if base > 0 else "n/a"
        late = f" [futures candle {fut.index[-1]:%H:%M}]" if fut.index[-1] != df.index[-1] else ""
        line += f"\nFutures volume {v:,.0f} ({ratio}){late}"
    else:
        line += "\nFutures volume n/a"
    fl = flow_note(df, fut).strip()
    return line + ("\n" + fl if fl else "")


def early_signal(df: pd.DataFrame, fut=None) -> str:
    """Simple, weaker score-based signal (EMA, futures VWAP, opening range, RSI, engulfing).
    Used for the TREND status and the end-of-day count, never sent as an entry alert."""
    if len(df) < 25:
        return WAIT
    c = df["Close"]
    ema9, ema21 = c.ewm(span=9, adjust=False).mean(), c.ewm(span=21, adjust=False).mean()
    last, prev = df.iloc[-1], df.iloc[-2]
    score = 1 if ema9.iloc[-1] > ema21.iloc[-1] else -1
    if ema9.iloc[-1] > ema21.iloc[-1] and ema9.iloc[-2] <= ema21.iloc[-2]:
        score += 1
    elif ema9.iloc[-1] < ema21.iloc[-1] and ema9.iloc[-2] >= ema21.iloc[-2]:
        score -= 1
    if fut is not None and len(fut) >= 25 and fut["Volume"].sum() > 0:
        tp = (fut["High"] + fut["Low"] + fut["Close"]) / 3
        vwap = (tp * fut["Volume"]).cumsum() / fut["Volume"].cumsum()
        score += 1 if fut["Close"].iloc[-1] > vwap.iloc[-1] else -1
    orng = df.iloc[:OPENING_RANGE_MIN]
    if len(df) > OPENING_RANGE_MIN:
        if last.Close > orng["High"].max():
            score += 1
        elif last.Close < orng["Low"].min():
            score -= 1
    r = rsi(c).iloc[-1]
    score += 1 if 55 < r < 70 else -1 if 30 < r < 45 else 0
    pb, lb = prev.Close - prev.Open, last.Close - last.Open
    if pb < 0 < lb and last.Close > prev.Open and last.Open < prev.Close:
        score += 1
    elif pb > 0 > lb and last.Close < prev.Open and last.Open > prev.Close:
        score -= 1
    return CALL if score >= 3 else PUT if score <= -3 else WAIT


# ------------------------------------------------------------------ extra signal types
def indicators(df: pd.DataFrame, fut) -> pd.DataFrame:
    """EMA 9/21/50, RSI, futures volume ratio and futures-vs-VWAP gap, one row per candle."""
    c = df["Close"]
    ind = pd.DataFrame(index=df.index)
    ind["ema9"] = c.ewm(span=9, adjust=False).mean()
    ind["ema21"] = c.ewm(span=21, adjust=False).mean()
    ind["ema50"] = c.ewm(span=50, adjust=False).mean()
    ind["rsi"] = rsi(c)
    ind["vol_x"] = float("nan")
    ind["vwap_gap"] = float("nan")
    if fut is not None and len(fut) >= 5 and fut["Volume"].sum() > 0:
        f = fut.reindex(df.index)
        base = f["Volume"].shift(1).rolling(20, min_periods=5).mean()
        ind["vol_x"] = f["Volume"] / base
        vol = f["Volume"].fillna(0)
        tp = (f["High"] + f["Low"] + f["Close"]) / 3
        vwap = (tp * vol).cumsum() / vol.cumsum().replace(0, float("nan"))
        ind["vwap_gap"] = f["Close"] - vwap
    return ind


def net_volume(fut):
    """Signed futures volume per candle: + if the futures candle closed above the previous close (buying),
    - if below (selling), 0 if unchanged or first. Returns None when there is no futures volume."""
    if fut is None or not len(fut) or fut["Volume"].sum() <= 0:
        return None
    return np.sign(fut["Close"].diff()).fillna(0) * fut["Volume"]


def flow_stats(df, fut, window=None):
    """(net, total, pct) over the last `window` futures candles up to the latest index candle, or None."""
    window = window or FLOW_WINDOW
    nv = net_volume(fut)
    if nv is None or not len(df):
        return None
    nv = nv[nv.index <= df.index[-1]].iloc[-window:]
    tot = float(fut["Volume"][fut.index <= df.index[-1]].iloc[-window:].sum())
    if not len(nv) or tot <= 0:
        return None
    net = float(nv.sum())
    return net, tot, net / tot * 100


def combo_state(df, ind, back=0):
    """Two-letter key: volume (U up, D down) then price (u up, f flat, d down) over the last COMBO_WINDOW candles
    (ending `back` candles ago). None when volume is normal or there is not enough data."""
    w = COMBO_WINDOW
    end = len(df) - back
    if end < w + 1 or "vol_x" not in ind or len(ind) < end:
        return None
    v = ind["vol_x"].iloc[end - w:end].mean()
    c1, c0 = float(df["Close"].iloc[end - 1]), float(df["Close"].iloc[end - 1 - w])
    if pd.isna(v) or c0 <= 0:
        return None
    vs = "U" if v >= COMBO_VOL_UP_X else "D" if v <= COMBO_VOL_DOWN_X else None
    if vs is None:
        return None
    pct = (c1 - c0) / c0 * 100
    return vs + ("u" if pct > COMBO_FLAT_PCT else "d" if pct < -COMBO_FLAT_PCT else "f")


def combo_note(df, ind, signal=None) -> str:
    """One line (ending in a newline) with the current volume + price combination; empty when volume is normal."""
    k = combo_state(df, ind)
    if not k:
        return ""
    name, meaning, bias = COMBOS[k]
    line = f"{name}: {meaning}"
    if (signal == CALL and bias < 0) or (signal == PUT and bias > 0):
        line += "  <- against this signal"
    return line + "\n"


def flow_note(df, fut, signal=None) -> str:
    """One line (ending in a newline) with the recent net volume; empty if there is no futures volume.
    With a signal, it also says when the flow points the other way."""
    s = flow_stats(df, fut)
    if s is None:
        return ""
    net, tot, pct = s
    word = "buyers dominating" if pct >= FLOW_DOM_PCT else "sellers dominating" if pct <= -FLOW_DOM_PCT else "balanced"
    line = f"Net volume last {FLOW_WINDOW}m: {net / 1000:+,.0f}k ({pct:+.0f}% of {tot / 1000:,.0f}k), {word}"
    if (signal == CALL and pct <= -FLOW_DOM_PCT) or (signal == PUT and pct >= FLOW_DOM_PCT):
        line += "  <- flow is against this signal"
    return line + "\n"


def flow_eod_lines(d, fut):
    """End-of-day: net volume by hour next to the price move, and high-volume candles at an RSI extreme."""
    nv = net_volume(fut)
    if nv is None:
        return []
    out = ["NET VOLUME by hour (futures; up candle = buying, down candle = selling):"]
    px = d["Close"].diff().fillna(d["Close"] - d["Open"])
    for h in sorted(set(nv.index.hour)):
        m = nv[nv.index.hour == h]
        tot = float(fut["Volume"][fut.index.hour == h].sum())
        if tot > 0:
            out.append(f"{h:02d}:00  net {m.sum() / 1000:+,.0f}k ({m.sum() / tot * 100:+.0f}%) of {tot / 1000:,.0f}k"
                       f" | price {px[px.index.hour == h].sum():+.0f}")
    day_tot = float(fut["Volume"].sum())
    out.append(f"Day: net {nv.sum() / 1000:+,.0f}k ({nv.sum() / day_tot * 100:+.0f}%) of {day_tot / 1000:,.0f}k")
    ind = indicators(d, fut)
    hv = ind[ind["vol_x"] >= FLOW_HV_X]
    ex = hv[(hv["rsi"] <= FLOW_RSI_LOW) | (hv["rsi"] >= FLOW_RSI_HIGH)]
    out.append(f"High-volume candles ({FLOW_HV_X:g}x+): {len(hv)}. At an RSI extreme "
               f"(<= {FLOW_RSI_LOW} or >= {FLOW_RSI_HIGH}, possible exhaustion): "
               + (", ".join(f"{t:%H:%M} (RSI {r.rsi:.0f}, {r.vol_x:.1f}x)" for t, r in ex.head(8).iterrows())
                  + (f" +{len(ex) - 8} more" if len(ex) > 8 else "") if len(ex) else "none"))
    return out + [""]


def level_at(df: pd.DataFrame, j: int, d: int):
    """Break level before candle j: opening-range extreme or last-30-candle extreme."""
    if j <= OPENING_RANGE_MIN:
        return None
    orng, look = df.iloc[:OPENING_RANGE_MIN], df.iloc[:j].iloc[-LEVEL_WINDOW:]
    return (max(orng["High"].max(), look["High"].max()) if d > 0
            else min(orng["Low"].min(), look["Low"].min()))


def detect_fake(df, ind):
    """FAKE BREAKOUT: a high-volume break that closes back inside the range."""
    n, last = len(df), df.iloc[-1]
    for k in range(1, FAKE_WINDOW + 1):
        j = n - 1 - k
        for d in (1, -1):
            lvl = level_at(df, j, d)
            if lvl is None:
                continue
            cand, vx = df.iloc[j], ind["vol_x"].iloc[j]
            broke = d * (cand.Close - lvl) >= lvl * BREAKOUT_BUFFER_PCT / 100
            volok = pd.isna(vx) or vx >= FAKE_VOL_RATIO
            margin = lvl * FAKE_MARGIN_PCT / 100
            back = d * (last.Close - lvl) < -margin and d * (last.Close - last.Open) < 0
            first_back = all(d * (x - lvl) >= -margin for x in df["Close"].iloc[j + 1:n - 1])
            if broke and volok and back and first_back:
                vtxt = "volume unverified" if pd.isna(vx) else f"{vx:.1f}x volume"
                return {"signal": PUT if d > 0 else CALL, "key": df.index[j],
                        "why": [f"Candle {df.index[j]:%H:%M} broke {'above' if d > 0 else 'below'} {lvl:,.1f} "
                                f"({vtxt}) but price closed back inside at {last.Close:,.1f}"]}
    return None


def detect_pullback(df, ind):
    """PULLBACK: in a trend, a bounce against it fails (rejection candle)."""
    n, last, r = len(df), df.iloc[-1], ind.iloc[-1]
    hm = (df.index[-1].hour, df.index[-1].minute)
    if n < 30 or hm >= PULL_NO_ENTRY_AFTER or (ACCURACY_MODE and hm < PULL_NO_ENTRY_BEFORE):
        return None
    win = df.iloc[-RANGE_WINDOW:]
    if (win["High"].max() - win["Low"].min()) / last.Close * 100 < PULL_MIN_RANGE_PCT:
        return None  # market is not moving enough; pullbacks in a flat range mostly lose
    w, wi = df.iloc[-1 - PULL_BOUNCE_WINDOW:-1], ind.iloc[-1 - PULL_BOUNCE_WINDOW:-1]
    for d in (-1, 1):
        stacked = d * (r.ema9 - r.ema21) > 0 and d * (r.ema21 - r.ema50) > 0
        vw_ok = pd.isna(r.vwap_gap) or d * r.vwap_gap > 0
        bounced = ((-d) * (w["Close"] - wi["ema21"]) > 0).any()
        rej = (d * (last.Close - r.ema9) > 0 and d * (last.Close - r.ema21) > 0
               and d * (last.Close - last.Open) > 0 and (pd.isna(r.vol_x) or r.vol_x >= 1.0))
        if stacked and vw_ok and bounced and rej:
            return {"signal": CALL if d > 0 else PUT, "key": df.index[-1],
                    "why": [f"{'Up' if d > 0 else 'Down'}trend (EMA 9/21/50 stacked, futures "
                            f"{'above' if d > 0 else 'below'} VWAP)",
                            f"Bounce against the trend failed: closed {last.Close:,.1f}, "
                            f"{'above' if d > 0 else 'below'} EMA9 {r.ema9:,.1f} and EMA21 {r.ema21:,.1f}"]}
    return None


def detect_reverse(df, ind):
    """TREND REVERSE: fresh EMA cross + VWAP flip + break of recent structure."""
    n, last, r = len(df), df.iloc[-1], ind.iloc[-1]
    if n < 35:
        return None
    for d in (1, -1):
        gaps = [d * (ind["ema9"].iloc[k] - ind["ema21"].iloc[k]) for k in range(-1 - REV_CROSS_WINDOW, -1)]
        fresh = d * (r.ema9 - r.ema21) > 0 and any(g <= 0 for g in gaps)
        vg = ind["vwap_gap"].iloc[-1 - REV_VWAP_WINDOW:-1].dropna()
        vwap_ok = pd.isna(r.vwap_gap) or (d * r.vwap_gap > 0 and any(d * g < 0 for g in vg))
        prior = df.iloc[-1 - REV_STRUCT_WINDOW:-1]
        edge = prior["High"].max() if d > 0 else prior["Low"].min()
        struct = d * (last.Close - edge) > 0
        volok = pd.isna(r.vol_x) or r.vol_x >= REV_VOL_RATIO
        rsiok = (50 < r.rsi < 80) if d > 0 else (20 < r.rsi < 50)
        if fresh and vwap_ok and struct and volok and rsiok:
            return {"signal": CALL if d > 0 else PUT, "key": df.index[-1],
                    "why": [f"EMA9 crossed {'above' if d > 0 else 'below'} EMA21 within {REV_CROSS_WINDOW} candles",
                            f"Futures flipped {'above' if d > 0 else 'below'} VWAP",
                            f"Closed {last.Close:,.1f}, past the last {REV_STRUCT_WINDOW}-candle "
                            f"{'high' if d > 0 else 'low'} {edge:,.1f}"]}
    return None


def detect_indication(df, ind):
    """INDICATION: early reversal read on 8-24 candles. v7: summary only, not sent live."""
    n = len(df)
    if n < IND_MIN_CANDLES or n >= FULL_CANDLES:
        return None
    last, r = df.iloc[-1], ind.iloc[-1]
    if pd.isna(r.vwap_gap):
        return None  # needs futures data
    for d in (1, -1):
        ext_idx = int(df["Low"].values.argmin() if d > 0 else df["High"].values.argmax())
        near_ext = (n - 1 - ext_idx) <= IND_EXT_WINDOW
        gaps = ind["vwap_gap"].iloc[max(0, n - 1 - IND_FLIP_WINDOW):n - 1]
        flip = d * r.vwap_gap > 0 and (d * gaps < 0).any()
        body = d * (last.Close - last.Open) > 0
        prior = df.iloc[n - 3:n - 1]
        beyond = d * (last.Close - (prior["High"].max() if d > 0 else prior["Low"].min())) > 0
        if near_ext and flip and body and beyond:
            recent = df.iloc[-IND_INVALID_WINDOW:]
            inval = float(recent["Low"].min() if d > 0 else recent["High"].max())
            ext = df["Low"].min() if d > 0 else df["High"].max()
            return {"signal": CALL if d > 0 else PUT, "key": CALL if d > 0 else PUT,
                    "entry": float(last.Close), "inval": inval, "d": d, "candles": n,
                    "why": [f"Session {'low' if d > 0 else 'high'} {ext:,.1f} made {n - 1 - ext_idx} candles ago",
                            f"Futures flipped {'above' if d > 0 else 'below'} VWAP",
                            f"Closed {last.Close:,.1f}, past the last 2 candles' {'high' if d > 0 else 'low'}",
                            f"Based on only {n} candles. Confirmation comes at {FULL_CANDLES} candles."]}
    return None


def observe(df, ind):
    """A developing setup worth watching. Returns (key, text) or None. Not a trade signal."""
    n, last, r = len(df), df.iloc[-1], ind.iloc[-1]
    if n < 30:
        return None
    if not pd.isna(r.vol_x) and r.vol_x >= WATCH_VOL_RATIO:
        return "volume", f"High-volume candle ({r.vol_x:.1f}x) at {last.Close:,.1f}. Checking for follow-through."
    for d in (-1, 1):
        trend = d * (r.ema9 - r.ema21) > 0 and (pd.isna(r.vwap_gap) or d * r.vwap_gap > 0)
        lvl = level_at(df, n, d)
        if not trend or lvl is None:
            continue
        dist = d * (last.Close - lvl)
        if -WATCH_PCT / 100 * lvl <= dist < 0:
            side = "upside" if d > 0 else "downside"
            return f"near{d}", (f"Nifty {last.Close:,.1f} is {abs(dist):.0f} pts from the {side} break level "
                                f"{lvl:,.1f} ({'up' if d > 0 else 'down'}trend).")
    return None


def trend_direction_held(df, fut, hold=None):
    """CALL / PUT if the weak-trend score has pointed the same way for `hold` candles in a row, else None."""
    hold = hold or TREND_HOLD_MIN
    n = len(df)
    if n < FULL_CANDLES + hold - 1:
        return None
    first = None
    for k in range(hold):
        d = df.iloc[: n - k]
        f = fut[fut.index <= d.index[-1]] if fut is not None else None
        e = early_signal(d, f)
        if e == WAIT:
            return None
        if first is None:
            first = e
        elif e != first:
            return None
    return first


def trend_events(df, fut):
    """Replay: every time the held trend direction changes. Returns [(time, 'UP' or 'DOWN')]."""
    dirs = []
    for i in range(len(df)):
        d = df.iloc[: i + 1]
        f = fut[fut.index <= d.index[-1]] if fut is not None else None
        dirs.append(early_signal(d, f) if i + 1 >= FULL_CANDLES else WAIT)
    events, reported = [], None
    for i in range(TREND_HOLD_MIN - 1, len(dirs)):
        w = dirs[i - TREND_HOLD_MIN + 1: i + 1]
        if w[0] != WAIT and all(x == w[0] for x in w) and w[0] != reported:
            reported = w[0]
            events.append((df.index[i], "UP" if w[0] == CALL else "DOWN"))
    return events


# Confidence labels use the 12-day replay (8-26 Oct 2026): win rate = 60-minute result in the signal's direction.
KINDS = (("INDICATION", "SUMMARY only (3 of 10 won)"),
         ("PREV DAY BREAK", "TEST ONLY (unproven: 27 signals in a 53-day index replay, small edge; paper trade it first)"),
         ("BREAKOUT", "HIGH confidence (about 7 in 10 won, 28 seen in 27 days, chop-filtered)"),
         ("FAKE BREAKOUT", "LOWER confidence (only 5 seen, 2 won)"),
         ("PULLBACK", "MEDIUM confidence (about 6 to 7 in 10 won, 10:00-14:00, chop-filtered)"),
         ("TREND REVERSE", "SUMMARY only (33 seen, 36% won, -286 pts)"),
         ("OPENING BREAK", "MEDIUM confidence (7 of 10 won with the stop)"),
         ("SWING", "MEDIUM confidence (89 seen, about 44% won, +1,121 pts held to the next swing; late by design)"),
         ("SR BOUNCE", "MEDIUM confidence (price-action support / resistance zone touched 2+ times, EMA + VWAP agree; about 59% hit +30 before -30 in a 33-day replay, 09:30-14:00, no costs)"),
         ("RANGE BREAKOUT", "LOW confidence (thin edge: 128 trades in 38 days, 45% won, +Rs 8,675 = Rs 68 a trade with an ATM option, stop 15 / target 30 / 45 min; 53% with the day trend, 38% on no-trend days; paper trade first)"),
         ("TREND PULLBACK", "LOW-MEDIUM confidence (new in v9.18; trend day + pullback to EMA21; 47-day replay 50 trades, 52% hit +40 before -25 in 90 min, +6.8 pts a trade after 2 pts cost; same trigger on non-trend days about 0; few trend days, paper trade first)"),
         ("NR BREAKOUT", "UNPROVEN (new in v9.16, not back-tested: narrow-range yesterday, first 5-minute close beyond the opening range; paper trade it first, keep the stop)"),
         ("VOLUME PRICE", "MEDIUM confidence (about 6 in 10 hit +30 before -30 in 60 min, 181 seen in 35 days, VWAP + 30-min momentum confirmed; no costs, one rising month)"))


def is_aligned(df, kind, signal) -> bool:
    """True if the signal agrees with price vs the day's open at this moment (exempt kinds always agree)."""
    if kind not in ALIGN_KINDS:
        return True
    d = 1 if signal == CALL else -1
    return d * (df["Close"].iloc[-1] - df["Open"].iloc[0]) > 0


def aligned_ok(df, kind, signal) -> bool:
    """Should this signal be sent? Only 'block' mode ever says no; 'tag' mode sends and marks it."""
    return ALIGN_MODE != "block" or is_aligned(df, kind, signal)


def time_ok(df, kind) -> bool:
    """v7 time rules: nothing new from NO_NEW_AFTER, and no BREAKOUT from BREAKOUT_LAST."""
    t = df.index[-1]
    hm = (t.hour, t.minute)
    if hm >= NO_NEW_AFTER:
        return False
    if kind == "SWING" and hm >= SWING_LAST:          # v9.12
        return False
    if kind == "VOLUME PRICE" and hm >= VP_LAST:      # v9.13
        return False
    if kind == "SR BOUNCE" and hm >= SRB_LAST:        # v9.14
        return False
    if kind == "RANGE BREAKOUT" and not (RB_FIRST <= hm <= RB_LAST):     # v9.15
        return False
    if kind == "NR BREAKOUT" and not (NR_FIRST <= hm <= NR_LAST):        # v9.16
        return False
    if kind == "TREND PULLBACK" and not (TPB_FIRST <= hm <= TPB_LAST):   # v9.18
        return False
    if kind == "PREV DAY BREAK" and not (PDB_FIRST <= hm <= PDB_LAST):
        return False
    return not (kind == "BREAKOUT" and hm >= BREAKOUT_LAST)


def choppy(ind):
    """(is_choppy, vwap_crosses, ema_crosses) over the last CHOP_WINDOW candles."""
    w = ind.iloc[-CHOP_WINDOW:]

    def crosses(x):
        sg = np.sign(x.dropna())
        sg = sg[sg != 0]
        return int((sg != sg.shift()).sum() - 1) if len(sg) else 0
    vc, ec = crosses(w["vwap_gap"]), crosses(w["ema9"] - w["ema21"])
    return vc >= CHOP_MAX_CROSSES or ec >= CHOP_MAX_CROSSES, vc, ec


def accuracy_ok(df, ind, s, st) -> bool:
    """v8.3: opposite-direction flips within FLIP_COOLDOWN_MIN are blocked, and chop blocks CHOP_KINDS."""
    if not ACCURACY_MODE or s["kind"] not in LIVE_KINDS:
        return True
    if s["kind"] == "PREV DAY BREAK":      # tested without the flip cooldown and chop filter
        return True
    if s["kind"] == "TREND PULLBACK":      # v9.18: tested without the flip cooldown and chop filter (it only trades WITH the day trend)
        return True
    if s["kind"] == "RANGE BREAKOUT":      # v9.15: tested without the flip cooldown and chop filter (a range breakout comes out of a quiet range)
        return True
    if (st.last_dir is not None and s["signal"] != st.last_dir
            and (df.index[-1] - st.last_dir_t).total_seconds() < FLIP_COOLDOWN_MIN * 60):
        return False
    if (SAME_DIR_COOLDOWN_MIN and st.last_dir is not None and s["signal"] == st.last_dir
            and 0 < (df.index[-1] - st.last_dir_t).total_seconds() < SAME_DIR_COOLDOWN_MIN * 60):
        return False       # v9.14: a second alert on the same move
    return not (s["kind"] in CHOP_KINDS and choppy(ind)[0])


def mark_dir(st, df, signal) -> None:
    st.last_dir, st.last_dir_t = signal, df.index[-1]


def detect_opening_break(df):
    """OPENING BREAK: the first close beyond the 09:15-09:29 range (09:30 to OPENING_BREAK_UNTIL)."""
    n = len(df)
    if n <= OPENING_RANGE_MIN:
        return None
    t = df.index[-1]
    if (t.hour, t.minute) >= OPENING_BREAK_UNTIL:
        return None
    hi, lo = df["High"].iloc[:OPENING_RANGE_MIN].max(), df["Low"].iloc[:OPENING_RANGE_MIN].min()
    closes = df["Close"].iloc[OPENING_RANGE_MIN:]
    first = next((k for k, c in enumerate(closes) if c > hi or c < lo), None)
    if first is None or first != len(closes) - 1:
        return None  # not the first close beyond the range, or this candle is not it
    c = float(closes.iloc[-1])
    up = c > hi
    mid = float((hi + lo) / 2)
    if ACCURACY_MODE and abs(c - mid) > OB_MAX_RISK_PTS:
        return None  # v8.3: range too wide (stop too far), skip
    return {"signal": CALL if up else PUT, "key": f"{t:%Y-%m-%d}", "entry": c, "stop": mid, "d": 1 if up else -1,
            "why": [f"First close {'above' if up else 'below'} the opening range {lo:,.1f} to {hi:,.1f}",
                    f"Stop idea: the range middle {mid:,.1f} ({abs(c - mid):.0f} pts risk). "
                    f"Exit idea: {OB_EXIT[0]}:{OB_EXIT[1]:02d}"]}


def swing_replay(df):
    """All SWING signals so far today (same rules live and in the end-of-day replay).
    A swing bottom is confirmed when price closes SWING_PTS above the lowest low since the last signal (and that
    low is at least SWING_MIN_BARS candles old) -> CALL. A swing top is the mirror image -> PUT.
    Signals must alternate (CALL, PUT, CALL ...). Returns a list of dicts."""
    if len(df) < 10:
        return []
    mins = df.index.hour * 60 + df.index.minute
    sel = np.flatnonzero((mins >= SWING_START[0] * 60 + SWING_START[1]) & (mins <= SWING_EXIT[0] * 60 + SWING_EXIT[1]))
    if len(sel) < 2:
        return []
    hi, lo, cl = df["High"].values, df["Low"].values, df["Close"].values
    ema = df["Close"].ewm(span=9, adjust=False).mean().values
    out, last_d, last_i = [], 0, None
    h = l = sel[0]
    for i in sel[1:]:
        if hi[i] > hi[h]:
            h = i
        if lo[i] < lo[l]:
            l = i
        c, d, ext_i = cl[i], 0, None
        if last_d != 1 and c - lo[l] >= SWING_PTS and i - l >= SWING_MIN_BARS:
            d, ext_i = 1, l
            if SWING_EMA_CONFIRM and c < ema[i]:
                d = 0
        elif last_d != -1 and hi[h] - c >= SWING_PTS and i - h >= SWING_MIN_BARS:
            d, ext_i = -1, h
            if SWING_EMA_CONFIRM and c > ema[i]:
                d = 0
        if d and (last_i is None or mins[i] - mins[last_i] >= SWING_COOLDOWN_MIN):
            ext = float(lo[ext_i] if d > 0 else hi[ext_i])
            out.append({"i": int(i), "time": df.index[i], "d": d, "signal": CALL if d > 0 else PUT,
                        "entry": float(c), "extreme": ext, "ext_time": df.index[ext_i],
                        "stop": ext - d * SWING_STOP_BUFFER})
            last_d, last_i = d, i
            h = l = i
    return out


def detect_swing(df):
    """SWING: a top or bottom just confirmed on the latest candle (v8)."""
    sigs = swing_replay(df)
    if not sigs or sigs[-1]["i"] != len(df) - 1:
        return None
    s = sigs[-1]
    d, kind = s["d"], "bottom" if s["d"] > 0 else "top"
    return {"signal": s["signal"], "key": f"{s['time']:%H:%M}", "entry": s["entry"], "stop": s["stop"], "d": d,
            "why": [f"Swing {kind} {s['extreme']:,.1f} at {s['ext_time']:%H:%M}, price has reversed "
                    f"{abs(s['entry'] - s['extreme']):.0f} pts ({SWING_PTS}-pt swing)",
                    f"Stop idea: {s['stop']:,.1f} ({abs(s['entry'] - s['stop']):.0f} pts risk). Exit idea: the next "
                    f"swing signal, or {SWING_EXIT[0]}:{SWING_EXIT[1]:02d}",
                    "Late by design (confirmed after the reversal). About 4 in 10 swings win, a few big runs pay."]}


def swing_outcomes(d):
    """End-of-day result of every swing trade: held to the next swing signal (or SWING_EXIT), stop at the extreme +/- buffer.
    Honours the v9.12 time rule (no new swing signal at or after SWING_LAST). Returns (lines, total_pts, trades)."""
    sigs = [s for s in swing_replay(d) if (s["time"].hour, s["time"].minute) < SWING_LAST]
    lines, total = [], 0.0
    exit_i = int(np.flatnonzero(d.index.hour * 60 + d.index.minute <= SWING_EXIT[0] * 60 + SWING_EXIT[1])[-1]) if len(d) else 0
    for k, s in enumerate(sigs):
        end = sigs[k + 1]["i"] if k + 1 < len(sigs) else exit_i
        res, how = None, ("next swing " + f"{sigs[k + 1]['time']:%H:%M}") if k + 1 < len(sigs) else f"{SWING_EXIT[0]}:{SWING_EXIT[1]:02d}"
        for j in range(s["i"] + 1, end + 1):
            if (s["d"] > 0 and d["Low"].iloc[j] <= s["stop"]) or (s["d"] < 0 and d["High"].iloc[j] >= s["stop"]):
                res, how = s["d"] * (s["stop"] - s["entry"]), f"stopped {d.index[j]:%H:%M}"
                break
        if res is None:
            res = s["d"] * (d["Close"].iloc[end] - s["entry"])
        total += res
        lines.append(f"{s['time']:%H:%M} {'CALL' if s['d'] > 0 else 'PUT'} SWING @{s['entry']:,.1f} | stop {s['stop']:,.0f} | "
                     f"result {res:+.0f} ({how})")
    return lines, total, len(sigs)


_EXP = {"day": None, "failed": None}


def expiry_day_note() -> str:
    """v9.10: one information line when today is a Nifty option expiry day, else an empty string. Never raises,
    and a failed lookup is not retried until tomorrow (so it can never slow the alerts down)."""
    if not EXPIRY_NOTE:
        return ""
    today = datetime.now(IST).strftime("%Y-%m-%d")
    try:
        if _EXP["failed"] == today:
            return ""
        exp = option_expiry()
    except Exception as e:
        _EXP["failed"] = today
        print(f"  expiry lookup failed: {e}")
        return ""
    if exp == today:
        return ("Expiry day: today is the Nifty option expiry. Premiums decay fast and spreads can be wide "
                "(information only, nothing is blocked).\n")
    return ""


def vp_result(d, i, sig):
    """+1 win / -1 loss for one signal: +/-ALERT_RISK_PTS within 60 candles (stop checked first inside a candle),
    else the sign of the 60-candle net. Same test as the replay."""
    sign = 1 if sig == CALL else -1
    entry = float(d["Close"].iloc[i])
    last = min(i + 60, len(d) - 1)
    for j in range(i + 1, last + 1):
        hi, lo = float(d["High"].iloc[j]), float(d["Low"].iloc[j])
        if (sign > 0 and lo <= entry - ALERT_RISK_PTS) or (sign < 0 and hi >= entry + ALERT_RISK_PTS):
            return -1
        if (sign > 0 and hi >= entry + ALERT_RISK_PTS) or (sign < 0 and lo <= entry - ALERT_RISK_PTS):
            return 1
    return 1 if sign * (float(d["Close"].iloc[last]) - entry) > 0 else -1


def vp_drift_check(df, fut, path=None):
    """v9.10: score today's VOLUME PRICE alerts, store them, return (status_line, warning_or_None).
    Re-running the same day replaces that day's entry, so nothing is counted twice."""
    path = path or DRIFT_FILE
    d = df.between_time("09:15", "15:30")
    f = fut.between_time("09:15", "15:30") if fut is not None else None
    found = day_signals(d, f)
    day = f"{d.index[-1]:%Y-%m-%d}"
    today = [vp_result(d, i, sig) for _, kind, sig, i in found if kind == "VOLUME PRICE"]
    try:
        with open(path, encoding="utf-8") as fh:
            hist = json.load(fh)
    except (OSError, ValueError):
        hist = {}
    hist[day] = today
    for old in sorted(hist)[:-120]:                      # keep about 6 months
        hist.pop(old, None)
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(hist, fh)
    except OSError as e:
        print(f"  drift file not saved: {e}")
    allr = [r for k in sorted(hist) for r in hist[k]]
    tw = sum(1 for r in today if r > 0)
    head = f"VOLUME PRICE today: {len(today)} alerts, {tw} won" if today else "VOLUME PRICE today: no alerts"
    if len(allr) < DRIFT_WINDOW:
        return f"{head}. Live check: building history ({len(allr)} of {DRIFT_WINDOW} alerts so far).", None
    win = sum(1 for r in allr[-DRIFT_WINDOW:] if r > 0) / DRIFT_WINDOW * 100
    line = f"{head}. Live win rate, last {DRIFT_WINDOW} alerts: {win:.0f}% (replay was about 62%)."
    warn = None
    if win < DRIFT_MIN_WIN_PCT:
        warn = (f"VOLUME PRICE DRIFT WARNING\nOnly {win:.0f}% of the last {DRIFT_WINDOW} VOLUME PRICE alerts won "
                f"(+{ALERT_RISK_PTS} before -{ALERT_RISK_PTS} within 60 min). The replay was about 62%.\n"
                "The edge may be gone or the market has changed. Consider pausing it or paper-trading only, "
                "and re-test on the recent days.\n\nNot financial advice.")
    return line, warn


def detect_volume_price(df, ind):
    """VOLUME PRICE (v9.8): the last VP_WINDOW candles moved >= VP_MIN_MOVE_PTS with volume clearly UP or DOWN
    versus normal, and futures sit on the same side of VWAP as the move. Direction = direction of the price move."""
    n = len(df)
    if n < 31 or "vol_x" not in ind or len(ind) < n:      # 31 candles: the 30-minute momentum check needs them
        return None
    t = df.index[-1]
    vx = ind["vol_x"].iloc[-VP_WINDOW:]
    gap, rs = ind["vwap_gap"].iloc[-1], ind["rsi"].iloc[-1]
    if vx.isna().any() or pd.isna(rs) or (VP_VWAP_CONFIRM and pd.isna(gap)):
        return None
    if float(vx.max()) > VP_SPIKE_MAX:
        return None
    v = float(vx.mean())
    price = float(df["Close"].iloc[-1])
    move = price - float(df["Close"].iloc[-1 - VP_WINDOW])
    if abs(move) < VP_MIN_MOVE_PTS or abs(move) >= VP_MOVE_MAX:
        return None
    move30 = price - float(df["Close"].iloc[-31])
    if (1 if move > 0 else -1) * move30 < VP_MOVE30_MIN:
        return None
    if v >= VP_VOL_UP_X:
        vtxt = "UP"
    elif v <= VP_VOL_DOWN_X:
        vtxt = "DOWN"
    else:
        return None
    d = 1 if move > 0 else -1
    if VP_VWAP_CONFIRM and d * float(gap) <= 0:
        return None
    lo, hi = VP_CALL_RSI if d > 0 else VP_PUT_RSI
    if not lo < float(rs) < hi:
        return None
    return {"signal": CALL if d > 0 else PUT, "key": f"{t:%Y-%m-%d %H:%M}", "entry": price,
            "stop": price - d * ALERT_RISK_PTS, "d": d,
            "why": [f"Volume {vtxt} + price {'UP' if d > 0 else 'DOWN'}: {move:+.1f} pts in {VP_WINDOW} candles, "
                    f"average volume {v:.1f}x normal",
                    f"✓ Futures {'above' if d > 0 else 'below'} VWAP by {abs(float(gap)):.0f} pts (VWAP confirmation)" if VP_VWAP_CONFIRM
                    else "VWAP confirmation is off",
                    f"✓ RSI {float(rs):.0f} (zone {lo}-{hi})",
                    f"✓ No volume spike above {VP_SPIKE_MAX}x in the last {VP_WINDOW} candles",
                    f"✓ 30-minute move {move30:+.0f} pts agrees (min {VP_MOVE30_MIN}), and the 3-candle move is not stretched (under {VP_MOVE_MAX})",
                    "Replay: about 6 in 10 hit +30 before -30 (35 days, no costs). Keep the stop."]}


def sr_swing_zones(df):
    """v9.14: price-action zones from 5-minute swing highs / lows (today, only confirmed swings) plus yesterday's high / low.
    Returns a list of (level, touches). A swing is confirmed once SRB_SWING_N candles have closed after it."""
    f = df.resample("5min", label="left", closed="left").agg({"High": "max", "Low": "min"}).dropna()
    n = SRB_SWING_N
    now_end = df.index[-1] + pd.Timedelta(minutes=1)
    hi, lo, ts = f["High"].values, f["Low"].values, f.index
    pts = []
    for i in range(n, len(f) - n):
        if ts[i] + pd.Timedelta(minutes=5 * (n + 1)) > now_end:
            break
        hs, ls = hi[i - n:i + n + 1], lo[i - n:i + n + 1]
        if hi[i] == hs.max() and (hs == hi[i]).sum() == 1:
            pts.append(float(hi[i]))
        if lo[i] == ls.min() and (ls == lo[i]).sum() == 1:
            pts.append(float(lo[i]))
    for k in ("high", "low"):
        if _PREV.get(k):
            pts.append(float(_PREV[k]))
    if not pts:
        return []
    pts.sort()
    cl = [[pts[0]]]
    for x in pts[1:]:
        if x - sum(cl[-1]) / len(cl[-1]) <= SRB_ZONE_PTS:
            cl[-1].append(x)
        else:
            cl.append([x])
    return [(sum(c) / len(c), len(c)) for c in cl]


def _rb_events(df) -> dict:
    """v9.15: {time of the last 1-minute candle of a 5-minute bar: (d, range high, range low)} for every RANGE BREAKOUT today.
    Same bar grouping as the 38-day test: bars start at 09:15, one alert per RB_BARS bars, the 6 bars before must fit in RB_MAX_RANGE."""
    d = df[df.index.date == df.index[-1].date()]
    if len(d) < RB_BARS * 5 + 5:
        return {}
    mins = d.index.hour * 60 + d.index.minute - (9 * 60 + 15)
    bars = [(float(z["High"].max()), float(z["Low"].min()), float(z["Close"].iloc[-1]), z.index[-1],
             (z.index[-1].hour * 60 + z.index[-1].minute - (9 * 60 + 15)) % 5)
            for _, z in d.groupby(mins // 5)]
    ev, last = {}, -99
    for j in range(RB_BARS, len(bars)):
        hi, lo, cl, end, off = bars[j]
        prev = bars[j - RB_BARS:j]
        ph, pl = max(b[0] for b in prev), min(b[1] for b in prev)
        if ph - pl > RB_MAX_RANGE or off != 4 or not (RB_FIRST <= (end.hour, end.minute) <= RB_LAST):
            continue
        sgn = 1 if cl > ph else -1 if cl < pl else 0
        if sgn and j - last >= RB_BARS:
            last = j
            ev[end] = (sgn, ph, pl)
    return ev


def detect_range_breakout(df, ind):
    """RANGE BREAKOUT (v9.15): 30 minutes inside a tight range, then a 5-minute close beyond it."""
    if not RB_ENABLED or len(df) < RB_BARS * 5 + 5:
        return None
    hit = _rb_events(df).get(df.index[-1])
    if not hit:
        return None
    d, ph, pl = hit
    price = float(df["Close"].iloc[-1])
    return {"signal": CALL if d > 0 else PUT, "key": f"{df.index[-1]:%Y-%m-%d} RB {df.index[-1]:%H%M}", "entry": price,
            "stop": price - d * ALERT_RISK_PTS, "d": d,
            "why": [f"Tight range {pl:,.0f} to {ph:,.0f} ({ph - pl:.0f} pts) for the last {RB_BARS * 5} minutes; the 5-minute bar just closed "
                    f"{'above' if d > 0 else 'below'} it at {price:,.1f}",
                    "38-day test (ATM option, stop 15 / target 30 / 45 min, costs in): 45% won, only about Rs 68 a trade. Paper trade it; keep the stop."]}


def detect_sr_bounce(df, ind):
    """SR BOUNCE (v9.14): the last candle dips into a support zone and closes back above it (CALL), or spikes into a
    resistance zone and closes back below it (PUT). Zone needs SRB_MIN_TOUCHES touches; EMA21/EMA50 and futures VWAP must agree."""
    if not SRB_ENABLED or len(df) < 40 or len(ind) < len(df):
        return None
    t = df.index[-1]
    if (t.hour, t.minute) < SRB_FIRST:
        return None
    r, p, x = df.iloc[-1], df.iloc[-2], ind.iloc[-1]
    gap = x["vwap_gap"]
    if pd.isna(gap) or pd.isna(x["ema21"]) or pd.isna(x["ema50"]):
        return None
    up_ok = x["ema21"] > x["ema50"] and gap > 0
    dn_ok = x["ema21"] < x["ema50"] and gap < 0
    best = None
    for lvl, touches in sr_swing_zones(df):
        if touches < SRB_MIN_TOUCHES:
            continue
        b = SRB_BUF
        if (up_ok and lvl - 2 * b <= r.Low <= lvl + b and r.Close > lvl and r.Close > r.Open and p.Close > lvl - b):
            d = 1
        elif (dn_ok and lvl - b <= r.High <= lvl + 2 * b and r.Close < lvl and r.Close < r.Open and p.Close < lvl + b):
            d = -1
        else:
            continue
        if best is None or touches > best[2]:
            best = (lvl, d, touches)
    if best is None:
        return None
    lvl, d, touches = best
    price = float(r.Close)
    return {"signal": CALL if d > 0 else PUT, "key": f"{t:%Y-%m-%d} {round(lvl / 10)}", "entry": price,
            "stop": price - d * ALERT_RISK_PTS, "d": d,
            "why": [f"{'Support' if d > 0 else 'Resistance'} zone {lvl:,.0f} ({touches} swing touches today / yesterday) "
                    f"{'held: candle dipped in and closed back above' if d > 0 else 'rejected: candle spiked in and closed back below'}",
                    f"✓ EMA21 {'above' if d > 0 else 'below'} EMA50, futures {'above' if d > 0 else 'below'} VWAP by {abs(float(gap)):.0f} pts",
                    "Replay (33 days, 09:30-14:00): about 59% hit +30 before -30, no costs. Keep the stop."]}


def opening_break_outcome(d, t, sig, i):
    """Result of an opening break held to the exit time, with a stop at the range middle."""
    sign = 1 if sig == CALL else -1
    entry = d["Close"].iloc[i]
    hi, lo = d["High"].iloc[:OPENING_RANGE_MIN].max(), d["Low"].iloc[:OPENING_RANGE_MIN].min()
    stop, res, how = (hi + lo) / 2, None, f"{OB_EXIT[0]}:{OB_EXIT[1]:02d}"
    for j in range(i + 1, len(d)):
        ts = d.index[j]
        if (sign > 0 and d["Low"].iloc[j] <= stop) or (sign < 0 and d["High"].iloc[j] >= stop):
            res, how = sign * (stop - entry), f"stopped {ts:%H:%M}"
            break
        if (ts.hour, ts.minute) >= OB_EXIT:
            res = sign * (d["Close"].iloc[j] - entry)
            break
    if res is None:
        res, how = sign * (d["Close"].iloc[-1] - entry), "close"
    return (f"{t:%H:%M} {'CALL' if sign > 0 else 'PUT'} OPENING BREAK @{entry:,.1f} | stop {stop:,.0f} | "
            f"result {res:+.0f} ({how})")


def opening_read_message(df, prev_close=None) -> str:
    o, c = df["Open"].iloc[0], df["Close"].iloc[OPENING_RANGE_MIN - 1]
    hi, lo = df["High"].iloc[:OPENING_RANGE_MIN].max(), df["Low"].iloc[:OPENING_RANGE_MIN].min()
    mv = c - o
    bias = "UP" if mv >= 15 else "DOWN" if mv <= -15 else "FLAT (under 15 pts)"
    lines = ["OPENING READ (first 15 minutes)"]
    if prev_close:
        lines.append(f"Gap: {o - prev_close:+,.0f} pts (open {o:,.1f} vs yesterday's close {prev_close:,.1f})")
    lines += [f"First 15 min: {mv:+,.0f} pts ({o:,.1f} to {c:,.1f})",
              f"Range: {lo:,.1f} to {hi:,.1f}",
              f"Bias: {bias}",
              f"Break levels: a close above {hi:,.1f} = UP break, below {lo:,.1f} = DOWN break "
              f"(an OPENING BREAK alert is sent if it happens before 10:00).",
              "Past 12 days: the first-15-minute direction matched the day on 9 of 12 days, and the day's "
              "high or low was already set by 09:48 on all 12. Small sample, context only.",
              "", "Not financial advice."]
    if NR_ENABLED and _PREV.get("nr_rank"):          # v9.16
        lines.insert(len(lines) - 3, (f"Narrow-range day: yesterday's range {_PREV['yrange']:.0f} pts ranks {_PREV['nr_rank']} of the last {NR_LOOKBACK} sessions - "
                                      + ("an NR BREAKOUT alert is ARMED for today." if _PREV.get("nr") else "no NR BREAKOUT alert today.")))
    return "\n".join(lines)


_PREV = {"high": None, "low": None, "close": None, "nr": None, "yrange": None, "nr_rank": None}


def detect_nr_breakout(df, ind):
    """NR BREAKOUT (v9.16): yesterday was a narrow-range day (see fetch_prev_levels). The FIRST 5-minute bar of today that closes beyond the
    09:15-09:29 range, between NR_FIRST and NR_LAST, gives one CALL / PUT idea. Not back-tested: paper trade first."""
    if not NR_ENABLED or not _PREV.get("nr") or len(df) < 20:
        return None
    d = df[df.index.date == df.index[-1].date()]
    if len(d) < 20 or (d.index[0].hour, d.index[0].minute) != (9, 15):        # the day must be complete from 09:15
        return None
    mins = d.index.hour * 60 + d.index.minute - (9 * 60 + 15)
    if mins[-1] % 5 != 4:                                                     # only on the last 1-minute candle of a 5-minute bar
        return None
    bars = [(float(z["High"].max()), float(z["Low"].min()), float(z["Close"].iloc[-1]), z.index[-1]) for _, z in d.groupby(mins // 5)]
    if len(bars) < 4:
        return None
    orh, orl = max(b[0] for b in bars[:3]), min(b[1] for b in bars[:3])
    for _, _, cl, end in bars[3:]:
        if not (NR_FIRST <= (end.hour, end.minute) <= NR_LAST):
            continue
        sgn = 1 if cl > orh else -1 if cl < orl else 0
        if not sgn:
            continue
        if end != df.index[-1]:                                               # the first breakout came earlier: one alert a day
            return None
        return {"signal": CALL if sgn > 0 else PUT, "key": f"{end:%Y-%m-%d} NR {end:%H%M}", "entry": cl,
                "stop": cl - sgn * ALERT_RISK_PTS, "d": sgn,
                "why": [f"Narrow-range day: yesterday's range was {_PREV['yrange']:.0f} pts, rank {_PREV['nr_rank']} of the last {NR_LOOKBACK} sessions "
                        "(1 = smallest). Quiet days are often followed by a wider one.",
                        f"First 5-minute close {'above' if sgn > 0 else 'below'} the opening range {orl:,.1f} to {orh:,.1f}, at {cl:,.1f}.",
                        "New setup, not back-tested: paper trade first and keep the stop."]}
    return None


def _tpb_day_trend(df, ind) -> int:
    """v9.18: +1 / -1 when today is a TREND day by the 10:15 DAY TYPE rule (first hour > DAYTYPE_MIN_FH_PTS and futures on the same side of VWAP), else 0."""
    d = df[df.index.date == df.index[-1].date()]
    if len(d) < OPENING_RANGE_MIN + 5 or (d.index[0].hour, d.index[0].minute) != (9, 15):
        return 0
    mins = d.index.hour * 60 + d.index.minute
    sub = d[mins <= DAYTYPE_AT[0] * 60 + DAYTYPE_AT[1]]
    if (sub.index[-1].hour, sub.index[-1].minute) != DAYTYPE_AT:        # the 10:15 candle must exist
        return 0
    move = float(sub["Close"].iloc[-1] - d["Open"].iloc[0])
    g = ind["vwap_gap"].reindex(sub.index).iloc[-1]
    if pd.isna(g) or abs(move) <= DAYTYPE_MIN_FH_PTS or move * g <= 0:
        return 0
    return 1 if move > 0 else -1


def _tpb_events(df, ind) -> list:
    """v9.18: candle times of every TREND PULLBACK trigger today after the one-at-a-time cooldown (same on live and replay)."""
    dtr = _tpb_day_trend(df, ind)
    if not dtr:
        return []
    day = df.index[-1].date()
    out, last = [], None
    for k in range(len(df)):
        t = df.index[k]
        if t.date() != day or not (TPB_FIRST <= (t.hour, t.minute) <= TPB_LAST):
            continue
        x = ind.iloc[k]
        if pd.isna(x["vwap_gap"]) or pd.isna(x["ema21"]) or pd.isna(x["ema50"]):
            continue
        r, e21 = df.iloc[k], float(x["ema21"])
        if dtr > 0:
            hit = (r["Low"] <= e21 + TPB_SLACK_PTS and r["Close"] > r["Open"] and r["Close"] > e21
                   and x["vwap_gap"] > 0 and e21 > x["ema50"])
        else:
            hit = (r["High"] >= e21 - TPB_SLACK_PTS and r["Close"] < r["Open"] and r["Close"] < e21
                   and x["vwap_gap"] < 0 and e21 < x["ema50"])
        if not hit:
            continue
        if last is not None and (t - last).total_seconds() < TPB_COOLDOWN_MIN * 60:
            continue
        last = t
        out.append((t, dtr))
    return out


def detect_trend_pullback(df, ind):
    """TREND PULLBACK (v9.18): on a TREND day, the candle pulls back to EMA21 and closes back in the trend direction."""
    if not TPB_ENABLED or len(df) < 40 or len(ind) < len(df):
        return None
    t = df.index[-1]
    if not (TPB_FIRST <= (t.hour, t.minute) <= TPB_LAST):
        return None
    hit = next((d for tt, d in _tpb_events(df, ind) if tt == t), None)
    if not hit:
        return None
    price, e21 = float(df["Close"].iloc[-1]), float(ind["ema21"].iloc[-1])
    return {"signal": CALL if hit > 0 else PUT, "key": f"{t:%Y-%m-%d} TPB {t:%H%M}", "entry": price,
            "stop": price - hit * TPB_STOP_PTS, "d": hit,
            "why": [f"TREND {'UP' if hit > 0 else 'DOWN'} day (first hour beyond {DAYTYPE_MIN_FH_PTS} pts, futures on the same side of VWAP).",
                    f"Pullback to EMA21 ({e21:,.1f}): the candle reached it and closed {'green above' if hit > 0 else 'red below'} it at {price:,.1f}; "
                    "EMA21 / EMA50 and futures VWAP agree with the trend.",
                    f"Idea: stop {price - hit * TPB_STOP_PTS:,.1f} ({TPB_STOP_PTS} pts), target {price + hit * TPB_TARGET_PTS:,.1f} ({TPB_TARGET_PTS} pts), "
                    f"time exit after {TPB_HOLD_MIN} min. New in v9.18: paper trade first."]}


def detect_prev_day_break(df, ind):
    """PREV DAY BREAK (TEST): the first 1-minute close of the day (from PDB_FIRST) that crosses above yesterday's high with futures above VWAP
    (CALL), or below yesterday's low with futures below VWAP (PUT). One alert per side per day."""
    if not PDB_ENABLED or not _PREV.get("high") or not _PREV.get("low") or len(df) < 2:
        return None
    today = df.index[-1].date()
    close, gap = df["Close"], ind["vwap_gap"]
    for sgn, level, name in ((1, _PREV["high"], "high"), (-1, _PREV["low"], "low")):
        cross = ((sgn * (close - level) > 0) & (sgn * (close.shift(1) - level) <= 0) & (sgn * gap > 0))
        hits = [t for t in df.index[cross.values] if t.date() == today and PDB_FIRST <= (t.hour, t.minute) <= PDB_LAST]
        if not hits or len(df) - 1 - df.index.get_loc(hits[0]) > LATE_GRACE:      # only the first cross, and only while it is fresh
            continue
        price = float(close.iloc[-1])
        return {"signal": CALL if sgn > 0 else PUT, "key": f"{today} PDB {name}", "entry": price,
                "stop": price - sgn * ALERT_RISK_PTS, "d": sgn,
                "why": [f"1-minute close {'above' if sgn > 0 else 'below'} yesterday's {name} {level:,.1f}, at {float(close.loc[hits[0]]):,.1f}.",
                        f"Futures are {'above' if sgn > 0 else 'below'} VWAP.",
                        f"Stop idea {price - sgn * ALERT_RISK_PTS:,.1f}. TEST alert: paper trade only."]}
    return None


def fetch_prev_levels():
    """v9.13: yesterday's high / low / close from the daily candles. Never raises; fills _PREV (None where unknown)."""
    try:
        token = os.environ.get("UPSTOX_ACCESS_TOKEN")
        today = datetime.now(IST).date()
        url = (f"https://api.upstox.com/v3/historical-candle/{quote(INDEX_KEY, safe='')}/days/1/"
               f"{(today - timedelta(days=1)).isoformat()}/{(today - timedelta(days=14)).isoformat()}")
        r = requests.get(url, headers={"Accept": "application/json", "Authorization": f"Bearer {token}"}, timeout=10)
        r.raise_for_status()
        candles = r.json()["data"]["candles"]   # [ts, o, h, l, c, ...]
        if candles:
            cs = sorted(candles, key=lambda x: x[0], reverse=True)          # newest first
            c = cs[0]
            _PREV.update(high=float(c[2]), low=float(c[3]), close=float(c[4]))
            rngs = [float(x[2]) - float(x[3]) for x in cs[:NR_LOOKBACK]]    # v9.16: is yesterday a narrow-range day? (today's flag; a replay of an older day reuses it)
            if len(rngs) >= NR_LOOKBACK:
                rank = sorted(rngs).index(rngs[0]) + 1                       # 1 = the smallest of the last NR_LOOKBACK sessions
                _PREV.update(nr=rank <= NR_RANK, yrange=rngs[0], nr_rank=rank)
    except Exception as e:
        print(f"Previous day levels not available ({e}); support / resistance will use today's levels only.")


def sr_levels(df, price):
    """v9.13: list of (value, label) support / resistance candidates."""
    lv = []
    for k, lab in (("high", "prev day high"), ("low", "prev day low"), ("close", "prev day close")):
        if _PREV.get(k):
            lv.append((float(_PREV[k]), lab))
    if len(df) > 1:
        prior = df.iloc[:-1]                      # before the signal candle, so a fresh high is not its own resistance
        lv += [(float(prior["High"].max()), "day high"), (float(prior["Low"].min()), "day low")]
    if len(df) > OPENING_RANGE_MIN:
        o = df.iloc[:OPENING_RANGE_MIN]
        lv += [(float(o["High"].max()), "opening high"), (float(o["Low"].min()), "opening low")]
    if SR_ROUND_STEP:
        base = round(price / SR_ROUND_STEP) * SR_ROUND_STEP
        lv += [(float(base + k * SR_ROUND_STEP), "round") for k in range(-2, 3)]
    if SR_USE_VIX and _PREV.get("close"):                 # v9.17: VIX 1-sigma day range around yesterday's close
        try:
            vx = _VIX["now"] if _VIX.get("now") is not None else _VIX.get("prev")
            if vx:
                em = float(_PREV["close"]) * (float(vx) / 100.0) / math.sqrt(252)
                lv += [(float(_PREV["close"]) + em, "VIX 1-sigma up"), (float(_PREV["close"]) - em, "VIX 1-sigma down")]
        except Exception:
            pass
    if SR_USE_OI_WALLS and OPTION_DATA:
        try:
            o = option_snapshot(price)
            if o:
                if o.get("call_wall"):
                    lv.append((float(o["call_wall"]), "call OI wall"))
                if o.get("put_wall"):
                    lv.append((float(o["put_wall"]), "put OI wall"))
        except Exception:
            pass
    return lv


def sr_nearest(df, price):
    """v9.13: ((support, label, dist), (resistance, label, dist)); either side None when there is no level."""
    lv = sr_levels(df, price)

    def pick(cands, sign):
        if not cands:
            return None
        cands.sort(key=lambda x: sign * (x[0] - price))
        v0 = cands[0][0]
        labs = [lab for v, lab in cands if abs(v - v0) <= SR_MERGE_PTS]
        seen = list(dict.fromkeys(labs))
        return v0, " + ".join(seen[:3]), abs(v0 - price)
    below = [x for x in lv if x[0] < price]
    above = [x for x in lv if x[0] > price]
    return pick(below, -1), pick(above, 1)


def sr_note(df, price, signal) -> str:
    """v9.13: one information line with the nearest support and resistance, plus a warning when the opposing one is close."""
    if not SR_ENABLED:
        return ""
    try:
        sup, res = sr_nearest(df, price)
        parts = [f"support {sup[0]:,.0f} ({sup[1]}, {sup[2]:.0f} pts below)" if sup else "support none",
                 f"resistance {res[0]:,.0f} ({res[1]}, {res[2]:.0f} pts above)" if res else "resistance none"]
        line = "Levels: " + " | ".join(parts)
        if signal == CALL and res and res[2] <= SR_NEAR_PTS:
            line += f" <- resistance only {res[2]:.0f} pts above this CALL (little room)"
        elif signal == PUT and sup and sup[2] <= SR_NEAR_PTS:
            line += f" <- support only {sup[2]:.0f} pts below this PUT (little room)"
        return line + "\n"
    except Exception as e:
        print(f"  support / resistance failed: {e}")
        return ""


def sr_check(df, fut, price, signal):
    """v9.17: (weak_reasons, text). The room to the nearest OPPOSING level (support / resistance incl. option OI walls and the VIX 1-sigma range)
    read together with futures OI and the near-the-money PCR. WEAK when the level is closer than SR_NEAR_PTS, or closer than SR_ROOM_PTS while
    futures OI is falling or PCR is against the signal. Information in 'tag' mode, a hold-back in 'block' mode. Never raises."""
    try:
        d = 1 if signal == CALL else -1
        sup, res = sr_nearest(df, price)
        opp = res if d > 0 else sup
        room = opp[2] if opp else None
        ob = oi_buildup(df, fut)
        o = option_snapshot(price) if OPTION_DATA else None
        pcr = o.get("pcr_near") if o else None
        pcr_against = pcr is not None and ((d > 0 and pcr <= OPT_PCR_BEAR) or (d < 0 and pcr >= OPT_PCR_BULL))
        oi_falling = ob is not None and ob[1] < 0
        weak = []
        if room is not None and room < SR_NEAR_PTS:
            weak.append(f"{'resistance' if d > 0 else 'support'} only {room:.0f} pts away")
        if room is not None and SR_NEAR_PTS <= room < SR_ROOM_PTS and oi_falling:
            weak.append(f"futures OI falling with a level {room:.0f} pts away")
        if room is not None and SR_NEAR_PTS <= room < SR_ROOM_PTS and pcr_against:
            weak.append(f"PCR {pcr:.2f} against the signal with a level {room:.0f} pts away")
        bits = [f"room {room:.0f} pts to {opp[1]} {opp[0]:,.0f}" if opp else "no opposing level found"]
        if ob:
            bits.append(f"futures OI {ob[0].lower()}")
        if pcr is not None:
            bits.append(f"PCR {pcr:.2f} ({'put writers' if pcr >= OPT_PCR_BULL else 'call writers' if pcr <= OPT_PCR_BEAR else 'balanced'})")
        return weak, ("WEAK (" + "; ".join(weak) + ")" if weak else "OK") + " | " + " | ".join(bits)
    except Exception as e:
        print(f"  S/R check failed: {e}")
        return [], ""


def sr_ok(df, fut, s, price, say=False) -> bool:
    """v9.17: in SR_ROOM_MODE = "block" only: hold back a CALL / PUT alert the S/R check calls WEAK (saved to sr_heldback.csv). Live only, not in the day replay."""
    if SR_ROOM_MODE != "block" or s["kind"] not in LIVE_KINDS:
        return True
    weak, _ = sr_check(df, fut, price, s["signal"])
    if not weak:
        return True
    if say:
        print(f"  {s['kind']} {s['signal']} held back by the S/R check: {'; '.join(weak)}")
        try:
            os.makedirs(DAYTYPE_LOG_DIR, exist_ok=True)
            path = os.path.join(DAYTYPE_LOG_DIR, "sr_heldback.csv")
            new = not os.path.exists(path)
            with open(path, "a", encoding="utf-8") as f:
                if new:
                    f.write("time,kind,signal,price,reasons\n")
                f.write(f"{df.index[-1]:%Y-%m-%d %H:%M},{s['kind']},{s['signal']},{price:.1f},{'; '.join(weak)}\n")
        except Exception as e:
            print(f"  held-back log failed: {e}")
    return False


def fetch_prev_close():
    """Yesterday's Nifty close from the daily candles (None if it cannot be fetched)."""
    token = os.environ.get("UPSTOX_ACCESS_TOKEN")
    today = datetime.now(IST).date()
    url = (f"https://api.upstox.com/v3/historical-candle/{quote(INDEX_KEY, safe='')}/days/1/"
           f"{(today - timedelta(days=1)).isoformat()}/{(today - timedelta(days=10)).isoformat()}")
    r = requests.get(url, headers={"Accept": "application/json", "Authorization": f"Bearer {token}"}, timeout=10)
    r.raise_for_status()
    candles = r.json()["data"]["candles"]   # [ts, o, h, l, c, ...]
    if not candles:
        return None
    return float(max(candles, key=lambda c: c[0])[4])


# ---------------------------------------------------------------- v9.15 DAY TYPE / VIX
_VIX = {"prev": None, "now": None, "open": None}


def _candles_get(url):
    token = os.environ.get("UPSTOX_ACCESS_TOKEN")
    r = requests.get(url, headers={"Accept": "application/json", "Authorization": f"Bearer {token}"}, timeout=10)
    r.raise_for_status()
    return r.json()["data"]["candles"]


def fetch_vix():
    """v9.15: India VIX previous close and today's open / latest. Never raises; fills _VIX (None where unknown)."""
    if not VIX_ENABLED:
        return
    k = quote(VIX_KEY, safe="")
    today = datetime.now(IST).date()
    try:
        c = _candles_get(f"https://api.upstox.com/v3/historical-candle/{k}/days/1/"
                         f"{(today - timedelta(days=1)).isoformat()}/{(today - timedelta(days=10)).isoformat()}")
        if c:
            _VIX["prev"] = float(max(c, key=lambda x: x[0])[4])
    except Exception as e:
        print(f"  India VIX previous close not available ({e})")
    try:
        c = sorted(_candles_get(f"https://api.upstox.com/v3/historical-candle/intraday/{k}/minutes/1"), key=lambda x: x[0])
        if c:
            _VIX["open"], _VIX["now"] = float(c[0][1]), float(c[-1][4])
    except Exception as e:
        print(f"  India VIX today not available ({e})")


def vix_note() -> str:
    if not VIX_ENABLED or (_VIX["now"] is None and _VIX["prev"] is None):
        return ""
    cur = _VIX["now"] if _VIX["now"] is not None else _VIX["prev"]
    txt = f"India VIX {cur:.2f}"
    if _VIX["now"] is not None and _VIX["prev"]:
        txt += f" ({(_VIX['now'] / _VIX['prev'] - 1) * 100:+.1f}% vs yesterday {_VIX['prev']:.2f})"
    elif _VIX["now"] is None:
        txt += " (yesterday's close)"
    return txt + " - information only (no link to trend or range in 38 days)\n"


def day_type_read(df, fut, ind):
    """First-hour read at DAYTYPE_AT: first-hour move, futures-vs-VWAP side, futures OI. None if too few candles."""
    mins = df.index.hour * 60 + df.index.minute
    sub = df[mins <= DAYTYPE_AT[0] * 60 + DAYTYPE_AT[1]]
    if len(sub) < OPENING_RANGE_MIN + 5:
        return None
    o = float(df["Open"].iloc[0])
    px = float(sub["Close"].iloc[-1])
    p = px - o
    g = ind["vwap_gap"].reindex(sub.index).iloc[-1]
    g = None if pd.isna(g) else float(g)
    d = 1 if p > 0 else -1 if p < 0 else 0
    big = abs(p) > DAYTYPE_MIN_FH_PTS
    trend = d if (big and g is not None and d != 0 and (1 if g > 0 else -1) == d) else 0
    if trend:
        label = "TREND UP" if trend > 0 else "TREND DOWN"
    elif not big:
        label = "SMALL FIRST HOUR (low-conviction / choppy day likely)"
    elif g is None:
        label = "BIG FIRST HOUR (futures VWAP unknown)"
    else:
        label = "MIXED (first hour and futures VWAP disagree)"
    oi_do = None
    if fut is not None and "OI" in fut:
        f = fut[fut.index <= sub.index[-1]][["Close", "OI"]].dropna()
        if len(f) > OI_WINDOW:
            oi_do = float(f["OI"].iloc[-1] - f["OI"].iloc[-1 - OI_WINDOW])
    orr = df.iloc[:OPENING_RANGE_MIN]
    return dict(time=f"{sub.index[-1]:%H:%M}", date=f"{sub.index[-1]:%Y-%m-%d}", open=o, price=px, fh=p, vwap_gap=g,
                trend=trend, label=label, oi_do=oi_do, or_hi=float(orr["High"].max()), or_lo=float(orr["Low"].min()))


def _daytype_log(row):
    try:
        import csv
        os.makedirs(DAYTYPE_LOG_DIR, exist_ok=True)
        path = os.path.join(DAYTYPE_LOG_DIR, "daytype_results.csv")
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["date", "time", "label", "trend", "first_hour_pts", "vwap_gap", "fut_oi_chg",
                            "vix_prev", "vix_now", "pcr_near", "entry", "stop", "exit_pts"])
            w.writerow(row)
    except Exception as e:
        print(f"  day type log failed: {e}")


def compute_day_type(df, fut, ind, st):
    """v9.15: once per day, at DAYTYPE_AT. Sets st.day_type and returns the Telegram messages (DAY TYPE, maybe DAY TREND)."""
    dt = day_type_read(df, fut, ind)
    if dt is None:
        return []
    st.day_type = dt
    price = dt["price"]
    lines = [f"DAY TYPE at {dt['time']} (first hour)",
             f"First hour: {dt['fh']:+,.0f} pts (open {dt['open']:,.1f} to {price:,.1f})"]
    if dt["vwap_gap"] is not None:
        lines.append(f"Futures vs VWAP: {dt['vwap_gap']:+,.0f} pts ({'above' if dt['vwap_gap'] > 0 else 'below'})")
    lines.append(f"Day type: {dt['label']}")
    lines.append(f"Rule: first hour bigger than {DAYTYPE_MIN_FH_PTS} pts AND futures on the same side of VWAP = trend day. "
                 "38 days: trend days had the first-hour direction right about 92% (12 days); other days 77% (26 days).")
    if dt["oi_do"] is not None:
        lines.append(f"Futures OI {OI_WINDOW}m: {'rising' if dt['oi_do'] > 0 else 'falling'} ({dt['oi_do'] / 1000:+,.0f}k) - "
                     + ("new positions, bigger-move days were more likely" if dt["oi_do"] > 0 else "covering / unwinding, smaller days were more likely")
                     + " (9 days only, information)")
    pcr = None
    if OPTION_DATA:
        try:
            o = option_snapshot(price)
            pcr = o.get("pcr_near") if o else None
        except Exception:
            pcr = None
    vn = vix_note() if VIX_ENABLED else ""
    if VIX_ENABLED:
        fetch_vix()                 # refresh once at the day-type time
        vn = vix_note()
    out = "\n".join(lines) + "\n" + vn + (option_line(price) if OPTION_DATA else "") + "\nNot financial advice."
    msgs = [out]
    entry = stop = None
    if dt["trend"] and DAYTREND_ALERT:
        t = df.index[-1]
        if (t.hour, t.minute) <= DAYTREND_LAST:
            d = dt["trend"]
            entry = price
            stop = dt["or_lo"] if d > 0 else dt["or_hi"]
            risk = abs(entry - stop)
            oi_txt = ("futures OI rising: confirmed" if dt["oi_do"] and dt["oi_do"] > 0
                      else "futures OI falling: weaker (information)" if dt["oi_do"] is not None else "no futures OI")
            msgs.append(f"DAY TREND: {CALL if d > 0 else PUT}\n"
                        f"Entry {entry:,.1f} (close of {dt['time']}) | Stop idea {stop:,.1f} (other end of the first-15-minute range, "
                        f"{risk:.0f} pts risk) | Exit idea {DAYTREND_EXIT[0]}:{DAYTREND_EXIT[1]:02d}\n"
                        f"First hour {dt['fh']:+,.0f} pts and futures {'above' if d > 0 else 'below'} VWAP; {oi_txt}\n"
                        "Backtest 38 days: held to 15:15, 79% won, +87 pts avg on 19 trades (74% / +82 with the range stop). "
                        "Median threshold chosen on the same days, no costs: expect less live.\n\nNot financial advice. Use your own stop-loss.")
    if entry is not None and DAYTREND_PAPER and paper_trader and PAPER_TRADING:
        try:                          # opened by the main loop right after this alert has been sent
            paper_trader.queue_signal(df.index[-1], dt["trend"], "DAY TREND", datetime.now(IST))
        except Exception as e:
            print(f"  day trend paper queue failed: {e}")
    _daytype_log([dt["date"], dt["time"], dt["label"], dt["trend"], round(dt["fh"], 1),
                  "" if dt["vwap_gap"] is None else round(dt["vwap_gap"], 1),
                  "" if dt["oi_do"] is None else round(dt["oi_do"]), _VIX["prev"] or "", _VIX["now"] or "",
                  "" if pcr is None else round(pcr, 2), "" if entry is None else round(entry, 1),
                  "" if stop is None else round(stop, 1), ""])
    return msgs


def daytrend_change(df, ind, st) -> list:
    """v9.15: direction-change information for a TREND day. WEAKENING = the close is back through the day open for DAYTREND_FLIP_HOLD
    candles (the first-hour move is erased). REVERSED = then the day is DAYTYPE_MIN_FH_PTS beyond the open on the other side AND futures
    are on the other side of VWAP for DAYTREND_FLIP_HOLD candles. Each is sent once a day. 38-day check: WEAKENING came on 4 of 12 trend days
    and the original direction was back in profit by 15:15 on 3 of them (following the reversal averaged -66 pts); REVERSED never happened."""
    dt, h = st.day_type, DAYTREND_FLIP_HOLD
    if not dt or not dt.get("trend"):
        return []
    t = df.index[-1]
    hm = (t.hour, t.minute)
    if hm <= DAYTYPE_AT or hm >= DAYTREND_EXIT or len(df) < h:
        return []
    tr, o = dt["trend"], dt["open"]
    px = float(df["Close"].iloc[-1])
    side = "UP" if tr > 0 else "DOWN"
    rec = [float(c) for c in df["Close"].iloc[-h:]]
    out = []
    if not dt.get("weak_sent") and all(tr * (c - o) < 0 for c in rec):
        dt["weak_sent"] = True
        out.append(f"DAY TREND WEAKENING ({t:%H:%M})\n"
                   f"Nifty {px:,.1f} is back through the day open {o:,.1f} for {h} candles: the first-hour move of {dt['fh']:+,.0f} pts "
                   f"({side} trend day) is erased.\n"
                   "Information only, NOT a reverse-trade signal. In the 38-day check this happened on 4 of 12 trend days and the original "
                   "direction was back in profit by 15:15 on 3 of them (following the reversal averaged -66 pts).\n"
                   "Use it to review your stop on the DAY TREND idea, not to flip.\n\nNot financial advice.")
    if dt.get("weak_sent") and not dt.get("rev_sent"):
        g = [ind["vwap_gap"].iloc[-k] for k in range(1, h + 1)]
        if (all(-tr * (c - o) > DAYTYPE_MIN_FH_PTS for c in rec) and all(pd.notna(x) for x in g)
                and all(-tr * float(x) > 0 for x in g)):
            dt["rev_sent"] = True
            out.append(f"DAY TREND REVERSED ({t:%H:%M})\n"
                       f"Nifty {px:,.1f} is {abs(px - o):,.0f} pts {'below' if tr > 0 else 'above'} the open and futures are "
                       f"{'below' if tr > 0 else 'above'} VWAP for {h} candles: the day now meets the trend rule on the OTHER side "
                       f"({'DOWN' if tr > 0 else 'UP'}).\n"
                       "Information only. This had not happened in 38 days, so there is no backtest for acting on it.\n\nNot financial advice.")
    return out


def against_day_trend(st, signal) -> bool:
    dt = st.day_type
    if not DAYTYPE_ENABLED or DAYTYPE_MODE == "off" or not dt or not dt.get("trend"):
        return False
    return (1 if signal == CALL else -1) != dt["trend"]


def daytype_ok(st, df, s) -> bool:
    """'block' mode only: drop DAYTYPE_BLOCK_KINDS alerts that go against a TREND day."""
    if DAYTYPE_MODE != "block" or s["kind"] not in DAYTYPE_BLOCK_KINDS:
        return True
    return not against_day_trend(st, s["signal"])


def daytype_note(st, signal, grp=None) -> str:
    dt = st.day_type
    if not DAYTYPE_ENABLED or DAYTYPE_MODE == "off" or not dt:
        return ""
    if grp and any(x["kind"] == "RANGE BREAKOUT" for x in grp):
        if not dt["trend"]:
            return (f"Day type: {dt['label']} - range breakouts on days like this lost in the test "
                    "(38% won, -Rs 3,623 over 61 trades). Paper trade only.\n")
        side = "AGAINST" if against_day_trend(st, signal) else "WITH"
        return (f"Day type: {dt['label']} - this breakout is {side} it "
                "(WITH the trend 53% won, 43 trades; AGAINST 46%, 24 trades)\n")
    if not dt["trend"]:
        return f"Day type: {dt['label']} (information)\n"
    side = "AGAINST" if against_day_trend(st, signal) else "WITH"
    if grp and any(x["kind"] == "SWING" for x in grp):
        what = "bottom" if signal == CALL else "top"
        return (f"Day type: {dt['label']} - this swing {what} is {side} it "
                + ("(higher quality: " if side == "WITH" else "(lower quality: ")
                + "SWING hit +30 before -30 in 60 min 62% with the day trend, 33% against; 30 vs 40 alerts)\n")
    return (f"Day type: {dt['label']} - this signal is {side} it "
            "(PULLBACK won 73% with the day trend, 56% against; 90 vs 18 alerts)\n")


def daytype_extra(st, signal) -> dict:
    """v9.15: day type / WITH-AGAINST / VIX for the forward-test log (alert_logger extra=)."""
    dt = st.day_type
    vix = _VIX["now"] if _VIX["now"] is not None else _VIX["prev"]
    short = ("" if not dt else "TREND UP" if dt["trend"] > 0 else "TREND DOWN" if dt["trend"] < 0
             else dt["label"].split(" (")[0])
    return {"day_type": short,
            "vs_day_trend": "" if not (dt and dt["trend"]) else ("AGAINST" if against_day_trend(st, signal) else "WITH"),
            "vix": "" if vix is None else f"{vix:.2f}"}


def daytype_eod_line(df) -> str:
    """v9.15: result of today's DAY TREND idea (entry to DAYTREND_EXIT) plus the running tally in daytype_results.csv."""
    try:
        import csv
        path = os.path.join(DAYTYPE_LOG_DIR, "daytype_results.csv")
        if not os.path.exists(path):
            return ""
        rows = list(csv.reader(open(path, encoding="utf-8")))
        if len(rows) < 2:
            return ""
        today = f"{df.index[-1]:%Y-%m-%d}"
        mins = df.index.hour * 60 + df.index.minute
        ex_bar = df[mins <= DAYTREND_EXIT[0] * 60 + DAYTREND_EXIT[1]]
        changed = False
        for r in rows[1:]:
            if r[0] == today and r[10] and not r[12] and len(ex_bar):
                pts = (float(ex_bar["Close"].iloc[-1]) - float(r[10])) * int(float(r[3]))
                r[12] = f"{pts:.1f}"
                changed = True
        if changed:
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows(rows)
        done = [r for r in rows[1:] if r[12]]
        t = next((r for r in rows[1:] if r[0] == today), None)
        if not t:
            return ""
        line = f"DAY TYPE today: {t[2]}, first hour {float(t[4]):+,.0f} pts"
        if t[12]:
            line += f"; DAY TREND idea result {float(t[12]):+,.0f} pts (entry {t[10]} to {DAYTREND_EXIT[0]}:{DAYTREND_EXIT[1]:02d})"
        if done:
            pts = [float(r[12]) for r in done]
            line += f"\nDAY TREND live record: {len(pts)} trades, {sum(p > 0 for p in pts) * 100 // len(pts)}% won, {sum(pts):+,.0f} pts"
        return line
    except Exception as e:
        print(f"  day type end-of-day line failed: {e}")
        return ""


def scan_candle(df, fut):
    """All signals on the latest candle. Returns (list of signal dicts, indicators)."""
    ind = indicators(df, fut)
    out = []
    ind_sig = detect_indication(df, ind)
    if ind_sig:
        out.append({"kind": "INDICATION", **ind_sig})
    sig, _, why, trig = analyze(df, fut)
    if sig != WAIT:
        why = list(why)
        oi = oi_buildup(df, fut) if BREAKOUT_OI_CONFIRM else None
        if oi and oi[1] > 0:             # v9.16: shown when the OI check passed
            why.append(f"Futures open interest {oi[1]:+,.0f} over {OI_WINDOW} candles ({oi[0].lower()}): positions are being added, not closed")
        out.append({"kind": "BREAKOUT", "signal": sig, "key": trig, "why": why})
    ob = detect_opening_break(df)
    if ob:
        out.append({"kind": "OPENING BREAK", **ob})
    sw = detect_swing(df)
    if sw and SWING_TREND_CONFIRM:        # v9.14: trend + futures VWAP must be on the swing's side
        g = ind["vwap_gap"].iloc[-1]
        ok = (not pd.isna(g)) and sw["d"] * (ind["ema21"].iloc[-1] - ind["ema50"].iloc[-1]) > 0 and sw["d"] * g > 0
        if not ok:
            sw = None
    if sw:
        out.append({"kind": "SWING", **sw})
    sr = detect_sr_bounce(df, ind)
    if sr:
        out.append({"kind": "SR BOUNCE", **sr})
    rb = detect_range_breakout(df, ind)
    if rb:
        out.append({"kind": "RANGE BREAKOUT", **rb})
    pdb_ = detect_prev_day_break(df, ind)
    if pdb_:
        out.append({"kind": "PREV DAY BREAK", **pdb_})
    nr = detect_nr_breakout(df, ind)
    if nr:
        out.append({"kind": "NR BREAKOUT", **nr})
    tpb = detect_trend_pullback(df, ind)
    if tpb:
        out.append({"kind": "TREND PULLBACK", **tpb})
    vp = detect_volume_price(df, ind)
    if vp:
        out.append({"kind": "VOLUME PRICE", **vp})
    for kind, fn in (("FAKE BREAKOUT", detect_fake), ("PULLBACK", detect_pullback),
                     ("TREND REVERSE", detect_reverse)):
        r = fn(df, ind)
        if r:
            out.append({"kind": kind, **r})
    return out, ind


class State:
    """Per-day memory: cooldowns, de-duplication, the current WAIT note and the open OPENING BREAK idea."""

    def __init__(self):
        self.last_time, self.last_key = {}, {}
        self.watch, self.watch_since, self.last_watch = None, None, None
        self.indication = None
        self.trend_reported = None
        self.prev_close = None
        self.opening_read_done = False
        self.ob = None          # {"d", "entry", "stop", "time"} while an opening break idea is open
        self.swing = None       # same shape, while a swing idea is open (v8)
        self.last_dir, self.last_dir_t = None, None   # v8.3: direction and candle time of the last live alert
        self.combo_last, self.combo_sent_t = None, None   # v8.7
        self.last_vol_alert = None   # v8.6: candle time of the last volume alert
        self.day_type = None         # v9.15: dict set once at DAYTYPE_AT (trend = +1 / -1 / 0)

    def allow(self, kind, key, now) -> bool:
        if key == self.last_key.get(kind):
            return False
        lt = self.last_time.get(kind)
        cool = IND_COOLDOWN_MIN if kind == "INDICATION" else 0 if kind == "SWING" else COOLDOWN_MIN   # swing has its own cooldown
        if lt is not None and (now - lt).total_seconds() < cool * 60:
            return False
        self.last_key[kind], self.last_time[kind] = key, now
        return True


def process_candle(df, fut, now, st: State) -> list:
    """Everything that happens on a new candle. Returns the Telegram messages to send."""
    msgs, conf = [], dict(KINDS)
    sigs, ind = scan_candle(df, fut)
    price, ts, n = df["Close"].iloc[-1], f"{df.index[-1]:%H:%M}", len(df)
    hm = (df.index[-1].hour, df.index[-1].minute)
    # --- OPENING READ: once, as soon as the first 15 minutes are complete
    if SEND_OPENING_READ and not st.opening_read_done and n >= OPENING_RANGE_MIN:
        st.opening_read_done = True
        msgs.append(opening_read_message(df, st.prev_close))
    # --- an open OPENING BREAK idea: stop touched, or exit time reached
    if st.ob:
        o = st.ob
        side = "CALL" if o["d"] > 0 else "PUT"
        touched = (df["Low"].iloc[-1] <= o["stop"]) if o["d"] > 0 else (df["High"].iloc[-1] >= o["stop"])
        if touched:
            msgs.append(f"OPENING BREAK STOP HIT ({ts})\nNifty touched the stop idea {o['stop']:,.1f}. "
                        f"The {side} idea from {o['time']} (entry {o['entry']:,.1f}) is out.\n\nNot financial advice.")
            st.ob = None
        elif hm >= OB_EXIT:
            msgs.append(f"OPENING BREAK EXIT IDEA ({ts})\nNifty {price:,.2f}, {o['d'] * (price - o['entry']):+.0f} pts "
                        f"from the {side} entry {o['entry']:,.1f} at {o['time']}. Exit idea time reached.\n\n"
                        "Not financial advice.")
            st.ob = None
    if SEND_TREND:
        td = trend_direction_held(df, fut)
        if td and td != st.trend_reported:
            st.trend_reported = td
            up = td == CALL
            msgs.append(f"TREND {'UP' if up else 'DOWN'} (held {TREND_HOLD_MIN} min)\n"
                        f"Nifty {price:,.2f} at {ts} IST\n"
                        f"{flow_note(df, fut)}"
                        f"{combo_note(df, ind, td) if COMBO_IN_ALERTS else ''}"
                        f"The weak-trend score has pointed {'up' if up else 'down'} for {TREND_HOLD_MIN} minutes in a row.\n"
                        f"Bias: favour {'CALL' if up else 'PUT'} setups and be careful with the opposite side.\n"
                        f"Context only, not an entry. Choppy days flip it often.\n\nNot financial advice.")
    # --- VOLUME + PRICE combination changed and held (v8.7)
    if COMBO_ALERT:
        keys = [combo_state(df, ind, back=b) for b in range(COMBO_HOLD)]
        k = keys[0]
        t_now = df.index[-1]
        if (k and k[0] + k[1].upper() in COMBO_SEND and all(x == k for x in keys) and k != st.combo_last
                and (st.combo_sent_t is None or (t_now - st.combo_sent_t).total_seconds() >= COMBO_GAP_MIN * 60)
                and n >= VOL_ALERT_MIN_CANDLES):
            st.combo_last, st.combo_sent_t = k, t_now
            name, meaning, bias = COMBOS[k]
            move = float(df["Close"].iloc[-1] - df["Close"].iloc[-1 - COMBO_WINDOW])
            msgs.append(f"VOLUME + PRICE: {name}\n"
                        f"Nifty {price:,.2f} at {ts} IST, {move:+.1f} pts in {COMBO_WINDOW} candles\n"
                        f"{meaning[0].upper() + meaning[1:]}.\n"
                        f"{flow_note(df, fut)}"
                        "Information only, not a CALL/PUT signal. Wait for a signal alert before acting.\n\n"
                        "Not financial advice.")
    # --- VOLUME SPIKE: information only, sent whenever futures volume jumps (v8.6)
    if VOLUME_ALERT and n >= VOL_ALERT_MIN_CANDLES and len(ind) and pd.notna(ind["vol_x"].iloc[-1]) \
            and ind["vol_x"].iloc[-1] >= VOL_ALERT_X:
        t_now = df.index[-1]
        if st.last_vol_alert is None or (t_now - st.last_vol_alert).total_seconds() >= VOL_ALERT_COOLDOWN_MIN * 60:
            st.last_vol_alert = t_now
            vx = float(ind["vol_x"].iloc[-1])
            move = float(df["Close"].iloc[-1] - df["Open"].iloc[-1])
            word = "BUYING (up candle)" if move > 0 else "SELLING (down candle)" if move < 0 else "no direction (flat candle)"
            fv = float(fut["Volume"][fut.index <= t_now].iloc[-1]) if fut is not None and len(fut) else 0.0
            rs = ind["rsi"].iloc[-1]
            extreme = (" RSI is stretched, so this could be exhaustion, not a fresh move."
                       if pd.notna(rs) and (rs <= FLOW_RSI_LOW or rs >= FLOW_RSI_HIGH) else "")
            msgs.append(f"VOLUME SPIKE: {word}\n"
                        f"Nifty {price:,.2f} at {ts} IST, candle {move:+.1f} pts\n"
                        f"Futures volume {fv / 1000:,.0f}k = {vx:.1f}x the 20-candle average\n"
                        f"{flow_note(df, fut)}"
                        f"{combo_note(df, ind) if COMBO_IN_ALERTS else ''}"
                        f"RSI {rs:.0f}.{extreme}\n"
                        "Information only, not a CALL/PUT signal. Wait for a signal alert before acting.\n\n"
                        "Not financial advice.")
    if DAYTYPE_ENABLED and st.day_type is None and hm >= DAYTYPE_AT:      # v9.15: once a day
        try:
            msgs.extend(compute_day_type(df, fut, ind, st))
        except Exception as e:
            print(f"  day type failed: {e}")
    if DAYTYPE_ENABLED and DAYTREND_CHANGE_ALERT and st.day_type:         # v9.15: direction change on a TREND day
        try:
            msgs.extend(daytrend_change(df, ind, st))
        except Exception as e:
            print(f"  day trend change check failed: {e}")
    fired = False
    stale = (now - df.index[-1].to_pydatetime()).total_seconds() / 60 > STALE_MAX_MIN   # v9.0 stale-feed guard
    if stale:
        print(f"  Newest candle {ts} is more than {STALE_MAX_MIN} min old: live alerts held back.")
    send = [s for s in sigs
            if not stale and time_ok(df, s["kind"]) and aligned_ok(df, s["kind"], s["signal"])
            and s["kind"] in LIVE_KINDS and accuracy_ok(df, ind, s, st) and daytype_ok(st, df, s)
            and context_ok(df, fut, ind, s["signal"], float(price)) and oi_ok(df, fut, s, say=True) and sr_ok(df, fut, s, float(price), say=True)
            and st.allow(s["kind"], s["key"], now)]
    groups = {}
    for s in send:
        groups.setdefault(s["signal"], []).append(s)      # same candle + same direction = one alert
    for signal, grp in groups.items():
        fired = True
        if any(s["kind"] != "PREV DAY BREAK" for s in grp):      # the test alert must not block other alerts
            mark_dir(st, df, signal)
        if alert_logger:                      # v9.3: forward-test log, must never stop an alert
            try:
                pro, con = context_votes(df, fut, ind, signal, float(price))
                _x = daytype_extra(st, signal)
                try:
                    alert_logger.log_alert(df.index[-1], now, grp, 1 if signal == CALL else -1, float(price),
                                           ALERT_RISK_PTS, pro, con, extra=_x)
                except TypeError:             # an older alert_logger.py without the v9.15 columns
                    alert_logger.log_alert(df.index[-1], now, grp, 1 if signal == CALL else -1, float(price),
                                           ALERT_RISK_PTS, pro, con)
            except Exception as e:
                print(f"  alert log failed: {e}")
        if paper_trader and PAPER_TRADING and not all(s["kind"] in PAPER_SKIP_KINDS for s in grp) \
                and (not PAPER_ONLY_KINDS or any(s["kind"] in PAPER_ONLY_KINDS for s in grp)):
            try:                              # v9.6: only queued here; the option is opened after the alert is sent
                paper_trader.queue_signal(df.index[-1], 1 if signal == CALL else -1,
                                          " + ".join(s["kind"] for s in grp), now)
            except Exception as e:
                print(f"  paper queue failed: {e}")
        upd = "UPDATE: this confirms the earlier WAIT note.\n" if st.watch else ""
        for s in grp:
            if s["kind"] == "OPENING BREAK":
                st.ob = {"d": s["d"], "entry": s["entry"], "stop": s["stop"], "time": ts}
            if s["kind"] == "SWING":
                if st.swing:      # an open swing idea in the other direction: this signal is its exit idea
                    o = st.swing
                    s["why"].insert(0, f"This flips the open {'CALL' if o['d'] > 0 else 'PUT'} swing idea from {o['time']} "
                                       f"(entry {o['entry']:,.1f}, {o['d'] * (price - o['entry']):+.0f} pts now): exit it.")
                st.swing = {"d": s["d"], "entry": s["entry"], "stop": s["stop"], "time": ts}
        note = ("NOTE: against price vs the day's open (lower odds so far)\n"
                if ALIGN_MODE == "tag" and any(not is_aligned(df, s["kind"], signal) for s in grp) else "")
        if len(grp) == 1:
            s = grp[0]
            head = f"{s['kind']}: {signal}\n{conf[s['kind']]}\n"
            body = "\n".join(s["why"])
        else:
            head = (" + ".join(s["kind"] for s in grp) + f": {signal}\n"
                    + " | ".join(f"{s['kind']}: {conf[s['kind']]}" for s in grp) + "\n")
            body = "\n".join(f"[{s['kind']}] " + " / ".join(x.lstrip("✓•✗ ") for x in s["why"][:3]) for s in grp)
        top = alert_summary(df, fut, ind, signal, grp, price, ts) if ALERT_SUMMARY else ""
        msgs.append(f"{top}{head}{upd}{note}Nifty {price:,.2f} at {ts} IST\n{flow_note(df, fut, signal)}"
                    f"{combo_note(df, ind, signal) if COMBO_IN_ALERTS else ''}{option_note(price, signal)}{expiry_day_note()}{daytype_note(st, signal, grp)}{vix_note()}{body}\n"
                    "\nNot financial advice. Use your own stop-loss.")
    if fired:
        st.watch = None
        return msgs
    if not SEND_WAIT_NOTES:
        return msgs
    if st.watch and (now - st.watch_since).total_seconds() >= WATCH_TIMEOUT_MIN * 60:
        msgs.append(f"UPDATE: no confirmation for the earlier note ({st.watch.rstrip('.')}). Still WAIT / NO TRADE.")
        st.watch = None
    cool = st.last_watch is None or (now - st.last_watch).total_seconds() >= WATCH_COOLDOWN_MIN * 60
    if st.watch is None and cool:
        o = observe(df, ind)
        if o:
            st.watch, st.watch_since, st.last_watch = o[1], now, now
            msgs.append(f"WAIT - observing ({ts})\n{o[1]}\nNo trade yet. Will update.")
    return msgs


def day_signals(df: pd.DataFrame, fut, skipped=None, late=None):
    """Replay the day candle by candle with the same rules as live.
    Returns a list of (time, kind, signal, candle_index). `skipped` collects signals removed by the alignment
    filter, `late` collects signals removed by the v7 time rules (same tuple format)."""
    st, st_skip, st_late, found = State(), State(), State(), []
    for i in range(IND_MIN_CANDLES - 1, len(df)):
        d = df.iloc[: i + 1]
        f = fut[fut.index <= d.index[-1]] if fut is not None else None
        sigs, ind_d = scan_candle(d, f)
        for s in sigs:
            if not time_ok(d, s["kind"]):
                if late is not None and st_late.allow(s["kind"], s["key"], d.index[-1]):
                    late.append((d.index[-1], s["kind"], s["signal"], i))
                continue
            if not aligned_ok(d, s["kind"], s["signal"]):
                if skipped is not None and st_skip.allow(s["kind"], s["key"], d.index[-1]):
                    skipped.append((d.index[-1], s["kind"], s["signal"], i))
                continue
            if not oi_ok(d, f, s):
                continue
            if not accuracy_ok(d, ind_d, s, st):
                continue
            if st.allow(s["kind"], s["key"], d.index[-1]):
                found.append((d.index[-1], s["kind"], s["signal"], i))
                if s["kind"] in LIVE_KINDS and s["kind"] != "PREV DAY BREAK":
                    mark_dir(st, d, s["signal"])
    return found


def outcome_line(d: pd.DataFrame, t, kind, sig, i):
    sign = 1 if sig == CALL else -1
    entry = d["Close"].iloc[i]
    parts, net60 = [], None
    for mins in (30, 60):
        w = d.iloc[i + 1: i + 1 + mins]
        if w.empty:
            parts.append(f"{mins}m n/a")
            continue
        best = max(0.0, (w["High"].max() - entry) if sign > 0 else (entry - w["Low"].min()))
        worst = max(0.0, (entry - w["Low"].min()) if sign > 0 else (w["High"].max() - entry))
        net = sign * (w["Close"].iloc[-1] - entry)
        parts.append(f"{mins}m +{best:.0f}/-{worst:.0f}/{net:+.0f}")
        net60 = net
    return (f"{t:%H:%M} {'CALL' if sign > 0 else 'PUT'} {kind} @{entry:,.1f} | " + " | ".join(parts)), net60


def eod_summary(df: pd.DataFrame, fut) -> str:
    """End-of-day summary: signals by type with times, and how each one did."""
    d = df.between_time("09:15", "15:30")
    skipped, late = [], []
    found = day_signals(d, fut.between_time("09:15", "15:30") if fut is not None else None, skipped, late)
    first, last = d.iloc[0], d.iloc[-1]
    out = [f"SIGNALS TODAY - Nifty {d.index[-1]:%d %b %Y}",
           f"Open {first.Open:,.1f} | High {d['High'].max():,.1f} | Low {d['Low'].min():,.1f} | "
           f"Close {last.Close:,.1f} ({last.Close - first.Open:+,.1f} pts)", ""]
    ev = trend_events(d, fut.between_time("09:15", "15:30") if fut is not None else None)
    out.append("TREND (weak-trend score held %d min): " % TREND_HOLD_MIN
               + (", ".join(f"{x} {t:%H:%M}" for t, x in ev) if ev else "none"))
    out.append("")
    out += flow_eod_lines(d, fut.between_time("09:15", "15:30") if fut is not None else None)
    for kind, conf in KINDS:
        row = []
        for sig, name in ((CALL, "CALL"), (PUT, "PUT")):
            times = [f"{t:%H:%M}" for t, k, s, _ in found if k == kind and s == sig]
            row.append(f"{name} {len(times)}" + (" at " + ", ".join(times) if times else ""))
        out.append(f"{kind}{'' if kind in LIVE_KINDS else ' (not sent)'}: " + " | ".join(row))
    if skipped:
        out.append("Skipped (against price vs the day's open): "
                   + ", ".join(f"{'CALL' if sg == CALL else 'PUT'} {k.title()} {t:%H:%M}" for t, k, sg, _ in skipped[:8]))
    if late:
        out.append(f"Blocked by time rule (no BREAKOUT after {BREAKOUT_LAST[0]}:{BREAKOUT_LAST[1]:02d}, "
                   f"nothing after {NO_NEW_AFTER[0]}:{NO_NEW_AFTER[1]:02d}): "
                   + ", ".join(f"{'CALL' if sg == CALL else 'PUT'} {k.title()} {t:%H:%M}" for t, k, sg, _ in late[:8])
                   + (f" +{len(late) - 8} more" if len(late) > 8 else ""))
    if found:
        out += ["", "How each did, points in the signal's direction (30m / 60m: best/worst/net):"]
        total, nets = 0.0, 0
        against_sum = against_n = with_sum = with_n = 0
        merged, order = {}, []
        for t, kind, sig, i in found:
            if kind in ("OPENING BREAK", "SWING"):
                continue
            key = (t, sig, i)                       # same candle + same direction = one trade
            if key not in merged:
                merged[key] = []
                order.append(key)
            merged[key].append(kind)
        for t, kind, sig, i in found:
            if kind == "OPENING BREAK":
                out.append(opening_break_outcome(d, t, sig, i))   # held to the exit time, so not added to the 60m sum
        sw_lines, sw_total, sw_n = swing_outcomes(d)
        if sw_lines:
            out += sw_lines
            out.append(f"Swing trades (held to the next swing signal or {SWING_EXIT[0]}:{SWING_EXIT[1]:02d}): "
                       f"{sw_total:+.0f} pts over {sw_n} trades. Separate from the 60m sum below.")
        for key in order[:30]:
            t, sig, i = key
            kinds = merged[key]
            line, net60 = outcome_line(d, t, " + ".join(kinds), sig, i)
            live = any(k in LIVE_KINDS for k in kinds)
            tagged = ALIGN_MODE != "off" and any(
                k in ALIGN_KINDS and not is_aligned(d.iloc[: i + 1], k, sig) for k in kinds)
            out.append(line + ("  [against open]" if tagged else "") + ("" if live else "  [not sent]"))
            if net60 is not None and live:
                total, nets = total + net60, nets + 1
                if any(k in ALIGN_KINDS for k in kinds):
                    if tagged:
                        against_sum, against_n = against_sum + net60, against_n + 1
                    else:
                        with_sum, with_n = with_sum + net60, with_n + 1
        out.append(f"Sum of 60m nets (alerts that were sent): {total:+.0f} pts over {nets} trades "
                   "(same-minute, same-direction signals counted once)")
        if ALIGN_MODE != "off" and (against_n or with_n):
            out.append(f"In line with the open: {with_n} signals {with_sum:+.0f} | against the open: {against_n} signals {against_sum:+.0f}")
    out += ["", "Not financial advice."]
    return "\n".join(out)


def market_open() -> bool:
    now = datetime.now(IST)
    return now.weekday() < 5 and (9, 15) <= (now.hour, now.minute) <= (15, 30)


def sync_futures(df, fut, fut_key, retries=3, wait=5):
    """The futures candle for the newest minute can arrive a few seconds after the index candle.
    If it is missing, volume and VWAP are unknown and the detectors would let weak signals through.
    So: retry briefly, and if it is still missing, judge only up to the last candle that BOTH feeds have."""
    if fut is None or not len(fut) or not len(df):
        return df, fut
    for _ in range(retries):
        if fut.index[-1] >= df.index[-1]:
            break
        time.sleep(wait)
        try:
            fut = fetch_candles(fut_key)
        except requests.RequestException:
            break
    if len(fut) and fut.index[-1] < df.index[-1]:
        lag = (df.index[-1] - fut.index[-1]).total_seconds() / 60
        if lag <= 3:
            df = df[df.index <= fut.index[-1]]
    return df, fut


def wait_for_newest_candle(df, fut, fut_key, max_second=45, wait=4):
    """v9.4: the feed often has the candle that just closed a few seconds to a minute late. If the index or futures data
    is still missing that candle, re-fetch every `wait` s, but give up at second `max_second` of the minute so the loop
    stays on its minute (the sleep below wakes at ~:08, and a late finish would skip a whole candle)."""
    while True:
        t = datetime.now(IST)
        expected = t.replace(second=0, microsecond=0) - timedelta(minutes=1)      # the candle that just closed
        if not len(df) or not ((9, 15) <= (expected.hour, expected.minute) <= (15, 29)):
            return df, fut
        have_df = df.index[-1] >= expected
        have_fut = fut is None or not len(fut) or fut.index[-1] >= expected
        if (have_df and have_fut) or t.second >= max_second:
            return df, fut
        time.sleep(wait)
        try:
            if not have_df:
                df = fetch_candles(INDEX_KEY)
            if not have_fut:
                fut = fetch_candles(fut_key)
        except requests.RequestException:
            return df, fut


def main():
    print(f"Scanning {INDEX_KEY} every {REFRESH_SECONDS}s (multi-signal mode, v9.15).\n")
    fut_key, fut_name = None, None
    try:
        fut_key, fut_name = get_future_key()
    except Exception as e:
        print(f"Futures lookup failed ({e}). Running without volume.")
    print(f"Futures contract: {fut_name}")
    summary_only = [k for k, _ in KINDS if k not in LIVE_KINDS]
    relay_run = os.environ.get("RELAY", "").lower() == "yes"
    if relay_run:
        send_telegram("Scanner continuing in a fresh GitHub run (handover done). Alerts carry on as normal.")
    else:
        send_telegram(f"Nifty scanner v9.15 started{' (accuracy mode: fewer, stricter alerts)' if ACCURACY_MODE else ''}. Live alerts: {', '.join(LIVE_KINDS)}"
                      f"{' + WAIT notes' if SEND_WAIT_NOTES else ''}. "
                      + (f"Summary only: {', '.join(summary_only)}. " if summary_only else "")
                      + f"No BREAKOUT after {BREAKOUT_LAST[0]}:{BREAKOUT_LAST[1]:02d}, nothing new after "
                        f"{NO_NEW_AFTER[0]}:{NO_NEW_AFTER[1]:02d}. "
                      + (f"Against-the-open signals are {'tagged' if ALIGN_MODE == 'tag' else 'blocked'}. " if ALIGN_MODE != "off" else "")
                      + (f"Support / resistance line is on (warns within {SR_NEAR_PTS} pts). " if SR_ENABLED else "")
                      + f"No SWING after {SWING_LAST[0]}:{SWING_LAST[1]:02d}; paper trades only for {', '.join(PAPER_ONLY_KINDS) or 'all alerts'}, later alerts are alert-only. "
                      + f"SWING alert: a {SWING_PTS}-pt reversal off a day top or bottom (late by design). "
                      + (f"SR BOUNCE alert: price-action support / resistance zone ({SRB_MIN_TOUCHES}+ touches), EMA + VWAP agree, {SRB_FIRST[0]}:{SRB_FIRST[1]:02d}-{SRB_LAST[0]}:{SRB_LAST[1]:02d}. " if SRB_ENABLED else "")
                      + f"VOLUME PRICE alert: 3-candle move with volume up/down, futures-VWAP and 30-min momentum confirmed, any time of day. "
                      + (f"DAY TYPE at {DAYTYPE_AT[0]}:{DAYTYPE_AT[1]:02d} (first hour > {DAYTYPE_MIN_FH_PTS} pts + futures-VWAP side), "
                         f"alerts are {'blocked against' if DAYTYPE_MODE == 'block' else 'tagged with'} the day trend; DAY TREND alert {'on' if DAYTREND_ALERT else 'off'}; India VIX info {'on' if VIX_ENABLED else 'off'}. " if DAYTYPE_ENABLED else "")
                      + f"Volume source: {fut_name or 'none (volume unverified)'}.")

    last_candle, obs_count, st = None, 0, State()
    st.opening_read_done = relay_run          # a hand-over run must not repeat the 09:30 read
    fetch_vix()                                        # v9.15: India VIX previous close / today
    fetch_prev_levels()                                # v9.13: yesterday's high / low / close for the support / resistance line
    try:
        st.prev_close = fetch_prev_close()
    except Exception as e:
        print(f"Previous close not available ({e}); the opening read will skip the gap.")
    st.trend_reported = os.environ.get("RELAY_TREND") or None   # so the handover does not repeat the TREND message
    started = time.time()
    while True:
        try:
            now = datetime.now(IST)
            if now.weekday() < 5 and (now.hour, now.minute) > (15, 30):
                try:
                    df = fetch_candles(INDEX_KEY)
                    fut = fetch_candles(fut_key) if fut_key else None
                    summary = eod_summary(df, fut)
                    dtl = daytype_eod_line(df) if DAYTYPE_ENABLED else ""      # v9.15
                    if dtl:
                        summary += "\n\n" + dtl
                    drift_warn = None
                    if DRIFT_CHECK:                   # v9.10: live win rate of the VOLUME PRICE alert
                        try:
                            dline, drift_warn = vp_drift_check(df, fut)
                            summary += "\n\n" + dline
                        except Exception as e:
                            print(f"  drift check failed: {e}")
                    if alert_logger:                  # v9.3: fill in today's outcomes, add the forward-test tally
                        try:
                            alert_logger.resolve_day(df)
                            tally = alert_logger.tally()
                            if tally:
                                summary += "\n\n" + tally
                        except Exception as e:
                            print(f"  forward-test summary failed: {e}")
                    if paper_trader and PAPER_TRADING:        # v9.5: replay today's paper trades on the option candles
                        try:
                            paper_trader.resolve_day(fetch_candles, f"{df.index[-1]:%Y-%m-%d}")
                            ptxt = paper_trader.tally()
                            if ptxt:
                                summary += "\n\n" + ptxt
                        except Exception as e:
                            print(f"  paper summary failed: {e}")
                    print(summary)
                    send_telegram(summary)
                    if drift_warn:
                        send_telegram(drift_warn)
                    if paper_trader and PAPER_TRADING:
                        try:
                            send_telegram_file(paper_trader.day_path(f"{df.index[-1]:%Y-%m-%d}"),
                                               f"Paper trades of {df.index[-1]:%Y-%m-%d} (simulated, no real orders)\n\n" + paper_trader.day_summary_text(f"{df.index[-1]:%Y-%m-%d}"))
                        except Exception as e:
                            print(f"  paper CSV to Telegram failed: {e}")
                        try:                          # v9.7: the premium trace of the day's paper trades
                            send_telegram_file(paper_trader.trace_path(f"{df.index[-1]:%Y-%m-%d}"),
                                               f"Premium trace of {df.index[-1]:%Y-%m-%d}: 1-minute option prices of each paper trade")
                        except Exception as e:
                            print(f"  premium trace to Telegram failed: {e}")
                        try:                          # no daily P&L file; the paper WEEKLY summary goes out on the Friday (every week so far) and the MONTHLY summary on the last weekday of the month
                            paths = paper_trader.export_all()
                            if paths:
                                for kind, period, rpath, caption in paper_trader.due_reports(datetime.now(IST).date()):
                                    send_telegram_file(rpath, caption)
                                    paper_trader.mark_report_sent(kind, period)
                        except Exception as e:
                            print(f"  paper summary CSV to Telegram failed: {e}")
                    if alert_logger:                  # v9.3: the day's alerts CSV, with results, to Telegram too
                        try:
                            send_telegram_file(alert_logger.day_path(f"{df.index[-1]:%Y-%m-%d}"),
                                               f"All alerts of {df.index[-1]:%Y-%m-%d} with results")
                        except Exception as e:
                            print(f"  alerts CSV to Telegram failed: {e}")
                except Exception as e:
                    print(f"End-of-day summary failed: {e}")
                    send_telegram("Market closed. Scanner stopped for the day.")
                print("Market closed. Stopping.")
                break
            if MAX_RUN_MIN and (time.time() - started) / 60 >= MAX_RUN_MIN and market_open():
                with open("relay_needed", "w") as fh:        # the workflow starts the next run when it sees this file
                    fh.write(st.trend_reported or "")
                send_telegram("Handing over to a fresh GitHub run now (GitHub stops a job after 6 hours). "
                              "Alerts continue in about a minute.")
                print("Relay hand-over requested. Stopping this run.")
                break
            if not market_open():
                print("Waiting for market open (9:15 IST, Mon-Fri)...")
            else:
                df = fetch_candles(INDEX_KEY)
                if not len(df) and (now.hour, now.minute) >= (9, 35):
                    # 20 minutes after the open and still no candles: a market holiday or no data
                    send_telegram("No Nifty candles today, so the market looks closed (holiday?). "
                                  "Scanner stopping for the day.")
                    print("No candles after 09:35 on a weekday. Stopping (holiday?).")
                    break
                fut = None
                if fut_key:
                    try:
                        fut = fetch_candles(fut_key)
                    except requests.RequestException as e:
                        print(f"  Futures fetch failed: {e}")
                df, fut = wait_for_newest_candle(df, fut, fut_key)
                now = datetime.now(IST)               # v9.4: after the wait, so the log shows the true creation time
                df, fut = sync_futures(df, fut, fut_key, retries=0)   # the wait above replaced its retries; this only trims
                if len(df) and df.index[-1] != last_candle:  # evaluate each candle once
                    last_candle = df.index[-1]
                    obs = observation(df, fut)
                    print(obs.replace("\n", " | "))
                    obs_count += 1
                    if OBSERVE_TELEGRAM_EVERY and obs_count % OBSERVE_TELEGRAM_EVERY == 0:
                        send_telegram(obs, silent=True)
                    if (OPTION_DATA or OPTION_CSV) and len(df):
                        option_snapshot(float(df["Close"].iloc[-1]))   # keeps the option CSV filled every 5 minutes
                    if len(df) >= IND_MIN_CANDLES:
                        for m in process_candle(df, fut, now, st):
                            print(m.replace("\n", " | "))
                            send_telegram(m)
                        if paper_trader and PAPER_TRADING:      # v9.5: open the queued paper trades AFTER the alerts went out
                            try:
                                for pm in paper_trader.open_pending(paper_chain, datetime.now(IST), fetch_candles=fetch_candles):
                                    print(pm.replace("\n", " | "))
                                    send_telegram(pm, silent=True)
                            except Exception as e:
                                print(f"  paper trade failed: {e}")
                    if len(df) >= FULL_CANDLES:
                        _, _, why, _ = analyze(df, fut)
                        for w in why:
                            print(f"    {w}")
        except requests.RequestException as e:
            print(f"Network/API error: {e}")
        time.sleep(max(5, 68 - datetime.now(IST).second))  # wake at ~:08 of the next minute


if __name__ == "__main__":
    main()
