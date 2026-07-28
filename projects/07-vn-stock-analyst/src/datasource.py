"""Lớp truy cập dữ liệu duy nhất. Đổi nguồn = sửa mỗi file này (ARCHITECTURE NFR-4).

Ba cái bẫy mà file này tồn tại để bịt:

  1. LỆCH ĐƠN VỊ GIÁ. Quote.history() trả NGHÌN đồng (FPT = 62.9),
     price_board() trả ĐỒNG (FPT = 64700). Trộn lẫn = sai 1000 lần.
     → Mọi thứ ra khỏi file này đều là VND NGUYÊN (int).

  2. BẢNG BỊ TRANSPOSED. income_statement/balance_sheet có mỗi DÒNG là
     một chỉ tiêu, mỗi CỘT là một kỳ. Đếm len(df) ra số chỉ tiêu chứ
     không phải số quý.

  3. ratio() HỎNG trên tier miễn phí — trả dữ liệu 2018.
     → Tự tính chỉ số từ KQKD + CĐKT, không bao giờ gọi ratio().

Tier cộng đồng chỉ cho 4 quý BCTC. Đủ cho TTM, không đủ cho PEAD.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
from vnstock import Finance, Listing, Quote, Trading

SOURCE = "VCI"
_QUARTER_RE = re.compile(r"^\d{4}-Q[1-4]$")

# Giới hạn API: 20 req/phút cho khách vãng lai, 60 nếu đăng ký miễn phí.
# Sàng 30 mã cần ~91 request → BẮT BUỘC phải giãn nhịp, nếu không bị chặn giữa chừng.
# Đăng ký miễn phí tại vnstocks.com rồi hạ xuống 1.0s.
MIN_INTERVAL_S = 3.1
_last_call = 0.0

# BCTC chỉ đổi 4 lần/năm — cache đĩa biến 3 request/mã thành 0.
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
CACHE_TTL_DAYS = 20


def _throttle() -> None:
    global _last_call
    wait = MIN_INTERVAL_S - (time.monotonic() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.monotonic()


def _retry(fn, tries: int = 3, what: str = ""):
    """Gọi lại khi lỗi mạng thoáng qua.

    Endpoint VN thỉnh thoảng trả 'Response ended prematurely'. Job chạy hằng
    ngày không người trông không được phép sập vì một lần nấc mạng.
    Trả None sau khi hết lượt — bên gọi tự quyết định bỏ mã đó hay báo lỗi.
    """
    for i in range(tries):
        try:
            _throttle()
            return fn()
        except Exception as e:
            if i == tries - 1:
                print(f"    [bỏ qua] {what}: {type(e).__name__}: {str(e)[:80]}")
                return None
            time.sleep(2 ** i * 2)   # 2s, 4s
    return None

# price_board trả "HSX", market_rules.yaml dùng khóa "HOSE".
EXCHANGE_MAP = {"HSX": "HOSE", "HOSE": "HOSE", "HNX": "HNX", "UPCOM": "UPCOM"}


@dataclass
class Snapshot:
    """Ảnh chụp một mã tại một phiên. Mọi giá là VND nguyên."""
    symbol: str
    exchange: str
    ref_price: int
    listed_shares: int
    history: pd.DataFrame        # time, open, high, low, close (VND), volume
    ttm_profit: int | None       # VND, lợi nhuận cổ đông công ty mẹ
    equity: int | None           # VND, vốn chủ sở hữu

    @property
    def market_cap(self) -> int:
        return self.ref_price * self.listed_shares

    @property
    def ttm_eps(self) -> int | None:
        """EPS suy ra từ lợi nhuận ÷ số cp niêm yết.

        KHÔNG dùng eps_basic_vnd của VCI: trường đó thiếu dữ liệu ở nhiều quý
        của nhóm ngân hàng (ACB thiếu 3/4 quý), trong khi attributable_to_parent
        đầy đủ. Tự chia ra đúng hơn và áp dụng thống nhất cho mọi ngành.
        """
        if not self.ttm_profit or not self.listed_shares:
            return None
        return int(self.ttm_profit / self.listed_shares)


def quarter_cols(df: pd.DataFrame) -> list[str]:
    """Các cột là kỳ báo cáo, mới nhất trước."""
    return [c for c in df.columns if isinstance(c, str) and _QUARTER_RE.match(c)]


def _row(df: pd.DataFrame, item_id: str) -> pd.Series | None:
    m = df[df["item_id"].astype(str).str.startswith(item_id[:20])]
    return m.iloc[0] if len(m) else None


def _sum_ttm(df: pd.DataFrame, item_id: str) -> float | None:
    """Cộng 4 quý gần nhất. None nếu thiếu bất kỳ quý nào.

    QUAN TRỌNG: 0.0 trong BCTC của VCI nghĩa là THIẾU DỮ LIỆU, không phải
    "lợi nhuận bằng không". Cộng số 0 đó vào sẽ ra TTM thấp giả tạo —
    đúng cái đã khiến ACB hiện P/E 41,5 (eps_basic_vnd = [0, 0, 542, 0]).
    Thà trả None để mã bị loại còn hơn xếp hạng nó bằng số sai.
    """
    row = _row(df, item_id)
    if row is None:
        return None
    qs = quarter_cols(df)[:4]
    if len(qs) < 4:
        return None
    vals = [pd.to_numeric(row[q], errors="coerce") for q in qs]
    if any(pd.isna(v) or v == 0 for v in vals):
        return None
    return float(sum(vals))


def _latest(df: pd.DataFrame, item_id: str) -> float | None:
    row = _row(df, item_id)
    if row is None:
        return None
    qs = quarter_cols(df)
    if not qs:
        return None
    v = pd.to_numeric(row[qs[0]], errors="coerce")
    return float(v) if pd.notna(v) else None


def vn30_symbols() -> list[str]:
    # Không dùng `or []`: kết quả là pandas Series, và `or` trên Series
    # ném ValueError ("truth value is ambiguous") chứ không rơi về [].
    s = _retry(lambda: Listing(source=SOURCE).symbols_by_group("VN30"), what="VN30")
    return [] if s is None else sorted(s)


def industries() -> dict[str, str]:
    """symbol → tên ngành. Một request, cache đĩa 20 ngày.

    Cần thiết vì mô hình factor không có ràng buộc ngành sẽ dồn hết vào
    ngân hàng (P/E thấp + ROE khá), và danh mục 4 vị thế toàn ngân hàng
    là đặt cược một ngành chứ không phải danh mục.
    """
    cache = CACHE_DIR / "industries.json"
    if cache.exists():
        try:
            d = json.loads(cache.read_text(encoding="utf-8"))
            if (date.today() - date.fromisoformat(d["fetched"])).days < CACHE_TTL_DAYS:
                return d["map"]
        except Exception:
            pass

    df = _retry(lambda: Listing(source=SOURCE).symbols_by_industries(), what="ngành")
    if df is None or df.empty or not {"symbol", "icb_name", "icb_level"} <= set(df.columns):
        return {}

    # Bảng ở dạng LONG: mỗi mã có 4 dòng theo 4 cấp ICB.
    # Cấp 2 cho độ mịn vừa phải ("Ngân hàng", "Công nghệ Thông tin",
    # "Tài nguyên Cơ bản") — cấp 1 quá thô, cấp 4 quá vụn.
    lv2 = df[df["icb_level"].astype(str) == "2"]
    m = {str(r["symbol"]): str(r["icb_name"]) for _, r in lv2.iterrows()}
    if not m:
        return {}
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"fetched": date.today().isoformat(), "map": m},
                                ensure_ascii=False), encoding="utf-8")
    return m


def price_board(symbols: list[str]) -> pd.DataFrame:
    """→ symbol, exchange, ref_price(VND), listed_shares, status_code."""
    b = _retry(lambda: Trading(source=SOURCE).price_board(list(symbols)), what="price_board")
    if b is None:
        raise RuntimeError("không lấy được bảng giá — dừng thay vì chạy tiếp trên dữ liệu thiếu")
    L = b["listing"]
    out = pd.DataFrame({
        "symbol": L["symbol"],
        "exchange": L["exchange"].map(lambda e: EXCHANGE_MAP.get(str(e), str(e))),
        "ref_price": pd.to_numeric(L["ref_price"], errors="coerce").fillna(0).astype("int64"),
        "listed_shares": pd.to_numeric(L["listed_share"], errors="coerce").fillna(0).astype("int64"),
        "status_code": L["trading_status_code"].astype(str),
    })
    return out.set_index("symbol")


def history(symbol: str, start: str, end: str) -> pd.DataFrame:
    """OHLCV đã điều chỉnh, giá quy về VND NGUYÊN.

    Quote.history trả nghìn đồng — nhân 1000 ở đây và CHỈ ở đây.
    """
    # Cache theo (mã, khoảng ngày): giá của phiên đã đóng không bao giờ đổi,
    # nên chạy lại trong ngày là miễn phí. Nếu không có cache, mỗi lần chạy
    # tốn 30 request chỉ cho lịch sử giá và sẽ đụng trần 20 req/phút.
    ck = CACHE_DIR / f"hist_{symbol}_{start}_{end}.csv"
    if ck.exists():
        try:
            return pd.read_csv(ck)
        except Exception:
            pass

    df = _retry(lambda: Quote(symbol=symbol, source=SOURCE).history(start=start, end=end),
                what=f"{symbol} history")
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.copy()
    for c in ("open", "high", "low", "close"):
        df[c] = (pd.to_numeric(df[c], errors="coerce") * 1000).round().astype("int64")
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype("int64")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(ck, index=False)
    return df


CACHE_VERSION = 2   # tăng khi đổi cách tính → cache cũ tự bị bỏ


def fundamentals(symbol: str) -> tuple[int | None, int | None]:
    """→ (TTM lợi nhuận cổ đông mẹ, vốn chủ sở hữu), đơn vị VND.

    Cả hai đều tồn tại ở BCTC ngân hàng lẫn doanh nghiệp thường — khác với
    net_sales/operating_profit_loss vốn KHÔNG có ở ngân hàng.
    EPS được suy ra ở Snapshot.ttm_eps, không lấy từ eps_basic_vnd.

    Cache đĩa 20 ngày: BCTC chỉ ra 4 lần/năm, mà quota API là thứ chặn cả pipeline.
    """
    cache = CACHE_DIR / f"fund_v{CACHE_VERSION}_{symbol}.json"
    if cache.exists():
        try:
            d = json.loads(cache.read_text(encoding="utf-8"))
            if (date.today() - date.fromisoformat(d["fetched"])).days < CACHE_TTL_DAYS:
                return d["profit"], d["equity"]
        except Exception:
            pass  # cache hỏng thì lấy lại từ API

    # Chú ý: Finance() TỰ GỌI API trong constructor (_get_company_type),
    # nên phải bọc retry/throttle cả bước khởi tạo, không chỉ các method.
    fin = _retry(lambda: Finance(symbol=symbol, source=SOURCE), what=f"{symbol} Finance()")
    if fin is None:
        return None, None
    inc = _retry(lambda: fin.income_statement(period="quarter"), what=f"{symbol} KQKD")
    bs = _retry(lambda: fin.balance_sheet(period="quarter"), what=f"{symbol} CĐKT")
    if inc is None or bs is None:
        return None, None

    profit = _sum_ttm(inc, "attributable_to_parent")
    equity = _latest(bs, "owners_equity")
    out = (int(profit) if profit is not None else None,
           int(equity) if equity is not None else None)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({
        "fetched": date.today().isoformat(), "profit": out[0], "equity": out[1],
    }), encoding="utf-8")
    return out


def snapshot(symbol: str, board: pd.DataFrame, start: str, end: str) -> Snapshot | None:
    if symbol not in board.index:
        return None
    r = board.loc[symbol]
    profit, equity = fundamentals(symbol)
    return Snapshot(
        symbol=symbol,
        exchange=str(r["exchange"]),
        ref_price=int(r["ref_price"]),
        listed_shares=int(r["listed_shares"]),
        history=history(symbol, start, end),
        ttm_profit=profit, equity=equity,
    )


def demo() -> None:
    """python -m src.datasource"""
    board = price_board(["FPT", "HPG"])
    assert board.loc["FPT", "ref_price"] > 10_000, "ref_price phải là VND nguyên"
    assert board.loc["FPT", "exchange"] == "HOSE", "HSX phải được map thành HOSE"

    h = history("FPT", "2026-06-01", "2026-07-27")
    assert not h.empty
    # Bẫy #1: nếu quên nhân 1000 thì giá sẽ ra ~65 thay vì ~65.000
    assert h["close"].iloc[-1] > 10_000, f"giá phải là VND nguyên, đang là {h['close'].iloc[-1]}"

    # Giá đóng cửa gần nhất và ref_price phải cùng bậc độ lớn
    ratio = h["close"].iloc[-1] / board.loc["FPT", "ref_price"]
    assert 0.5 < ratio < 2.0, f"lệch đơn vị giữa history và price_board: tỉ lệ {ratio}"

    # Kiểm cả doanh nghiệp thường lẫn NGÂN HÀNG — BCTC ngân hàng thiếu
    # net_sales/operating_profit_loss và eps_basic_vnd hụt nhiều quý,
    # nên nhóm này là chỗ dễ ra số sai nhất.
    board2 = price_board(["FPT", "ACB", "TPB"])
    for sym in ["FPT", "ACB", "TPB"]:
        snap = snapshot(sym, board2, "2026-06-01", "2026-07-27")
        assert snap and snap.ttm_eps and snap.equity, f"{sym}: thiếu dữ liệu cơ bản"
        pe = snap.ref_price / snap.ttm_eps
        roe = snap.ttm_profit / snap.equity * 100
        print(f"{sym:<4} giá {snap.ref_price:>7,}đ  EPS {snap.ttm_eps:>6,}đ  "
              f"P/E {pe:>5.1f}  ROE {roe:>5.1f}%")
        # Từng có bug: ACB ra P/E 41,5 và TPB 3,1 vì cộng cả quý EPS = 0.
        assert 3 < pe < 30, f"{sym}: P/E {pe:.1f} vô lý — nghi thiếu quý hoặc lệch đơn vị"
        assert 0 < roe < 60, f"{sym}: ROE {roe:.1f}% vô lý"

    print("\n[OK] mọi self-check của datasource đã pass")


if __name__ == "__main__":
    demo()
