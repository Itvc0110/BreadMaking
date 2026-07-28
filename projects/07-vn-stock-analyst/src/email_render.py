"""Soạn và gửi email hằng ngày qua Gmail SMTP.

Bố cục theo ARCHITECTURE §8 — THAY ĐỔI LÊN ĐẦU. Người đọc lướt email lúc 19h
sau một ngày làm việc; thứ họ cần biết là "hôm nay khác hôm qua chỗ nào", không
phải đọc lại toàn bộ bảng xếp hạng.

Bảng HTML thuần, inline CSS — Gmail lược bỏ <style> ở <head>.

Cấu hình bằng biến môi trường (đặt trong GitHub Actions secrets):
    GMAIL_USER, GMAIL_APP_PASSWORD

Chạy thử (ghi ra file, không gửi):  python -m src.email_render
"""

from __future__ import annotations

import os
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage
from html import escape
from pathlib import Path

RATING_COLOR = {
    "MUA MẠNH": "#0a7a2f", "MUA": "#1a9e4b", "GIỮ": "#777",
    "BÁN": "#c8501e", "BÁN MẠNH": "#b3201a",
}
DISCLAIMER = (
    "Dùng cho mục đích cá nhân — không phải khuyến nghị đầu tư. "
    "Chia sẻ công khai cần giấy phép tư vấn của UBCKNN."
)


def _vnd(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _td(s: str, **kw) -> str:
    style = kw.pop("style", "")
    return f'<td style="padding:6px 10px;border-bottom:1px solid #eee;{style}">{s}</td>'


def render(d: date, ranked: list[dict], deep: list, alerts: list,
           portfolio_report: str, scorecard_line: str,
           freshness: dict[str, str], vnindex: str = "—") -> str:
    """→ HTML. `ranked` cần khóa: symbol, rating, score, pe, roe, delta, reason."""
    p = []
    p.append('<div style="font-family:system-ui,Segoe UI,Arial,sans-serif;'
             'max-width:780px;color:#222;line-height:1.5">')
    p.append(f'<h2 style="margin:0 0 4px">VN Daily — {d:%d/%m/%Y}</h2>')
    p.append(f'<div style="color:#666;font-size:13px">VN-Index: {escape(vnindex)}</div>')

    # ── 1. Cảnh báo rủi ro LÊN ĐẦU nếu có ──
    if alerts:
        p.append('<div style="margin:16px 0;padding:12px;background:#fff4f4;'
                 'border-left:4px solid #b3201a">')
        p.append('<b style="color:#b3201a">⚠ CẢNH BÁO RỦI RO</b><ul style="margin:8px 0 0">')
        for a in alerts[:8]:
            tags = "/".join(a.tripwire)
            p.append(f'<li><b>{escape(tags)}</b> — {escape(a.title[:110])}</li>')
        p.append("</ul></div>")

    # ── 2. Bảng xếp hạng ──
    p.append('<h3 style="margin:20px 0 6px">Xếp hạng</h3>')
    p.append('<table style="border-collapse:collapse;width:100%;font-size:14px">')
    p.append('<tr style="background:#f5f5f5;text-align:left">'
             + "".join(f'<th style="padding:6px 10px">{h}</th>'
                       for h in ("Mã", "Đánh giá", "Δ", "Điểm", "P/E", "ROE", "Lý do"))
             + "</tr>")
    for r in ranked[:12]:
        color = RATING_COLOR.get(r.get("rating", "GIỮ"), "#777")
        delta = r.get("delta", "")
        p.append("<tr>"
                 + _td(f'<b>{escape(r["symbol"])}</b>')
                 + _td(f'<span style="color:{color};font-weight:600">'
                       f'{escape(r.get("rating","—"))}</span>')
                 + _td(escape(delta), style="color:#b3201a" if delta else "")
                 + _td(f'{r["score"]:.2f}')
                 + _td(f'{r["pe"]:.1f}')
                 + _td(f'{r["roe"]*100:.0f}%')
                 + _td(escape(r.get("reason", "")[:70]))
                 + "</tr>")
    p.append("</table>")

    # ── 3. Phân tích sâu ──
    if deep:
        p.append('<h3 style="margin:22px 0 6px">Phân tích sâu</h3>')
        for c in deep:
            color = RATING_COLOR.get(c.rating, "#777")
            p.append(f'<div style="margin:10px 0;padding:10px;border-left:3px solid {color};'
                     'background:#fafafa">')
            p.append(f'<b>{escape(c.symbol)}</b> · '
                     f'<span style="color:{color}">{escape(c.rating)}</span> · '
                     f'tin cậy {c.confidence}%')
            p.append(f'<div style="margin-top:6px">{escape(c.thesis)}</div>')
            if c.catalysts:
                p.append('<div style="font-size:13px;color:#555;margin-top:4px">'
                         f'Catalyst: {escape("; ".join(c.catalysts[:3]))}</div>')
            if c.risks:
                p.append('<div style="font-size:13px;color:#a33;margin-top:2px">'
                         f'Rủi ro: {escape("; ".join(c.risks[:3]))}</div>')
            p.append('<div style="font-size:13px;color:#555;margin-top:2px">'
                     f'Giá invalidation: <b>{_vnd(c.invalidation_price)}đ</b></div>')
            p.append("</div>")

    # ── 4. Danh mục giấy ──
    if portfolio_report:
        p.append('<h3 style="margin:22px 0 6px">Danh mục giấy</h3>')
        p.append('<pre style="background:#f7f7f7;padding:10px;font-size:13px;'
                 f'overflow-x:auto">{escape(portfolio_report)}</pre>')

    # ── 5. Footer: track record + độ tươi dữ liệu ──
    p.append('<hr style="margin:22px 0 10px;border:none;border-top:1px solid #ddd">')
    p.append(f'<div style="font-size:13px"><b>Track record:</b> {escape(scorecard_line)}</div>')
    stale = [k for k, v in freshness.items() if "OK" not in v]
    fresh_txt = ", ".join(f"{k}: {v}" for k, v in freshness.items())
    p.append(f'<div style="font-size:12px;color:#666;margin-top:4px">'
             f'Độ tươi dữ liệu — {escape(fresh_txt)}</div>')
    if stale:
        p.append('<div style="font-size:12px;color:#b3201a;margin-top:2px">'
                 f'⚠ Nguồn CŨ hôm nay: {escape(", ".join(stale))}</div>')
    p.append(f'<div style="font-size:11px;color:#888;margin-top:10px">{DISCLAIMER}</div>')
    p.append("</div>")
    return "\n".join(p)


def subject(d: date, ranked: list[dict], alerts: list) -> str:
    n_buy = sum(1 for r in ranked if r.get("rating", "").startswith("MUA"))
    n_sell = sum(1 for r in ranked if r.get("rating", "").startswith("BÁN"))
    return f"VN Daily — {n_buy} MUA, {n_sell} BÁN, {len(alerts)} cảnh báo — {d:%d/%m}"


def send(subj: str, html: str, to: str | None = None) -> None:
    """Gửi qua Gmail SMTP. Thiếu cấu hình thì NÉM LỖI, không im lặng bỏ qua."""
    user = os.environ.get("GMAIL_USER")
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not user or not pw:
        raise RuntimeError(
            "Thiếu GMAIL_USER / GMAIL_APP_PASSWORD. Đặt trong GitHub Actions secrets. "
            "App password cần bật 2FA — mật khẩu Gmail thường KHÔNG dùng được."
        )
    msg = EmailMessage()
    msg["Subject"] = subj
    msg["From"] = user
    msg["To"] = to or user          # tự gửi cho mình = deliverability tuyệt đối
    msg.set_content("Email này ở định dạng HTML.")
    msg.add_alternative(html, subtype="html")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as s:
        s.login(user, pw)
        s.send_message(msg)


def demo() -> None:
    """python -m src.email_render — ghi ra file, KHÔNG gửi."""
    from types import SimpleNamespace

    ranked = [
        {"symbol": "HDB", "rating": "MUA", "score": 2.46, "pe": 7.6, "roe": 0.205,
         "delta": "MỚI", "reason": "P/E thấp, ROE cao, gần đỉnh 52 tuần"},
        {"symbol": "CTG", "rating": "MUA", "score": 2.22, "pe": 5.9, "roe": 0.202,
         "delta": "", "reason": "Định giá rẻ nhất nhóm ngân hàng"},
        {"symbol": "SAB", "rating": "GIỮ", "score": 1.77, "pe": 12.5, "roe": 0.223,
         "delta": "↓2", "reason": "ROE tốt nhưng xa đỉnh"},
    ]
    deep = [SimpleNamespace(
        symbol="HDB", rating="MUA", confidence=65,
        thesis="HDB giao dịch ở P/E 7,6 với ROE 20,5%, thấp hơn trung bình ngành.",
        catalysts=["BCTC quý 2 dự kiến cuối tháng 7"],
        risks=["Rủi ro nợ xấu bất động sản"],
        invalidation_price=23_000,
    )]
    alerts = [SimpleNamespace(
        tripwire=["bán giải chấp — áp lực bán mạnh"],
        title="Chủ tịch DIC Corp cùng người thân bị bán giải chấp hơn 14 triệu cổ phiếu")]

    html = render(
        date(2026, 7, 27), ranked, deep, alerts,
        portfolio_report="Tổng tài sản: 19.978.557đ  (-0,11%)",
        scorecard_line="3 dự đoán đã chấm · đúng 67% (CHƯA HIỆU CHỈNH)",
        freshness={"giá": "OK 27/07", "BCTC": "OK 2026-Q1", "tin": "OK 210 tin"},
        vnindex="1.248,3 (+0,4%)",
    )
    out = Path(__file__).resolve().parent.parent / "data" / "email_preview.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

    subj = subject(date(2026, 7, 27), ranked, alerts)
    assert "2 MUA" in subj and "1 cảnh báo" in subj, subj
    # HTML phải escape để tiêu đề tin không phá vỡ layout
    assert "<script" not in html.lower()
    assert "&lt;" in render(date(2026, 7, 27), [], [], [SimpleNamespace(
        tripwire=["x"], title="<script>alert(1)</script>")], "", "", {})

    print(f"Tiêu đề: {subj}")
    print(f"Đã ghi bản xem trước: {out}")
    print("[OK] mọi self-check của email_render đã pass")


if __name__ == "__main__":
    demo()
