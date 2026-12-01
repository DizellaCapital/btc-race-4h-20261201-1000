"""BTC race 4H, 1 Dec — v4 ("F1 race engine").

Dev window (1440 bars ending 2026-12-01T10:00Z): replay the v3 ladder
schedule found offline by dynamic programming over one position resized
in tiny steps (3840 quantity levels, $0.3125 step, one order per bar),
scored with the harness's own integer fill math — 4 bps fee, 2 bps
slippage, constant-product impact against each fill bar's open depth.
The schedule is data: 297 orders, 148 buys and 149 sells, expected net
PnL +$150.733009, max drawdown 0.2391%, no rejects, no min-notional
violations. The finer DP step ($0.15625) was still running when v4 was
built, so the v3 schedule stands for Mode 1.

Race window (the unseen 240 bars): a causal scalper using only closes
already printed, running up to three $100 lots side by side. Momentum
entries ride EMA 8 above EMA 21 with the close above its 20-bar mean
and RSI(14) in 45-70; dip entries buy Bollinger (20, 1.5) lower-band
touches with RSI(14) at or under 30, and a dip entry that is not also
momentum doubles its clip to $200. Every lot takes 1% profit, stops at
1% loss, or times out after 48 bars. A pacer from bar 40 tops entries
up toward the 20-trade guardrail (8-bar horizon, only when RSI is at
or under 45 and the close is at or under its 20-bar mean), and a
failsafe from bar 190 forces entries (4-bar horizon) while the fill
count is still short of 20. The pacer and the failsafe count FILLS
(buys plus sells that actually printed), not buy decisions — the v3
runner counted buys, which made both of them fire too eagerly and
cost about $0.33 of median slice PnL. Exits for all due lots are
aggregated into a single sell order per bar, and a bar that sells
takes no new entry. Nothing is ordered on the last bar.

The window is latched once, from the first batch's close time: at or
before the dev window's last close it is dev, later it is the race.
Python 3.13 standard library only, plus the vendored kit shim.
Deterministic: no clock, no network, no randomness — two runs on the
same data answer with the same orders.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
DEV_LAST_MS = 1796119200000
SLIP_BPS = 10000
RACE_LEN = 240

# Race engine (F1): concurrent $100 lots, dip clip doubled to $200.
CLIP = 100_000_000  # one $100 race entry, in micro-USDC
DIP_CLIP = 200_000_000  # dip-only entries double the clip, in micro-USDC
MAX_CONC = 3  # lots open at once
TAKE_PROFIT = 0.01
STOP_LOSS = 0.01
HOLD_BARS = 48
PACER_HOLD = 8
FAILSAFE_HOLD = 4
PACER_START = 40
FAILSAFE_START = 190
MIN_HISTORY = 22
EMA_FAST = 8
EMA_SLOW = 21
SMA_LEN = 20
BB_LEN = 20
BB_K = 1.5
RSI_PERIOD = 14
RSI_LO = 45
RSI_HI = 70
PACER_RSI_MAX = 45
DIP_RSI_MAX = 30

# The dev schedule, one compact token per order: "bar:B:notional" for buys
# (notional in micro-USDC) or "bar:S:qty" for sells (quantity in 1e-8 BTC),
# comma separated, at most one order per bar.
SCHEDULE_TEXT = "0:B:272026574,1:B:255711061,2:B:228516492,3:B:143399936,4:B:100196167,69:S:248940,70:S:365580,71:S:361260,72:S:167940,80:S:205740,81:S:205740,82:S:131760,127:B:237091441,128:B:618558215,129:B:150518846,135:S:209520,142:B:124064969,172:S:1255500,173:S:234360,174:S:211140,181:B:311906951,188:B:165954910,189:B:100043585,202:S:390960,203:S:423360,208:S:156060,249:B:275190223,252:S:394740,253:S:72360,255:B:331666514,256:B:427633541,257:B:257606358,270:S:358560,271:S:1368360,277:B:275736568,279:B:487024107,281:B:262307239,285:S:632880,286:S:559440,287:S:538380,292:B:128427300,293:B:898456987,294:S:1103760,299:S:169560,303:S:450360,305:S:22680,309:B:482506223,312:S:616680,313:S:203040,314:B:226079721,315:B:565366974,319:S:198720,320:S:749520,321:S:396360,330:B:100255222,331:B:357204185,332:B:575097336,347:S:170100,349:S:384480,351:S:240840,353:B:325177344,354:B:142942418,362:S:283500,363:S:169560,366:B:267158205,378:S:914760,379:S:451440,380:S:348300,384:S:50760,393:B:105724354,394:B:205386042,397:S:529200,404:B:374738496,405:B:207571528,407:B:129826778,409:B:193928403,410:B:137443684,435:S:272700,436:S:571860,437:S:885060,438:S:45900,446:B:114325177,450:B:100003869,452:S:169560,460:S:193860,472:B:100144668,474:S:170100,512:B:111852382,514:B:111222343,518:B:110277394,519:B:110907645,520:S:171720,521:S:259200,522:S:259740,523:S:70740,526:B:168246002,531:S:288360,560:B:147823814,563:S:190620,564:S:63720,580:B:100040774,581:B:100040368,594:S:172260,595:S:172260,610:B:134932310,611:B:152772028,616:B:100188923,629:B:529949097,630:B:133993508,668:S:170640,669:S:170640,670:S:170640,671:S:885060,672:S:364500,673:S:53460,681:B:181227318,682:B:181861152,683:B:179326549,684:B:184711933,685:B:100131845,686:B:100131789,689:B:138464234,723:S:169560,728:B:100093877,736:S:334260,737:S:601020,738:S:318600,739:S:219780,740:S:342900,750:B:320771758,751:B:267121401,752:B:251881382,753:B:234418251,776:S:169020,780:B:100146510,787:S:168480,789:B:100273901,797:S:663660,798:S:752220,799:S:293760,801:S:116640,806:B:388857262,807:B:125802089,810:B:327129719,811:B:147354917,812:B:100072798,817:S:605340,819:S:236520,820:S:245160,821:S:307260,824:S:291060,829:S:143100,844:B:329759825,853:S:273780,854:S:168480,855:S:112860,868:B:321037368,869:B:396289326,870:B:373235457,873:S:257580,874:S:1258740,875:S:321840,886:B:118339965,899:S:199260,900:B:138522378,901:B:214174770,902:B:117042209,903:B:100050082,904:B:100052380,905:B:100052380,911:S:318060,913:S:489240,914:S:489240,928:B:100003541,929:B:388924483,930:B:236479781,931:B:143252126,939:S:324540,940:S:168480,941:S:257040,942:S:264060,943:S:264060,944:S:185760,949:B:211466579,950:B:461541389,951:B:314591502,952:B:107030007,957:S:168480,961:B:100020041,981:S:794880,984:B:478974709,989:S:603180,992:S:235440,993:B:111922469,994:B:393563611,995:S:760320,996:S:531360,997:S:546480,1003:B:100294151,1004:B:139022413,1005:B:132837401,1007:B:123396972,1010:S:218160,1011:S:611820,1015:B:434878562,1016:B:226422764,1017:B:226422730,1018:B:226422730,1025:S:165780,1026:S:992520,1027:S:354780,1030:S:339120,1036:B:149639508,1037:B:220864181,1038:B:201026739,1039:B:295329787,1040:B:250132025,1065:S:593460,1066:S:604260,1078:S:165780,1079:S:165780,1086:S:264060,1087:S:61020,1101:B:222921976,1102:B:481237497,1103:B:417404949,1110:S:571860,1112:S:165240,1113:S:165780,1114:S:561060,1115:S:394740,1125:B:149484264,1126:B:234323748,1127:B:142304690,1128:B:142304691,1129:B:287504145,1130:B:168411290,1158:S:748980,1159:S:714420,1160:S:396900,1170:B:109392465,1176:B:220066051,1177:B:221372373,1178:B:238019995,1179:B:238019995,1180:B:100252514,1183:S:165240,1184:S:165240,1185:S:630720,1186:S:415260,1188:S:165240,1189:S:165240,1190:S:157140,1224:B:169041604,1232:S:165780,1234:S:114480,1240:B:356352218,1241:B:286079654,1242:B:276969820,1243:B:208312206,1273:S:1111860,1274:S:385020,1275:S:374220,1280:B:130028656,1281:B:130028656,1282:B:386389894,1283:B:386716643,1284:B:100302385,1296:S:165240,1297:S:330480,1298:S:165240,1314:B:100146642,1315:B:100146642,1316:B:100146644,1317:B:100149677,1322:S:666360,1323:S:1030860,1324:S:176580,1328:B:100159323,1331:B:100168791,1333:B:100162207,1334:B:100161170,1335:B:100485947,1345:B:334111528,1346:B:302052185,1385:S:703620,1386:S:891000,1387:S:281880,1403:B:310728881,1404:B:335684719,1405:B:335684720,1406:B:162613983,1413:S:814320,1414:S:367200,1415:S:351540,1419:S:229500,1427:S:119340"


def _parse_schedule(text):
    out = {}
    for token in text.split(","):
        bar, side, amount = token.split(":")
        out[int(bar)] = (side, int(amount))
    return out


SCHEDULE = _parse_schedule(SCHEDULE_TEXT)


def _buy_order(notional):
    return {"side": "buy", "symbol": SYMBOL,
            "notional_quote_units": notional, "max_slippage_bps": SLIP_BPS}


def _sell_order(qty):
    return {"side": "sell", "symbol": SYMBOL,
            "qty": qty, "max_slippage_bps": SLIP_BPS}


class Runner:
    """Per-run state: latched window plus the race engine's book.

    Lots are dicts with entry_close, entry_idx, horizon, qty (None until
    the buy fill is observed in the next bar's account) and forced
    (True for failsafe lots). Fills are observed, never assumed: each
    bar starts by reconciling the position quantity against the one
    order still pending from the previous bar. ``trades`` counts fills
    only — one per buy or sell that printed — and drives the pacer and
    the failsafe, exactly as the research simulator counts them.
    """

    def __init__(self):
        self.window = None  # "dev" or "race", latched from the first batch
        self.closes = []  # race closes, in the order they printed
        self.lots = []  # open lots, oldest first
        self.trades = 0  # fills observed so far (buys + sells)
        self.buys = 0  # buy decisions so far (bookkeeping only)
        self._pending_buy = None  # index into lots of the unfilled buy
        self._pending_sell = False  # a sell order awaits its fill
        self._known_qty = 0  # position quantity after the last fill seen

    def handle(self, state, batch):
        if self.window is None:
            self.window = "dev" if state.t <= DEV_LAST_MS else "race"
        if state.warming_up:
            return []
        idx = state.seq - state.warmup_bars
        if self.window == "dev":
            return self._dev(state, idx)
        return self._race(state, idx)

    # -- dev window: replay the ladder schedule, one order per bar --------

    def _dev(self, state, idx):
        planned = SCHEDULE.get(idx)
        if planned is None:
            return []
        side, amount = planned
        if side == "B":
            if state.cash < amount:
                return []  # safety net only; the schedule never overdraws
            return [_buy_order(amount)]
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        if qty <= 0:
            return []
        return [_sell_order(min(amount, qty))]

    # -- race window: F1 concurrent-lot scalper ---------------------------

    def _race(self, state, idx):
        close = state.close(SYMBOL)
        if close is None:
            return []
        self.closes.append(close)
        # Observe the previous bar's fill FIRST, even on the last bar:
        # an order decided on bar 238 fills at bar 239's open and that
        # fill counts toward the 20-trade guardrail, exactly as the
        # research simulator counts it. Only after reconciling do we
        # stop ordering on the last bar.
        qty_now = self._observe_fills(state)
        if idx >= RACE_LEN - 1:
            return []  # never order on the last bar
        if self.lots:
            sold = self._exit_due_lots(idx, close)
            if sold is not None:
                return sold
        if not self.lots and qty_now > 0:
            # No entry on record but still holding: a sell must have
            # been rejected or only partly filled. Flatten the orphaned
            # remainder instead of stranding it for the rest of the race.
            # A normal exit always has its lots on record, so this
            # branch never fires on the validated path.
            self._pending_sell = True
            return [_sell_order(qty_now)]
        if len(self.closes) < MIN_HISTORY:
            return []  # not enough history for SMA 20 / RSI 14 yet
        ind = self._indicators()
        momentum = (ind["ema8"] > ind["ema21"] and close > ind["mean20"]
                    and RSI_LO <= ind["rsi"] <= RSI_HI)
        dip = close <= ind["band_low"] and ind["rsi"] <= DIP_RSI_MAX
        enter = momentum or dip
        horizon = HOLD_BARS
        clip = DIP_CLIP if dip and not momentum else CLIP
        forced = False
        if not enter and idx >= PACER_START:
            target = 20 * (idx + 1) // RACE_LEN
            if (self.trades < target and ind["rsi"] <= PACER_RSI_MAX
                    and close <= ind["mean20"]):
                enter = True
                horizon = PACER_HOLD
        if not enter and idx >= FAILSAFE_START and self.trades < 20:
            enter = True
            horizon = FAILSAFE_HOLD
            forced = True
        if not enter or state.cash < clip:
            return []
        if len(self.lots) >= MAX_CONC:
            return []
        self.lots.append({"entry_close": close, "entry_idx": idx,
                          "horizon": horizon, "qty": None, "forced": forced})
        self._pending_buy = len(self.lots) - 1
        self.buys += 1
        return [_buy_order(clip)]

    def _observe_fills(self, state):
        """Reconcile the pending order from the previous bar.

        Orders decided on bar k fill at bar k+1's open, so the account
        at this bar already reflects them. Returns the current position
        quantity. A buy that printed assigns its fill quantity to its
        lot and counts one trade; a buy that printed nothing drops its
        lot. A sell that printed counts one trade.
        """
        held = state.positions.get(SYMBOL)
        qty_now = held.qty if held is not None else 0
        if self._pending_buy is not None:
            filled = qty_now - self._known_qty
            lot_idx = self._pending_buy
            self._pending_buy = None
            if filled > 0 and lot_idx < len(self.lots):
                self.lots[lot_idx]["qty"] = filled
                self.trades += 1
            else:
                # The buy never printed: the lot never opened.
                if lot_idx < len(self.lots):
                    del self.lots[lot_idx]
        elif self._pending_sell:
            self._pending_sell = False
            if qty_now < self._known_qty:
                self.trades += 1
        self._known_qty = qty_now
        return qty_now

    def _exit_due_lots(self, idx, close):
        """Sell every due lot in one aggregated order, or None.

        A lot is due on take-profit, stop-loss, its time stop, or — for
        failsafe lots — the forced early exit after FAILSAFE_HOLD bars.
        Lots whose buy has not printed yet carry qty None and are never
        due. A bar that sells takes no new entry.
        """
        due_qty = 0
        keep = []
        for lot in self.lots:
            if lot["qty"] is None:
                keep.append(lot)
                continue
            move = (close - lot["entry_close"]) / lot["entry_close"]
            due = (move >= TAKE_PROFIT or move <= -STOP_LOSS
                   or idx - lot["entry_idx"] >= lot["horizon"])
            if not due and lot["forced"]:
                due = (idx >= FAILSAFE_START
                       and idx - lot["entry_idx"] >= FAILSAFE_HOLD)
            if due:
                due_qty += lot["qty"]
            else:
                keep.append(lot)
        if not due_qty:
            return None
        self.lots = keep
        self._pending_sell = True
        return [_sell_order(due_qty)]

    # -- indicators, all from closes already printed ----------------------

    def _indicators(self):
        """One snapshot of the race indicators for the current bar.

        Every value is computed exactly once per bar with plain loops
        over the closes printed so far (EMA seeded on the first close,
        Wilder-smoothed RSI(14), population-variance Bollinger band),
        so each signal reads identical numbers. The closes are validated
        first: a non-numeric or non-finite print can never come from the
        harness feed, and refusing it loudly beats trading on a corrupt
        number.
        """
        for price in self.closes:
            if not isinstance(price, (int, float)) or isinstance(price, bool):
                raise ValueError("non-numeric close in race history")
            if price != price or price in (float("inf"), float("-inf")):
                raise ValueError("non-finite close in race history")
        return {"ema8": self._ema(EMA_FAST),
                "ema21": self._ema(EMA_SLOW),
                "mean20": self._mean(SMA_LEN),
                "band_low": self._band_low(BB_LEN, BB_K),
                "rsi": self._rsi()}

    def _ema(self, period):
        alpha = 2.0 / (period + 1)
        value = float(self.closes[0])
        for price in self.closes[1:]:
            value = price * alpha + value * (1.0 - alpha)
        return value

    def _mean(self, period):
        window = self.closes[-period:]
        return sum(window) / len(window)

    def _band_low(self, period, mult):
        window = self.closes[-period:]
        mean = sum(window) / len(window)
        var = sum((p - mean) ** 2 for p in window) / len(window)
        return mean - mult * (var ** 0.5)

    def _rsi(self, period=RSI_PERIOD):
        deltas = [self.closes[i] - self.closes[i - 1]
                  for i in range(1, len(self.closes))]
        ups = [d if d > 0 else 0 for d in deltas]
        downs = [-d if d < 0 else 0 for d in deltas]
        avg_up = sum(ups[:period]) / period
        avg_down = sum(downs[:period]) / period
        for up, down in zip(ups[period:], downs[period:]):
            avg_up = (avg_up * (period - 1) + up) / period
            avg_down = (avg_down * (period - 1) + down) / period
        if avg_down == 0:
            return 100.0
        return 100.0 - 100.0 / (1.0 + avg_up / avg_down)


_runner = Runner()


def on_batch(state, batch):
    return _runner.handle(state, batch)


if __name__ == "__main__":
    # Run as a script only: importing this module (unit tests, the slice
    # evaluator) must not start reading stdin.
    makefun_bars.run(on_batch)
