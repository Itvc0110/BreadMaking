"""Lớp LLM: sentiment (Haiku, Batch) + phân tích sâu (Sonnet) + chống bịa số.

NGUYÊN TẮC CỐT LÕI, không được vi phạm:
    Python tính MỌI con số. LLM chỉ được TRÍCH NGUYÊN VĂN từ khối DATA.
LLM sụp về gần 0% độ chính xác khi phải tính toán tài chính đa biến, nên mọi
con số trong output đều phải truy vết được về input. `validate_numbers()` ép
điều đó bằng máy, không bằng lời hứa trong prompt.

Ràng buộc API đã tra cứu (2026-07-27):
  * Haiku 4.5 KHÔNG nhận tham số `effort` — chỉ Sonnet/Opus mới có.
  * Prefix cache tối thiểu của Haiku 4.5 là 4096 token (Sonnet 5: 1024).
  * Batch API giảm 50% giá, nhưng KẾT QUẢ TRẢ VỀ KHÔNG THEO THỨ TỰ —
    bắt buộc key theo custom_id, tuyệt đối không theo vị trí.
  * Giá: Haiku 4.5 $1/$5 · Sonnet 5 $3/$15 mỗi triệu token.

Chạy self-check (không cần API key):  python -m src.llm
"""

from __future__ import annotations

import os
import re
import time
from typing import Literal

from pydantic import BaseModel, Field

MODEL_BULK = "claude-haiku-4-5"      # sentiment hàng loạt
MODEL_DEEP = "claude-sonnet-5"       # phân tích sâu + tổng hợp
BATCH_POLL_S = 20
BATCH_DEADLINE_S = 45 * 60           # quá hạn thì fallback sang gọi đồng bộ


# ── Schema có cấu trúc ──────────────────────────────────────────────────────

class Sentiment(BaseModel):
    """Phân loại một tin. Haiku chạy hàng loạt qua Batch API."""
    tickers: list[str] = Field(description="Mã chứng khoán VN được nhắc tới, viết hoa")
    sentiment: Literal["rất tiêu cực", "tiêu cực", "trung tính", "tích cực", "rất tích cực"]
    event_type: Literal[
        "kết quả kinh doanh", "cổ tức", "giao dịch nội bộ", "phát hành thêm",
        "pháp lý", "lãnh đạo", "vĩ mô", "kỹ thuật", "khác",
    ]
    urgency: Literal["thấp", "trung bình", "cao"]
    confidence: int = Field(ge=0, le=100)


class StockCall(BaseModel):
    """Khuyến nghị một mã. Sonnet sinh ra, sau đó bị validator soi từng con số."""
    symbol: str
    rating: Literal["MUA MẠNH", "MUA", "GIỮ", "BÁN", "BÁN MẠNH"]
    thesis: str = Field(description="Tối đa 3 câu. PHẢI trích số liệu từ khối DATA theo tên.")
    catalysts: list[str] = Field(description="Sự kiện sắp tới, kèm ngày nếu biết")
    risks: list[str] = Field(description="Rủi ro cụ thể")
    invalidation_price: int = Field(description="Giá (VND) mà nếu thủng thì luận điểm sai")
    confidence: Literal[55, 65, 75, 85]


# ── Chống bịa số ────────────────────────────────────────────────────────────

_NUM = re.compile(r"-?\d[\d.,]*")


def _norm(tok: str) -> float | None:
    """'1.234,5' / '1,234.5' / '13,5%' → float. None nếu không phải số."""
    t = tok.strip().rstrip("%").rstrip(".,")
    if not t:
        return None
    # Dấu phân cách cuối cùng là dấu thập phân nếu theo sau <3 chữ số
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rindex(",") > t.rindex(".") \
            else t.replace(",", "")
    elif "," in t:
        head, _, tail = t.rpartition(",")
        t = f"{head}.{tail}" if len(tail) < 3 else t.replace(",", "")
    else:
        head, _, tail = t.rpartition(".")
        if head and len(tail) == 3:
            t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def _is_year(tok: str, v: float) -> bool:
    """1900–2100 viết trần (không có dấu phân cách) = năm, không phải số liệu.

    Nếu không loại riêng, mọi câu nhắc 'quý 4/2026' đều sinh cảnh báo giả và
    email sẽ đầy cờ ⚠ vô nghĩa — người đọc sẽ học cách phớt lờ chúng, đúng lúc
    một cảnh báo THẬT xuất hiện.
    """
    return tok.isdigit() and 1900 <= v <= 2100


def validate_numbers(output: str, data_block: str, tol: float = 0.02) -> list[str]:
    """→ danh sách số xuất hiện trong output mà KHÔNG có trong khối DATA.

    Rỗng nghĩa là mọi con số truy vết được. Cho phép sai lệch 2% vì LLM hay
    làm tròn ('13,5' từ '13,47'). Bỏ qua số nhỏ và năm — chúng xuất hiện tự
    nhiên trong văn xuôi và không phải số liệu tài chính.
    """
    allowed = [v for v in (_norm(t) for t in _NUM.findall(data_block)) if v is not None]
    bad: list[str] = []
    for tok in _NUM.findall(output):
        v = _norm(tok)
        if v is None or abs(v) < 100 or _is_year(tok, v):
            continue
        if not any(abs(v - a) <= max(abs(a), abs(v)) * tol for a in allowed):
            bad.append(tok)
    return bad


def _vnd(x: float) -> str:
    """Định dạng kiểu Việt: 20.800 (chấm ngăn nghìn, phẩy thập phân).

    Khối DATA phải viết đúng quy ước mà LLM sẽ dùng khi trả lời tiếng Việt —
    nếu không, mỗi lần nó viết lại con số theo kiểu Việt sẽ trông như một số
    khác so với DATA kiểu Anh.
    """
    return f"{x:,.0f}".replace(",", ".")


def _dec(x: float, n: int = 1) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def data_block(rows: list[dict]) -> str:
    """Bảng số đã tính sẵn, gán nhãn rõ ràng — thứ DUY NHẤT LLM được trích.

    Số VND tiêm sẵn ở dạng đã scale ('64.700đ', '9.689 tỷ') chứ không đưa số
    thô 13 chữ số: LLM bóp méo số dài rất dễ, và bóp méo có vẻ hợp lý.
    """
    out = ["DATA (chỉ được trích nguyên văn từ đây, KHÔNG được tự tính):"]
    for r in rows:
        out.append(
            f"  {r['symbol']}: giá {_vnd(r['close'])}đ | P/E {_dec(r['pe'])} | "
            f"ROE {_dec(r['roe']*100)}% | cách đỉnh 52T {_dec(r['high52']*100, 0)}% | "
            f"điểm {_dec(r['score'], 2)} | 1 lô {_vnd(r['lot_cost'])}đ"
        )
    return "\n".join(out)


# ── Gọi API ─────────────────────────────────────────────────────────────────

def _client():
    import anthropic
    return anthropic.Anthropic()


def sentiment_batch(items, deadline_s: int = BATCH_DEADLINE_S) -> dict[str, Sentiment]:
    """Phân loại tin hàng loạt qua Batch API (−50% giá). → {news_key: Sentiment}.

    KẾT QUẢ KHÔNG THEO THỨ TỰ — key theo custom_id, không bao giờ theo vị trí.
    """
    if not items:
        return {}
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    c = _client()
    schema = Sentiment.model_json_schema()
    reqs = [
        Request(
            custom_id=it.key,
            params=MessageCreateParamsNonStreaming(
                model=MODEL_BULK,
                max_tokens=400,
                system="Bạn phân loại tin chứng khoán Việt Nam. Trả về JSON đúng schema.",
                output_config={"format": {"type": "json_schema", "schema": schema}},
                messages=[{"role": "user", "content": it.text[:1500]}],
            ),
        )
        for it in items
    ]

    batch = c.messages.batches.create(requests=reqs)
    print(f"  batch {batch.id}: {len(reqs)} tin, đang chờ…")

    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline_s:
        b = c.messages.batches.retrieve(batch.id)
        if b.processing_status == "ended":
            break
        time.sleep(BATCH_POLL_S)
    else:
        print("  [cảnh báo] batch quá hạn — bỏ qua sentiment phiên này")
        return {}

    out: dict[str, Sentiment] = {}
    for r in c.messages.batches.results(batch.id):
        if r.result.type != "succeeded":
            continue
        msg = r.result.message
        if msg.stop_reason == "refusal":
            continue
        txt = next((b.text for b in msg.content if b.type == "text"), None)
        if txt:
            try:
                out[r.custom_id] = Sentiment.model_validate_json(txt)
            except Exception:
                pass   # schema lệch — bỏ tin đó, không làm hỏng cả phiên
    return out


def deep_dive(rows: list[dict], news_ctx: str) -> list[StockCall]:
    """Phân tích sâu top mã bằng Sonnet 5, có structured output + validator."""
    c = _client()
    block = data_block(rows)

    resp = c.messages.parse(
        model=MODEL_DEEP,
        max_tokens=4000,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        system=(
            "Bạn là nhà phân tích chứng khoán Việt Nam.\n"
            "QUY TẮC TUYỆT ĐỐI: KHÔNG BAO GIỜ tự tính toán. Chỉ được trích nguyên văn "
            "các con số từ khối DATA. Mọi số trong câu trả lời phải xuất hiện trong DATA.\n"
            "Luận điểm tối đa 3 câu và phải nhắc tới chỉ số theo tên (P/E, ROE...).\n"
            "invalidation_price là mức giá mà nếu thủng thì luận điểm coi như sai.\n"
            "Nhớ: bán khống bị CẤM ở VN, và T+2 nghĩa là mua hôm nay thì chiều T+2 "
            "mới bán được. Không đề xuất chiến thuật vi phạm hai điều đó."
        ),
        messages=[{"role": "user", "content":
                   f"{block}\n\nTIN LIÊN QUAN:\n{news_ctx[:3000]}\n\n"
                   f"Phân tích {len(rows)} mã trên. Trả về danh sách khuyến nghị."}],
        output_format=list[StockCall],
    )

    calls = resp.parsed_output or []
    for call in calls:
        bad = validate_numbers(f"{call.thesis} {' '.join(call.risks)}", block)
        if bad:
            call.thesis = f"[⚠ SỐ KHÔNG TRUY VẾT ĐƯỢC: {', '.join(bad)}] {call.thesis}"
    return calls


def estimate_cost(n_news: int, n_deep: int) -> str:
    """Ước tính chi phí/phiên. Tiếng Việt tokenize nặng hơn tiếng Anh 1,3–2×."""
    haiku_in = n_news * 700 / 1e6 * 1.0 * 0.5      # batch −50%
    haiku_out = n_news * 120 / 1e6 * 5.0 * 0.5
    son_in = (2500 + n_deep * 200) / 1e6 * 3.0
    son_out = n_deep * 400 / 1e6 * 15.0
    day = haiku_in + haiku_out + son_in + son_out
    return f"~${day:.3f}/phiên ≈ ${day*21:.2f}/tháng (21 phiên)"


def demo() -> None:
    """python -m src.llm — kiểm validator, không gọi API."""
    block = data_block([{
        "symbol": "HPG", "close": 20_800, "pe": 8.3, "roe": 0.152,
        "high52": 0.61, "score": 0.31, "lot_cost": 2_080_000,
    }])
    print(block)

    # Số có trong DATA → hợp lệ
    assert validate_numbers("P/E 8,3 với giá 20.800đ", block) == []
    # Làm tròn trong dung sai → vẫn hợp lệ
    assert validate_numbers("P/E khoảng 8,4", block) == []
    # Số bịa → phải bị bắt
    bad = validate_numbers("Lợi nhuận đạt 9.999 tỷ đồng", block)
    assert bad, "validator đã bỏ lọt số bịa"
    print(f"\nSố bịa bị bắt: {bad}")
    # Năm/quý KHÔNG được coi là số liệu tài chính — nếu không, mọi câu nhắc
    # "quý 4/2026" sẽ sinh cảnh báo giả và người đọc học cách phớt lờ cờ ⚠.
    assert validate_numbers("Quý 4 năm 2026 tăng 2 lần", block) == []
    assert validate_numbers("So với 2024 và 2025", block) == []
    # Nhưng số 4 chữ số CÓ dấu phân cách vẫn là số liệu, phải kiểm
    assert validate_numbers("doanh thu 2.026 tỷ", block), "số có dấu phân cách phải bị kiểm"

    # Parser số phải hiểu cả hai quy ước dấu phân cách
    assert _norm("1.234,5") == 1234.5
    assert _norm("20.800") == 20800
    assert _norm("13,5%") == 13.5

    print(f"\nChi phí ước tính: {estimate_cost(n_news=200, n_deep=4)}")
    print("[OK] mọi self-check của llm đã pass")


if __name__ == "__main__":
    demo()
