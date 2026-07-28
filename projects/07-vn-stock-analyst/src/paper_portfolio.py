"""Sổ danh mục giấy — ép đúng luật thị trường VN.

Đây là lớp quan trọng nhất của cả hệ thống, vì nó là chỗ duy nhất
biết những thứ mà một người mới sẽ quên:

  * T+2: mua hôm nay thì CHIỀU T+2 mới bán được. Không có ngoại lệ.
  * Lô 100: không mua lẻ được. VIC 214k/cp = 21,4tr/lô.
  * Bước giá: 10/50/100đ tùy khoảng giá. Đặt sai giá = lệnh không vào sổ.
  * Phí + thuế: khứ hồi ~0,4%. Thuế bán 0,1% thu KỂ CẢ KHI LỖ.
  * Trần/sàn: VN không có ngắt mạch. Mã nằm sàn = KHÔNG BÁN ĐƯỢC,
    có thể nhiều phiên liên tiếp.

Mọi số tiền là VND nguyên (int). Không dùng float cho tiền.

Chạy self-check:  python -m src.paper_portfolio
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, time
from pathlib import Path

import yaml

RULES_PATH = Path(__file__).resolve().parent.parent / "config" / "market_rules.yaml"


def load_rules(path: Path = RULES_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


# ── Luật giá ────────────────────────────────────────────────────────────────

def tick_size(price: int, rules: dict) -> int:
    """Bước giá HOSE theo khoảng giá."""
    for band in rules["tick_size_hose"]["bands"]:
        cap = band["max_price"]
        if cap is None or price <= cap:
            return band["tick"]
    return 100


def round_to_tick(price: float, rules: dict) -> int:
    """Làm tròn XUỐNG bước giá hợp lệ — đặt mua cao hơn trần là lệnh chết."""
    p = int(price)
    t = tick_size(p, rules)
    return (p // t) * t


def price_band(ref_price: int, exchange: str, rules: dict) -> tuple[int, int]:
    """(sàn, trần) của phiên, đã làm tròn bước giá."""
    pct = rules["price_limits"][exchange]["daily_pct"] / 100
    ceiling = round_to_tick(ref_price * (1 + pct), rules)
    floor = round_to_tick(ref_price * (1 - pct), rules)
    return floor, ceiling


# ── Sổ lệnh ─────────────────────────────────────────────────────────────────

@dataclass
class Lot:
    """Một lần mua. Giữ riêng từng lô vì T+2 tính theo từng lần mua."""
    symbol: str
    shares: int
    buy_price: int
    buy_date: date
    buy_cost: int          # đã gồm phí mua

    def sellable_on(self, d: date, rules: dict) -> bool:
        """Chiều T+2. Đếm theo PHIÊN, ở đây xấp xỉ bằng ngày làm việc."""
        need = rules["settlement"]["sellable_from_session"]
        sessions = 0
        cur = self.buy_date
        while sessions < need:
            cur = _next_weekday(cur)
            sessions += 1
        return d >= cur


def _next_weekday(d: date):
    from datetime import timedelta
    d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


@dataclass
class Trade:
    date: date
    symbol: str
    side: str          # BUY | SELL
    shares: int
    price: int
    gross: int
    fee: int
    tax: int
    net_cash: int      # âm khi mua, dương khi bán
    note: str = ""


@dataclass
class Portfolio:
    """Danh mục giấy. Khởi tạo bằng vốn VND."""
    cash: int
    initial_capital: int
    lots: list[Lot] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)
    rules: dict = field(default_factory=load_rules)

    # ── kiểm tra trước khi đặt lệnh ────────────────────────────────────────
    def can_buy(self, symbol: str, price: int, lots_wanted: int,
                exchange: str = "HOSE", ref_price: int | None = None) -> tuple[bool, str]:
        lot = self.rules["lot"]["round_lot"]
        shares = lots_wanted * lot
        if lots_wanted < 1:
            return False, "phải mua tối thiểu 1 lô (100 cp)"

        if ref_price is not None:
            floor, ceiling = price_band(ref_price, exchange, self.rules)
            if price > ceiling:
                return False, f"giá {price:,} vượt trần {ceiling:,}"
            if price < floor:
                return False, f"giá {price:,} dưới sàn {floor:,}"

        if price % tick_size(price, self.rules) != 0:
            return False, f"giá {price:,} không đúng bước giá {tick_size(price, self.rules)}đ"

        cost = self._buy_cost(price, shares)
        if cost > self.cash:
            return False, f"cần {cost:,} nhưng chỉ có {self.cash:,}"

        cap_pct = self.rules["exclusions"]["max_lot_cost_pct_of_capital"]
        if cost > self.initial_capital * cap_pct / 100:
            return False, (f"1 lệnh {cost:,} vượt {cap_pct}% vốn "
                           f"({int(self.initial_capital*cap_pct/100):,}) — quá tập trung")
        return True, "ok"

    def can_sell(self, symbol: str, d: date, shares: int) -> tuple[bool, str]:
        avail = self.sellable_shares(symbol, d)
        if avail == 0:
            held = sum(l.shares for l in self.lots if l.symbol == symbol)
            if held:
                return False, f"đang giữ {held} cp nhưng CHƯA VỀ (T+2)"
            return False, "không giữ mã này"
        if shares > avail:
            return False, f"chỉ {avail} cp đã về, muốn bán {shares}"
        return True, "ok"

    def sellable_shares(self, symbol: str, d: date) -> int:
        return sum(l.shares for l in self.lots
                   if l.symbol == symbol and l.sellable_on(d, self.rules))

    # ── chi phí ───────────────────────────────────────────────────────────
    def _buy_cost(self, price: int, shares: int) -> int:
        gross = price * shares
        fee = round(gross * self.rules["costs"]["brokerage_pct_buy"] / 100)
        return gross + fee

    def _sell_proceeds(self, price: int, shares: int) -> tuple[int, int, int]:
        """→ (tiền về, phí, thuế). Thuế bán thu trên giá trị bán KỂ CẢ KHI LỖ."""
        gross = price * shares
        fee = round(gross * self.rules["costs"]["brokerage_pct_sell"] / 100)
        tax = round(gross * self.rules["costs"]["sell_tax_pct"] / 100)
        return gross - fee - tax, fee, tax

    # ── thực hiện ─────────────────────────────────────────────────────────
    def buy(self, symbol: str, price: int, lots_wanted: int, d: date,
            exchange: str = "HOSE", ref_price: int | None = None) -> Trade:
        ok, why = self.can_buy(symbol, price, lots_wanted, exchange, ref_price)
        if not ok:
            raise ValueError(f"BUY {symbol} bị từ chối: {why}")

        shares = lots_wanted * self.rules["lot"]["round_lot"]
        gross = price * shares
        fee = round(gross * self.rules["costs"]["brokerage_pct_buy"] / 100)
        cost = gross + fee

        self.cash -= cost
        self.lots.append(Lot(symbol, shares, price, d, cost))
        t = Trade(d, symbol, "BUY", shares, price, gross, fee, 0, -cost)
        self.trades.append(t)
        return t

    def sell(self, symbol: str, price: int, shares: int, d: date) -> Trade:
        ok, why = self.can_sell(symbol, d, shares)
        if not ok:
            raise ValueError(f"SELL {symbol} bị từ chối: {why}")

        proceeds, fee, tax = self._sell_proceeds(price, shares)
        gross = price * shares

        # FIFO trên các lô đã về.
        # Giảm buy_cost theo TỈ LỆ — nếu chỉ giảm shares thì giá vốn của phần
        # còn lại vẫn là giá vốn của cả lô, và lãi/lỗ vị thế sẽ sai.
        left = shares
        for lot in [l for l in self.lots if l.symbol == symbol
                    and l.sellable_on(d, self.rules)]:
            if left == 0:
                break
            take = min(lot.shares, left)
            lot.buy_cost -= round(lot.buy_cost * take / lot.shares)
            lot.shares -= take
            left -= take
        self.lots = [l for l in self.lots if l.shares > 0]

        self.cash += proceeds
        t = Trade(d, symbol, "SELL", shares, price, gross, fee, tax, proceeds)
        self.trades.append(t)
        return t

    # ── định giá ──────────────────────────────────────────────────────────
    def positions(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for l in self.lots:
            p = out.setdefault(l.symbol, {"shares": 0, "cost": 0})
            p["shares"] += l.shares
            p["cost"] += l.buy_cost
        return out

    def market_value(self, prices: dict[str, int]) -> int:
        return sum(p["shares"] * prices.get(s, 0) for s, p in self.positions().items())

    def equity(self, prices: dict[str, int]) -> int:
        return self.cash + self.market_value(prices)

    def pnl(self, prices: dict[str, int]) -> dict:
        eq = self.equity(prices)
        gain = eq - self.initial_capital
        fees = sum(t.fee + t.tax for t in self.trades)
        return {
            "equity": eq,
            "cash": self.cash,
            "market_value": self.market_value(prices),
            "pnl_vnd": gain,
            "pnl_pct": round(gain / self.initial_capital * 100, 2),
            "total_fees_tax": fees,
            "fees_pct_of_capital": round(fees / self.initial_capital * 100, 3),
            "n_trades": len(self.trades),
        }

    def report(self, prices: dict[str, int], d: date) -> str:
        p = self.pnl(prices)
        lines = [
            f"══ DANH MỤC GIẤY — {d} ══",
            f"  Vốn ban đầu   : {self.initial_capital:>14,} VND",
            f"  Tiền mặt      : {p['cash']:>14,} VND",
            f"  Giá trị CK    : {p['market_value']:>14,} VND",
            f"  Tổng tài sản  : {p['equity']:>14,} VND",
            f"  Lãi/lỗ        : {p['pnl_vnd']:>14,} VND  ({p['pnl_pct']:+.2f}%)",
            f"  Phí + thuế    : {p['total_fees_tax']:>14,} VND  ({p['fees_pct_of_capital']:.3f}% vốn)",
            f"  Số lệnh       : {p['n_trades']:>14}",
        ]
        pos = self.positions()
        if pos:
            lines.append("  ── Vị thế ──")
            for s, v in sorted(pos.items()):
                mv = v["shares"] * prices.get(s, 0)
                gl = mv - v["cost"]
                sellable = self.sellable_shares(s, d)
                flag = "" if sellable == v["shares"] else f"  [{v['shares']-sellable} cp CHƯA VỀ]"
                lines.append(f"    {s:<5} {v['shares']:>6} cp  vốn {v['cost']:>11,}  "
                             f"TT {mv:>11,}  {gl:>+10,}{flag}")
        return "\n".join(lines)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "cash": self.cash,
            "initial_capital": self.initial_capital,
            "lots": [{**asdict(l), "buy_date": l.buy_date.isoformat()} for l in self.lots],
            "trades": [{**asdict(t), "date": t.date.isoformat()} for t in self.trades],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Portfolio":
        d = json.loads(path.read_text(encoding="utf-8"))
        p = cls(cash=d["cash"], initial_capital=d["initial_capital"])
        p.lots = [Lot(l["symbol"], l["shares"], l["buy_price"],
                      date.fromisoformat(l["buy_date"]), l["buy_cost"]) for l in d["lots"]]
        p.trades = [Trade(date.fromisoformat(t.pop("date")), **t) for t in d["trades"]]
        return p


# ── self-check ──────────────────────────────────────────────────────────────

def demo() -> None:
    """Chạy: python -m src.paper_portfolio"""
    rules = load_rules()
    from datetime import timedelta

    # bước giá
    assert tick_size(9_000, rules) == 10, "dưới 10k phải bước 10đ"
    assert tick_size(25_000, rules) == 50, "10k-50k phải bước 50đ"
    assert tick_size(64_700, rules) == 100, "trên 50k phải bước 100đ"
    assert round_to_tick(25_030, rules) == 25_000

    # biên độ HOSE ±7%
    floor, ceiling = price_band(20_000, "HOSE", rules)
    assert ceiling == 21_400 and floor == 18_600, (floor, ceiling)

    mon = date(2026, 7, 27)          # thứ Hai
    p = Portfolio(cash=20_000_000, initial_capital=20_000_000)

    # VIC 1 lô = 21,4tr > vốn → phải bị từ chối
    ok, why = p.can_buy("VIC", 214_000, 1, ref_price=214_000)
    assert not ok and "chỉ có" in why, why

    # HPG 20.800đ, 3 lô = 300cp
    t = p.buy("HPG", 20_800, 3, mon, ref_price=20_800)
    assert t.shares == 300
    assert p.cash == 20_000_000 - t.gross - t.fee

    # T+2: thứ Hai mua, thứ Ba CHƯA bán được
    ok, why = p.can_sell("HPG", mon + timedelta(days=1), 100)
    assert not ok and "CHƯA VỀ" in why, why

    # thứ Tư (T+2) bán được
    wed = date(2026, 7, 29)
    ok, why = p.can_sell("HPG", wed, 100)
    assert ok, why

    # bán lỗ vẫn bị thu thuế 0,1%
    cost_before = p.positions()["HPG"]["cost"]
    t2 = p.sell("HPG", 20_000, 100, wed)
    assert t2.tax == round(20_000 * 100 * 0.001), t2.tax
    assert t2.tax > 0, "thuế bán phải thu kể cả khi lỗ"

    # bán 1/3 vị thế → giá vốn còn lại phải giảm còn ~2/3, không giữ nguyên.
    # (bug đã từng có: chỉ giảm shares mà quên giảm buy_cost → lãi/lỗ vị thế sai)
    pos = p.positions()["HPG"]
    assert pos["shares"] == 200, pos
    expected = round(cost_before * 2 / 3)
    assert abs(pos["cost"] - expected) <= 1, (
        f"giá vốn còn lại {pos['cost']:,} phải ≈ {expected:,} (2/3 của {cost_before:,})")

    # giá sai bước giá bị chặn
    ok, why = p.can_buy("SSI", 23_555, 1, ref_price=23_550)
    assert not ok and "bước giá" in why, why

    # vượt trần bị chặn
    ok, why = p.can_buy("SSI", 30_000, 1, ref_price=23_550)
    assert not ok and "vượt trần" in why, why

    print(p.report({"HPG": 21_000}, wed))
    print("\n[OK] mọi self-check của paper_portfolio đã pass")


if __name__ == "__main__":
    demo()
