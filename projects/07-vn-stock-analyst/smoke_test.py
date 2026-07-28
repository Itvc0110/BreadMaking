"""Cổng gác: GitHub Actions (IP datacenter US) có gọi được API chứng khoán VN không?

Mọi endpoint trong ARCHITECTURE.md mới chỉ được test từ IP dân dụng Việt Nam.
TCBS đã chết vì Cloudflare — giả định các nguồn khác an toàn là sai lầm đắt giá.

Chạy cái này TRƯỚC KHI viết bất kỳ code pipeline nào.
    local:  python smoke_test.py
    CI:     .github/workflows/smoke-test.yml

Exit 0 = mọi nguồn bắt buộc OK, xây tiếp trên GitHub Actions.
Exit 1 = có nguồn bắt buộc hỏng, chuyển sang Modal hoặc VPS Việt Nam.
"""

import sys
from datetime import date, timedelta

import requests

TIMEOUT = 30
UA = {"User-Agent": "Mozilla/5.0 (compatible; vn-stock-analyst/0.1 smoke-test)"}


def last_trading_day() -> date:
    """Phiên gần nhất, bỏ cuối tuần. Không xử lý lễ — file CafeF chỉ tồn tại ngày giao dịch."""
    d = date.today()
    while d.weekday() >= 5:  # 5=T7, 6=CN
        d -= timedelta(days=1)
    return d


def cafef_url(d: date) -> str:
    return (f"https://cafef1.mediacdn.vn/data/ami_data/{d:%Y%m%d}/"
            f"CafeF.SolieuGD.Upto{d:%d%m%Y}.zip")


def check_cafef_zip() -> dict:
    """File của phiên hôm nay chỉ lên sau giờ đóng cửa, và ngày lễ thì không có.

    Lùi dần tới 10 ngày — pipeline thật cũng phải làm đúng vậy, không được
    giả định file của hôm nay đã tồn tại.
    """
    d = last_trading_day()
    for i in range(10):
        dd = d - timedelta(days=i)
        if dd.weekday() >= 5:
            continue
        try:
            r = requests.head(cafef_url(dd), timeout=TIMEOUT, headers=UA, allow_redirects=True)
            if r.status_code == 200:
                mb = int(r.headers.get("Content-Length", 0)) / 1e6
                age = "" if i == 0 else f", lùi {i} ngày"
                return {"name": "CafeF EOD zip toàn thị trường", "ok": True, "required": True,
                        "note": f"phiên {dd}, {mb:.1f} MB{age}"}
        except Exception as e:
            return {"name": "CafeF EOD zip toàn thị trường", "ok": False, "required": True,
                    "note": f"{type(e).__name__}: {e}"}
    return {"name": "CafeF EOD zip toàn thị trường", "ok": False, "required": True,
            "note": "không thấy file nào trong 10 ngày gần nhất"}


def check_udf_chart(name: str, url: str) -> dict:
    """Endpoint kiểu TradingView-UDF: {"t":[...], "o":[...], ..., "c":[...]}.

    Phải parse JSON — mảng "t" dài tới mức cắt body sẽ nuốt mất khóa "c".
    """
    try:
        r = requests.get(url, timeout=TIMEOUT, headers=UA)
        if r.status_code != 200:
            return {"name": name, "ok": False, "required": False, "note": f"HTTP {r.status_code}"}
        j = r.json()
        n = len(j.get("c", []))
        return {"name": name, "ok": n > 0, "required": False,
                "note": f"{n} phiên" if n else f"không có dữ liệu (khóa: {list(j)[:5]})"}
    except Exception as e:
        return {"name": name, "ok": False, "required": False, "note": f"{type(e).__name__}: {e}"}


def check_http(name: str, url: str, required: bool, method: str = "HEAD", expect: str = "") -> dict:
    try:
        r = requests.request(method, url, timeout=TIMEOUT, headers=UA, allow_redirects=True)
        body = r.text[:2000] if method == "GET" else ""
        ok = r.status_code == 200

        # Cloudflare challenge trả 200 kèm JS — đây chính là cách TCBS chết.
        if ok and body and ("Just a moment" in body or "cf-browser-verification" in body):
            return {"name": name, "ok": False, "required": required, "note": "Cloudflare challenge"}
        if ok and expect and expect not in body:
            return {"name": name, "ok": False, "required": required, "note": f"thiếu {expect!r}"}

        size = r.headers.get("Content-Length", "?")
        return {"name": name, "ok": ok, "required": required, "note": f"HTTP {r.status_code}, {size} bytes"}
    except Exception as e:
        return {"name": name, "ok": False, "required": required, "note": f"{type(e).__name__}: {e}"}


def check_vnstock() -> list[dict]:
    """Nguồn dữ liệu chính. Không có nó thì không có pipeline."""
    try:
        import vnstock
    except ImportError:
        return [{"name": "vnstock import", "ok": False, "required": True, "note": "chưa cài"}]

    out = [{"name": "vnstock import", "ok": True, "required": True,
            "note": f"v{getattr(vnstock, '__version__', '?')}"}]

    try:
        from vnstock import Listing
        syms = Listing(source="VCI").symbols_by_group("VN30")
        out.append({"name": "vnstock VN30 constituents", "ok": len(syms) > 0,
                    "required": True, "note": f"{len(syms)} mã"})
    except Exception as e:
        out.append({"name": "vnstock VN30 constituents", "ok": False, "required": True,
                    "note": f"{type(e).__name__}: {e}"})

    try:
        from vnstock import Quote
        end = last_trading_day()
        df = Quote(symbol="FPT", source="VCI").history(
            start=str(end - timedelta(days=30)), end=str(end))
        out.append({"name": "vnstock OHLCV điều chỉnh (FPT)", "ok": len(df) > 0,
                    "required": True, "note": f"{len(df)} phiên"})
    except Exception as e:
        out.append({"name": "vnstock OHLCV điều chỉnh (FPT)", "ok": False, "required": True,
                    "note": f"{type(e).__name__}: {e}"})

    # CẨN THẬN: các bảng này TRANSPOSED — mỗi DÒNG là một chỉ tiêu,
    # mỗi CỘT là một kỳ báo cáo. Đếm len(df) sẽ ra số chỉ tiêu, không phải
    # số quý (bug này từng khiến smoke test báo "54 quý" trong khi chỉ có 4).
    def _periods(df) -> list[str]:
        return [c for c in df.columns if isinstance(c, str) and "-Q" in c]

    try:
        from vnstock import Finance
        fin = Finance(symbol="FPT", source="VCI")

        inc = fin.income_statement(period="quarter")
        q = _periods(inc)
        out.append({"name": "vnstock KQKD quý (FPT)", "ok": len(q) > 0, "required": True,
                    "note": f"{len(q)} quý: {q[0]}..{q[-1]}" if q else "không có cột kỳ nào"})

        bs = fin.balance_sheet(period="quarter")
        q = _periods(bs)
        out.append({"name": "vnstock CĐKT quý (FPT)", "ok": len(q) > 0, "required": True,
                    "note": f"{len(q)} quý: {q[0]}..{q[-1]}" if q else "không có cột kỳ nào"})

        # ratio() trên tier free trả dữ liệu 2018 — hỏng. Không phải bắt buộc,
        # nhưng phải cảnh báo nếu ai đó định dùng.
        rt = fin.ratio(period="quarter")
        q = _periods(rt)
        stale = bool(q) and not any(c.startswith(("2025", "2026")) for c in q)
        out.append({"name": "vnstock ratio() [KHÔNG DÙNG]", "ok": not stale, "required": False,
                    "note": f"trả {q[0]}..{q[-1]} — CŨ, tính chỉ số từ KQKD+CĐKT thay vì dùng cái này"
                            if stale else f"{len(q)} quý"})
    except Exception as e:
        out.append({"name": "vnstock fundamentals quý (FPT)", "ok": False, "required": True,
                    "note": f"{type(e).__name__}: {e}"})

    return out


def main() -> int:
    d = last_trading_day()

    results = []
    results += check_vnstock()
    results.append(check_cafef_zip())

    # Fallback giá — hỏng thì mất dự phòng, không chặn MVP.
    results.append(check_udf_chart(
        "VNDIRECT dchart (fallback)",
        "https://dchart-api.vndirect.com.vn/dchart/history?symbol=FPT&resolution=D&from=1750000000&to=1790000000"))
    results.append(check_udf_chart(
        "DNSE Entrade chart (fallback)",
        "https://services.entrade.com.vn/chart-api/v2/ohlcs/stock?symbol=FPT&from=1750000000&to=1790000000&resolution=1D"))

    # RSS tin tức — bắt buộc, sentiment phụ thuộc.
    for name, url in [
        ("RSS CafeF chứng khoán", "https://cafef.vn/thi-truong-chung-khoan.rss"),
        ("RSS Vietstock cổ phiếu", "https://vietstock.vn/830/chung-khoan-co-phieu.rss"),
    ]:
        results.append(check_http(name, url, required=True, method="GET", expect="<item"))

    # Báo cáo
    print(f"\n{'':=<74}\n  SMOKE TEST — endpoint dữ liệu VN từ môi trường này\n  Phiên: {d}\n{'':=<74}\n")
    for r in results:
        tag = "OK  " if r["ok"] else ("FAIL" if r["required"] else "warn")
        req = "bắt buộc" if r["required"] else "tùy chọn"
        print(f"  [{tag}] {r['name']:<38} ({req:8}) {r['note']}")

    failed = [r for r in results if r["required"] and not r["ok"]]
    print(f"\n{'':-<74}")
    if failed:
        print(f"  KẾT LUẬN: {len(failed)} nguồn BẮT BUỘC hỏng.")
        print("  → GitHub Actions KHÔNG dùng được. Chuyển sang Modal, rồi Hetzner/VPS VN.")
        print("  → Xem ARCHITECTURE.md §2 fallback ladder.\n")
        return 1
    print("  KẾT LUẬN: mọi nguồn bắt buộc OK. Xây pipeline trên GitHub Actions.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
