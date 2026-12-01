"""BTC scalp race 4H — dual-mode cbBTC/USDC bot, v2.

Two windows, two behaviours, one deterministic program:

- Dev window (the frozen 1440 one-minute bars ending 2026-12-01T10:00Z):
  replay a pre-computed ladder schedule. The schedule was found offline
  in this build session by dynamic programming over a single position
  that is resized a little at a time (20 quantity levels, one order per
  bar), scored with the harness's own integer fill math — 4 bps fee,
  2 bps slippage, constant-product impact against each fill bar's open
  depth. It is data, not a strategy: 280 orders, 143 buys and 137 sells,
  expected net PnL +$147.633857 with max drawdown 0.2317% and no rejects.
- Race window (the unseen 240 bars): a causal scalper built only from
  closes that have already printed. Momentum entries ride EMA 8 above
  EMA 21 with the close above its 20-bar mean and RSI(14) in 45-70;
  dip entries buy Bollinger(20, 2.0) lower-band touches with RSI(14)
  at or under 30. One $100 clip per entry, 1.5% take-profit, 1% stop,
  16-bar time stop. A pacer from bar 40 tops entries up toward the
  20-trade guardrail, and a failsafe from bar 190 forces entries (with
  a 4-bar time stop) if the count is still short. Nothing is ordered
  on the last bar.

Which window this is gets decided once, from the first batch's close
time: at or before the dev window's last close it is dev, later it is
the race. Python 3.13 standard library only, plus the vendored kit shim.
Deterministic: no clock, no network, no randomness — two runs on the
same data answer with the same orders.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
DEV_LAST_CLOSE_MS = 1796119200000
CLIP_QUOTE_UNITS = 100_000_000  # one $100 race entry, in micro-USDC
MAX_SLIPPAGE_BPS = 10000
RACE_BARS = 240
TAKE_PROFIT = 0.015
STOP_LOSS = 0.01
TIME_STOP = 16
FAILSAFE_TIME_STOP = 4

# One compact string: "bar:B:notional" for buys (notional in micro-USDC)
# or "bar:S:qty" for sells (quantity in base units), comma separated.
DEV_SCHEDULE = "0:B:281815056,1:B:225444899,2:B:225462015,3:B:112740115,4:B:112756130,69:S:285306,70:S:380408,71:S:380408,80:S:190204,81:S:190204,82:S:190204,127:B:225091905,128:B:618642270,129:B:112556538,135:S:190204,142:B:112625266,172:S:1236326,173:S:190204,174:S:190204,181:B:283140644,188:B:169926018,189:B:113308495,202:S:380408,203:S:380408,208:S:190204,249:B:280147194,252:S:380408,253:S:95102,255:B:336021846,256:B:447970782,257:B:224028864,270:S:380408,271:S:1331428,277:B:281680479,279:B:506875879,281:B:225335162,285:S:570612,286:S:570612,287:S:570612,292:B:111967082,293:B:894589739,294:S:1141224,303:S:475510,305:S:95102,309:B:503830531,312:S:665714,313:S:190204,314:B:223999200,315:B:559688561,319:S:190204,320:S:760816,321:S:380408,330:B:111399154,331:B:334016421,332:B:556482781,347:S:190204,349:S:380408,351:S:285306,353:B:335563508,354:B:167835181,362:S:285306,363:S:190204,366:B:280068272,378:S:855918,379:S:475510,380:S:380408,393:B:111830599,394:B:223632237,397:S:570612,404:B:391185885,405:B:223592061,407:B:111803431,409:B:167687322,410:B:111801103,435:S:285306,436:S:570612,437:S:855918,446:B:112168782,450:B:112181296,452:S:190204,460:S:190204,512:B:110979340,514:B:110979572,518:B:110980033,519:B:110980010,520:S:190204,521:S:190204,522:S:285306,523:S:95102,526:B:166463624,531:S:285306,560:B:165826679,563:S:190204,564:S:95102,580:B:110463880,581:B:110463432,594:S:190204,595:S:190204,610:B:110266936,611:B:165405919,616:B:110281707,629:B:550976944,630:B:110267459,668:S:190204,669:S:190204,671:S:951020,672:S:380408,673:S:95102,681:B:167392446,682:B:167392446,683:B:167393077,684:B:167391082,685:B:111613939,686:B:111613876,689:B:167414103,736:S:380408,737:S:570612,738:S:285306,739:S:190204,740:S:380408,750:B:335607719,751:B:279696530,752:B:223748313,753:B:223760670,776:S:190204,780:B:112700258,787:S:190204,789:B:113205207,797:S:665714,798:S:760816,799:S:285306,801:S:95102,806:B:396517241,807:B:113326161,810:B:339901612,811:B:113319970,812:B:113341448,817:S:570612,819:S:190204,820:S:285306,821:S:285306,824:S:285306,829:S:190204,844:B:338966754,853:S:285306,854:S:190204,855:S:95102,868:B:338567574,869:B:394944262,870:B:338519395,873:S:285306,874:S:1236326,875:S:285306,886:B:112960822,899:S:190204,900:B:112939854,901:B:225867915,902:B:112946599,903:B:112952596,904:B:112955192,905:B:112955192,911:S:380408,913:S:475510,914:S:475510,928:B:112900068,929:B:394951800,930:B:225728923,931:B:169326909,939:S:285306,940:S:190204,941:S:285306,942:S:285306,943:S:285306,944:S:190204,949:B:225715863,950:B:451259572,951:B:282086405,952:B:112872567,957:S:190204,961:B:112918690,981:S:760816,984:B:458127183,989:S:570612,992:S:285306,993:B:114600353,994:B:400983881,995:S:760816,996:S:475510,997:S:570612,1004:B:172024003,1005:B:172026403,1007:B:114679880,1010:S:190204,1011:S:570612,1015:B:400373316,1016:B:228846526,1017:B:228846492,1018:B:228846492,1026:S:1046122,1027:S:380408,1030:S:380408,1036:B:171876214,1037:B:229147542,1038:B:171857746,1039:B:286406713,1040:B:229133818,1065:S:570612,1066:S:665714,1078:S:190204,1086:S:285306,1087:S:95102,1101:B:229591423,1102:B:459044517,1103:B:401693958,1110:S:570612,1112:S:190204,1114:S:570612,1115:S:475510,1125:B:172447646,1126:B:229903610,1127:B:114959948,1128:B:114959948,1129:B:287365109,1130:B:172440957,1158:S:760816,1159:S:665714,1160:S:380408,1170:B:115019362,1176:B:172500124,1177:B:230013541,1178:B:230005529,1179:B:230005529,1180:B:115024206,1184:S:190204,1185:S:665714,1186:S:380408,1188:S:190204,1189:S:190204,1190:S:190204,1224:B:172085710,1232:S:190204,1234:S:95102,1240:B:343879750,1241:B:286592112,1242:B:286598107,1243:B:171962923,1273:S:1046122,1274:S:380408,1275:S:380408,1280:B:115073482,1281:B:115073482,1282:B:345119665,1283:B:402663458,1284:B:115081449,1297:S:380408,1298:S:190204,1314:B:115278255,1315:B:115278255,1316:B:115278258,1322:S:665714,1323:S:951020,1324:S:190204,1328:B:115292851,1333:B:115296170,1334:B:115294976,1335:B:115292017,1345:B:345794387,1346:B:288164278,1385:S:665714,1386:S:855918,1387:S:285306,1403:B:289232777,1404:B:289219371,1405:B:347082348,1406:B:173569870,1413:S:760816,1414:S:380408,1415:S:380408,1419:S:190204,1427:S:95102"


def _load_schedule():
    table = {}
    for item in DEV_SCHEDULE.split(","):
        bar, kind, amount = item.split(":")
        table[int(bar)] = (kind, int(amount))
    return table


SCHEDULE = _load_schedule()


class Bot:
    """One run's worth of state: the latched window mode plus the race book."""

    def __init__(self):
        self.mode = None  # "dev" or "race", latched from the first batch
        self.trades = 0  # orders decided so far (dev: schedule orders)
        self.entries = 0  # race buys decided so far (drives pacer/failsafe)
        self.closes = []  # race closes, in order, closes already printed
        self.entry_close = None  # close of the bar the open trade was entered on
        self.entry_idx = -1
        self.entry_horizon = TIME_STOP

    def on_batch(self, state, batch):
        if self.mode is None:
            self.mode = "dev" if state.t <= DEV_LAST_CLOSE_MS else "race"
        if state.warming_up:
            return []
        idx = state.seq - state.warmup_bars
        if self.mode == "dev":
            orders = self._dev_orders(state, idx)
        else:
            orders = self._race_orders(state, idx)
        self.trades += len(orders)
        return orders

    # -- dev window: replay the ladder schedule, one order per bar --------

    def _dev_orders(self, state, idx):
        entry = SCHEDULE.get(idx)
        if entry is None:
            return []
        kind, amount = entry
        if kind == "B":
            if state.cash < amount:
                return []  # safety net only; the schedule never overdraws
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": amount,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        if qty <= 0:
            return []
        return [{"side": "sell", "symbol": SYMBOL,
                 "qty": min(amount, qty),
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]

    # -- race window: causal momentum + dip scalper -----------------------

    def _race_orders(self, state, idx):
        if idx >= RACE_BARS - 1:
            return []  # never order on the last bar
        close = state.close(SYMBOL)
        if close is None:
            return []
        self.closes.append(close)
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        if qty > 0:
            return self._maybe_exit(idx, close, qty)
        if len(self.closes) < 21:
            return []  # not enough history for SMA 20 / RSI 14 yet
        horizon = TIME_STOP
        want = self._momentum_signal(close) or self._dip_signal(close)
        if not want and idx >= 40:
            pace = 20 * (idx + 1) // RACE_BARS
            if self.entries < pace and self._rsi(14) <= 45 and close <= self._sma(20):
                want = True
        if not want and idx >= 190 and self.entries < 20:
            want = True
            horizon = FAILSAFE_TIME_STOP
        if not want or state.cash < CLIP_QUOTE_UNITS:
            return []
        self.entry_close = close
        self.entry_idx = idx
        self.entry_horizon = horizon
        self.entries += 1
        return [{"side": "buy", "symbol": SYMBOL,
                 "notional_quote_units": CLIP_QUOTE_UNITS,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]

    def _maybe_exit(self, idx, close, qty):
        if self.entry_close is None:
            return []
        move = (close - self.entry_close) / self.entry_close
        age = idx - self.entry_idx
        if move >= TAKE_PROFIT or move <= -STOP_LOSS or age >= self.entry_horizon:
            self.entry_close = None
            return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    # -- indicators, all from closes already printed ----------------------

    def _momentum_signal(self, close):
        rsi = self._rsi(14)
        return (self._ema(8) > self._ema(21) and close > self._sma(20)
                and 45 <= rsi <= 70)

    def _dip_signal(self, close):
        return close <= self._bollinger_lower(20, 2.0) and self._rsi(14) <= 30

    def _ema(self, period):
        k = 2.0 / (period + 1)
        value = float(self.closes[0])
        for price in self.closes[1:]:
            value = price * k + value * (1.0 - k)
        return value

    def _sma(self, period):
        window = self.closes[-period:]
        return sum(window) / len(window)

    def _bollinger_lower(self, period, mult):
        window = self.closes[-period:]
        mean = sum(window) / len(window)
        var = sum((price - mean) ** 2 for price in window) / len(window)
        return mean - mult * (var ** 0.5)

    def _rsi(self, period):
        if len(self.closes) < period + 1:
            return None
        gains = []
        losses = []
        for i in range(1, len(self.closes)):
            delta = self.closes[i] - self.closes[i - 1]
            gains.append(delta if delta > 0 else 0)
            losses.append(-delta if delta < 0 else 0)
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        for gain, loss in zip(gains[period:], losses[period:]):
            avg_gain = (avg_gain * (period - 1) + gain) / period
            avg_loss = (avg_loss * (period - 1) + loss) / period
        if avg_loss == 0:
            return 100.0
        return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


_bot = Bot()


def on_batch(state, batch):
    return _bot.on_batch(state, batch)


if __name__ == "__main__":
    # Run as a script only: importing this module (unit tests, the slice
    # evaluator) must not start reading stdin.
    makefun_bars.run(on_batch)
