"""Bốn factor MVP — chỉ những cái có bằng chứng RIÊNG cho thị trường VN.

Nguồn: Huang-Liu-Shu 2023 (Pacific-Basin Finance Journal). Xem PRD §5.1.

    1. E/P               t=2,08   trọng số đầy đủ   (KHÔNG dùng book-to-market)
    2. Gần đỉnh 52 tuần  t=2,49   trọng số đầy đủ   (momentum duy nhất chạy ở VN)
    3. ROE               t≈1,9    NỬA trọng số      (bằng chứng yếu)
    4. Turnover THẤP     t=-2,35  trọng số đầy đủ   (lọc đầu cơ — thấp là tốt)

KHÔNG có PEAD: cần nhiều năm lịch sử bất ngờ lợi nhuận, tier miễn phí
chỉ cho 4 quý. Xem ARCHITECTURE §10 đính chính 1.

Biên lợi thế kỳ vọng: +2-5%/năm so với VN-Index. Không hơn.

⚠️  CHƯA GIẢI QUYẾT — NGÂN HÀNG. Lần chạy đầu cho ACB P/E 41,5 và TPB P/E 3,1,
    đều bất thường với ngân hàng VN (thường 5-15). BCTC ngân hàng có cấu trúc
    khác doanh nghiệp sản xuất, nên tổng 4 quý eps_basic_vnd có thể sai hoặc
    thiếu quý. Ngân hàng chiếm ~1/3 VN30 nên đây KHÔNG phải lỗi nhỏ.
    Phải đối chiếu tay P/E của 3 ngân hàng với CafeF trước khi tin bảng xếp hạng.
    Cho tới lúc đó, coi điểm số của nhóm ngân hàng là chưa đáng tin.

Chạy:  python -m src.factors
"""

from __future__ import annotations

import pandas as pd

from . import datasource as ds
from .paper_portfolio import load_rules

SESSIONS_52W = 252
WEIGHTS = {"ep": 1.0, "high52": 1.0, "roe": 0.5, "turnover": 1.0}


def _zscore(s: pd.Series) -> pd.Series:
    """Z-score, kẹp ±3 để một mã dị biệt không lái cả bảng xếp hạng."""
    s = pd.to_numeric(s, errors="coerce")
    sd = s.std(ddof=0)
    if not sd or pd.isna(sd):
        return pd.Series(0.0, index=s.index)
    return ((s - s.mean()) / sd).clip(-3, 3)


def compute_raw(snap: ds.Snapshot) -> dict | None:
    """Bốn factor thô cho một mã. None nếu thiếu dữ liệu — không đoán."""
    h = snap.history
    if h.empty or len(h) < 60 or not snap.ttm_eps or not snap.equity:
        return None

    close = int(h["close"].iloc[-1])
    if close <= 0:
        return None

    window = h.tail(SESSIONS_52W)
    high52 = int(window["high"].max())
    avg_value = float((window["close"] * window["volume"]).mean())
    avg_volume = float(window["volume"].mean())

    return {
        "symbol": snap.symbol,
        "close": close,
        "ref_price": snap.ref_price,
        "lot_cost": snap.ref_price * 100,
        "avg_daily_value": avg_value,
        # E/P: lợi suất thu nhập. Cao hơn = rẻ hơn.
        "ep": snap.ttm_eps / close,
        # Gần đỉnh 52 tuần: 1,0 = đang ở đỉnh.
        "high52": close / high52 if high52 else 0.0,
        # ROE TTM.
        "roe": snap.ttm_profit / snap.equity if snap.ttm_profit else 0.0,
        # Turnover: KL bình quân / KL niêm yết. THẤP là tốt → đảo dấu khi chấm.
        "turnover": avg_volume / snap.listed_shares if snap.listed_shares else 0.0,
        "pe": close / snap.ttm_eps,
    }


def rank(rows: list[dict], capital: int, rules: dict | None = None) -> pd.DataFrame:
    """Lọc theo luật thị trường rồi chấm điểm composite."""
    rules = rules or load_rules()
    df = pd.DataFrame([r for r in rows if r]).set_index("symbol")
    if df.empty:
        return df

    min_value = rules["exclusions"]["min_avg_daily_value_vnd"]
    max_lot_pct = rules["exclusions"]["max_lot_cost_pct_of_capital"]
    max_lot_cost = capital * max_lot_pct / 100

    df["đủ_thanh_khoản"] = df["avg_daily_value"] >= min_value
    df["mua_nổi_1_lô"] = df["lot_cost"] <= max_lot_cost
    df["đủ_điều_kiện"] = df["đủ_thanh_khoản"] & df["mua_nổi_1_lô"]

    # Chỉ chấm điểm trong nhóm đủ điều kiện — z-score phải so với
    # đúng tập mà ta thực sự mua được, không phải cả thị trường.
    elig = df[df["đủ_điều_kiện"]]
    if elig.empty:
        df["score"] = float("nan")
        return df.sort_values("lot_cost")

    z = pd.DataFrame(index=elig.index)
    z["ep"] = _zscore(elig["ep"])
    z["high52"] = _zscore(elig["high52"])
    z["roe"] = _zscore(elig["roe"])
    z["turnover"] = -_zscore(elig["turnover"])   # thấp là tốt

    df.loc[elig.index, "score"] = sum(z[k] * w for k, w in WEIGHTS.items())
    for k in WEIGHTS:
        df.loc[elig.index, f"z_{k}"] = z[k]

    return df.sort_values("score", ascending=False)


def screen(symbols: list[str], capital: int, start: str, end: str) -> pd.DataFrame:
    board = ds.price_board(symbols)
    rows = []
    for s in symbols:
        snap = ds.snapshot(s, board, start, end)
        if snap:
            rows.append(compute_raw(snap))
    return rank(rows, capital)


def demo() -> None:
    """python -m src.factors — sàng VN30 với vốn 20 triệu."""
    capital = 20_000_000
    syms = ds.vn30_symbols()
    print(f"Sàng {len(syms)} mã VN30, vốn {capital:,}đ …\n")

    df = screen(syms, capital, "2025-07-01", "2026-07-27")
    assert not df.empty, "không sàng được mã nào"

    ok = df[df["đủ_điều_kiện"]]
    print(f"{'MÃ':<6}{'ĐIỂM':>7}{'P/E':>7}{'ROE%':>7}{'%đỉnh52T':>10}{'1 LÔ':>13}")
    print("-" * 50)
    for s, r in ok.head(10).iterrows():
        print(f"{s:<6}{r['score']:>7.2f}{r['pe']:>7.1f}{r['roe']*100:>7.1f}"
              f"{r['high52']*100:>9.0f}%{r['lot_cost']:>13,.0f}")

    print("-" * 50)
    print(f"Đủ điều kiện       : {len(ok)}/{len(df)} mã")
    print(f"Loại vì 1 lô > 35% vốn: {list(df[~df['mua_nổi_1_lô']].index)}")
    print(f"Loại vì thanh khoản   : {list(df[~df['đủ_thanh_khoản']].index)}")

    # Bất biến: đã lọc thì mọi mã đủ điều kiện phải mua nổi ít nhất 1 lô
    assert (ok["lot_cost"] <= capital * 0.35).all(), "lọt mã quá đắt"
    assert ok["score"].notna().all(), "có mã đủ điều kiện mà không có điểm"
    # VIC 1 lô = 21,4tr > 20tr → phải bị loại
    if "VIC" in df.index:
        assert not df.loc["VIC", "đủ_điều_kiện"], "VIC phải bị loại vì quá đắt"
    print("\n[OK] mọi self-check của factors đã pass")


if __name__ == "__main__":
    demo()
