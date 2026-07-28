"""Chạy một phiên: sàng lọc → đề xuất → ghi sổ danh mục giấy → báo cáo.

    python run_daily.py                  # xem đề xuất, KHÔNG ghi sổ
    python run_daily.py --execute        # ghi lệnh vào sổ giấy
    python run_daily.py --report         # chỉ xem danh mục hiện tại

Giá khớp lệnh dùng GIÁ ĐÓNG CỬA của phiên — đây là giả định lạc quan
(thực tế có trượt giá), chấp nhận được cho thử nghiệm giấy.

Đọc SIMULATION_PLAN.md trước khi chạy. Tóm tắt phần quan trọng nhất:
kết quả lãi/lỗ sau 1 tuần là NHIỄU, không phải bằng chứng về chất lượng
hệ thống. Tuần đầu chỉ để kiểm tra vận hành.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from src import datasource as ds
from src import factors
from src.paper_portfolio import Portfolio, load_rules, round_to_tick

CAPITAL = 20_000_000
N_BASKETS = 4
STATE = Path(__file__).parent / "data" / "portfolio.json"
HISTORY_START = "2025-07-01"


def load_portfolio() -> Portfolio:
    if STATE.exists():
        return Portfolio.load(STATE)
    print(f"Khởi tạo danh mục giấy mới: {CAPITAL:,}đ, {N_BASKETS} giỏ\n")
    return Portfolio(cash=CAPITAL, initial_capital=CAPITAL)


MAX_PER_SECTOR = 2


def propose(df, pf: Portfolio, d: date, rules: dict) -> list[dict]:
    """Đề xuất mua: lấp các giỏ còn trống bằng mã điểm cao nhất chưa nắm giữ.

    Chặn tối đa 2 mã/ngành. Không có luật này thì bảng xếp hạng dồn hết
    vào ngân hàng (P/E thấp + ROE khá), và 4 vị thế cùng ngành là đặt cược
    một ngành chứ không phải một danh mục.
    """
    held = set(pf.positions())
    slots = N_BASKETS - len(held)
    if slots <= 0:
        return []

    sectors = ds.industries()
    # FAIL-OPEN. Nếu tra ngành hỏng, mọi mã sẽ rơi vào cùng rổ "?" và giới hạn
    # sẽ giết sạch danh mục còn 2 vị thế — tệ hơn hẳn việc không giới hạn.
    # Thà bỏ giới hạn và báo to còn hơn âm thầm cắt danh mục.
    cap_on = bool(sectors)
    if not cap_on:
        print("  ⚠  KHÔNG tra được dữ liệu ngành — giới hạn ngành TẮT. "
              "Tự kiểm tra phân bổ ngành bằng mắt trước khi đặt lệnh.")

    used: dict[str, int] = {}
    for s in held:
        sec = sectors.get(s, "?")
        used[sec] = used.get(sec, 0) + 1

    budget = pf.cash // slots if slots else 0
    out = []
    for sym, r in df[df["đủ_điều_kiện"]].iterrows():
        if len(out) >= slots or sym in held:
            continue
        sec = sectors.get(sym, "?")
        if cap_on and used.get(sec, 0) >= MAX_PER_SECTOR:
            print(f"  bỏ qua {sym}: đã đủ {MAX_PER_SECTOR} mã ngành «{sec}»")
            continue
        price = round_to_tick(int(r["close"]), rules)
        if price <= 0:
            continue
        lots = int(budget // (price * 100))
        if lots < 1:
            continue
        ok, why = pf.can_buy(sym, price, lots, ref_price=int(r["ref_price"]))
        if not ok:
            # thử giảm số lô cho vừa các ràng buộc
            while lots > 1 and not ok:
                lots -= 1
                ok, why = pf.can_buy(sym, price, lots, ref_price=int(r["ref_price"]))
            if not ok:
                print(f"  bỏ qua {sym}: {why}")
                continue
        used[sec] = used.get(sec, 0) + 1
        out.append({"symbol": sym, "price": price, "lots": lots, "sector": sec,
                    "score": float(r["score"]), "pe": float(r["pe"]),
                    "roe": float(r["roe"]), "cost": price * lots * 100})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="ghi lệnh vào sổ giấy")
    ap.add_argument("--report", action="store_true", help="chỉ xem danh mục")
    ap.add_argument("--date", default=None, help="YYYY-MM-DD, mặc định hôm nay")
    ap.add_argument("--news", action="store_true", help="thu thập tin + tripwire")
    ap.add_argument("--llm", action="store_true",
                    help="phân tích sâu bằng LLM (cần ANTHROPIC_API_KEY)")
    ap.add_argument("--email", action="store_true",
                    help="gửi email (cần GMAIL_USER + GMAIL_APP_PASSWORD)")
    a = ap.parse_args()

    d = date.fromisoformat(a.date) if a.date else date.today()
    rules = load_rules()
    pf = load_portfolio()

    if a.report:
        board = ds.price_board(list(pf.positions()) or ["FPT"])
        prices = {s: int(board.loc[s, "ref_price"]) for s in pf.positions()}
        print(pf.report(prices, d))
        return 0

    print(f"Phiên {d} — sàng VN30, vốn {CAPITAL:,}đ\n")
    syms = ds.vn30_symbols()
    df = factors.screen(syms, CAPITAL, HISTORY_START, d.isoformat())
    if df.empty:
        print("LỖI: không sàng được mã nào."); return 1

    ok = df[df["đủ_điều_kiện"]]
    print(f"{'MÃ':<6}{'ĐIỂM':>7}{'P/E':>7}{'ROE%':>7}{'%đỉnh52T':>10}{'1 LÔ':>13}")
    print("-" * 50)
    for s, r in ok.head(8).iterrows():
        print(f"{s:<6}{r['score']:>7.2f}{r['pe']:>7.1f}{r['roe']*100:>7.1f}"
              f"{r['high52']*100:>9.0f}%{r['lot_cost']:>13,.0f}")
    print("-" * 50)
    print(f"Đủ điều kiện: {len(ok)}/{len(df)} mã | "
          f"loại vì quá đắt: {list(df[~df['mua_nổi_1_lô']].index)}\n")

    props = propose(df, pf, d, rules)
    if not props:
        print("Không có đề xuất mua (đã đủ giỏ hoặc không đủ tiền).")
    else:
        print("ĐỀ XUẤT MUA")
        for p in props:
            print(f"  {p['symbol']:<5} {p['lots']} lô × {p['price']:,}đ "
                  f"= {p['cost']:,}đ   (điểm {p['score']:.2f}, P/E {p['pe']:.1f}, "
                  f"ngành {p['sector']})")

    if a.execute and props:
        print()
        for p in props:
            t = pf.buy(p["symbol"], p["price"], p["lots"], d, ref_price=p["price"])
            print(f"  ĐÃ MUA {t.symbol} {t.shares}cp @ {t.price:,} "
                  f"phí {t.fee:,} → còn {pf.cash:,}đ")
        pf.save(STATE)
        print(f"\nĐã lưu sổ: {STATE}")
    elif props:
        print("\n(chạy lại với --execute để ghi vào sổ giấy)")

    prices = {s: int(df.loc[s, "close"]) for s in pf.positions() if s in df.index}
    pf_report = pf.report(prices, d) if pf.positions() else ""
    if pf_report:
        print()
        print(pf_report)

    # ── Tin tức + tripwire ───────────────────────────────────────────────
    alerts, news_items = [], []
    if a.news or a.llm or a.email:
        from src import news as news_mod
        print("\nĐang thu thập tin…")
        news_items = news_mod.collect(set(syms))
        alerts = news_mod.risk_alerts(news_items)
        print(f"  {len(news_items)} tin, {len(alerts)} dính tripwire")
        for it in alerts[:5]:
            print(f"  ⚠ [{'/'.join(it.tripwire)}] {it.title[:70]}")

    # ── Phân tích sâu bằng LLM ───────────────────────────────────────────
    deep = []
    if a.llm:
        from src import llm as llm_mod
        rows = [{"symbol": s, **df.loc[s, ["close", "pe", "roe", "high52",
                                           "score", "lot_cost"]].to_dict()}
                for s in ok.head(4).index]
        ctx = "\n".join(f"[{','.join(i.tickers)}] {i.title}"
                        for i in news_items if i.tickers)[:3000]
        try:
            deep = llm_mod.deep_dive(rows, ctx)
            print(f"\nPhân tích sâu {len(deep)} mã bằng {llm_mod.MODEL_DEEP}")
            for c in deep:
                print(f"  {c.symbol} {c.rating} ({c.confidence}%) — {c.thesis[:90]}")
        except Exception as e:
            print(f"  [bỏ qua] LLM: {type(e).__name__}: {str(e)[:120]}")

    # ── Ghi sổ + email ───────────────────────────────────────────────────
    if deep:
        import hashlib

        from src import ledger, llm as llm_mod
        for c in deep:
            ledger.record(d, c.symbol, c.rating, c.confidence,
                          int(df.loc[c.symbol, "close"]), index_level=0.0,
                          thesis_hash=hashlib.sha1(c.thesis.encode()).hexdigest()[:12],
                          model_id=llm_mod.MODEL_DEEP)
        print(f"  đã ghi {len(deep)} khuyến nghị vào sổ")

    if a.email:
        from src import email_render, ledger
        ranked_rows = [{"symbol": s, "rating": next((c.rating for c in deep
                                                     if c.symbol == s), "GIỮ"),
                        "score": r["score"], "pe": r["pe"], "roe": r["roe"],
                        "delta": "", "reason": f"ngành {sectors_of(s)}"}
                       for s, r in ok.head(10).iterrows()]
        html = email_render.render(
            d, ranked_rows, deep, alerts, pf_report,
            ledger.scorecard().summary(),
            freshness={"giá": f"OK {d}", "BCTC": "OK 4 quý",
                       "tin": f"OK {len(news_items)} tin"},
        )
        email_render.send(email_render.subject(d, ranked_rows, alerts), html)
        print("  đã gửi email")

    print("\n⚠  Lãi/lỗ 1 tuần là NHIỄU, không phải bằng chứng. Xem SIMULATION_PLAN.md §2.")
    return 0


def sectors_of(sym: str) -> str:
    return ds.industries().get(sym, "?")


if __name__ == "__main__":
    raise SystemExit(main())
