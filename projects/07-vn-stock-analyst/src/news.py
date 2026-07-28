"""Thu thập tin tức + tripwire từ khóa.

Bốn nguồn RSS đã verify (ARCHITECTURE §2). Feed Vietstock giao-dich-noi-bo /
co-tuc / niem-yet thay cho API công bố thông tin HOSE/HNX vốn KHÔNG tồn tại.

TRIPWIRE chạy TRƯỚC LLM và độc lập với nó: các từ khóa dưới đây báo hiệu sự kiện
có thể xóa sổ một khoản đầu tư trong vài phiên. Nếu chờ LLM phân loại rồi mới
cảnh báo, một lần LLM đọc sai là mất cảnh báo. Nên tin dính tripwire luôn vào
mục rủi ro của email, bất kể LLM nói gì.

Chạy:  python -m src.news
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime

import feedparser

FEEDS = [
    # (nhãn, url, tầng tin cậy) — tầng: disclosure > press > forum
    ("CafeF-CK", "https://cafef.vn/thi-truong-chung-khoan.rss", "press"),
    ("CafeF-DN", "https://cafef.vn/doanh-nghiep.rss", "press"),
    ("Vietstock-CP", "https://vietstock.vn/830/chung-khoan-co-phieu.rss", "press"),
    ("Vietstock-GDNB", "https://vietstock.vn/785/giao-dich-noi-bo.rss", "disclosure"),
    ("Vietstock-CT", "https://vietstock.vn/738/co-tuc.rss", "disclosure"),
    ("VnEconomy", "https://vneconomy.vn/chung-khoan.rss", "press"),
]

# Từ khóa báo động. Mỗi cụm ở đây tương ứng một sự kiện đã từng làm nhà đầu tư
# cá nhân mất phần lớn vốn trong vài phiên.
TRIPWIRE = {
    "giải chấp": "bán giải chấp — áp lực bán mạnh",
    "call margin": "call margin — áp lực bán mạnh",
    "khởi tố": "khởi tố — rủi ro pháp lý",
    "bắt tạm giam": "bắt tạm giam lãnh đạo",
    "hủy niêm yết": "hủy niêm yết",
    "đình chỉ giao dịch": "đình chỉ giao dịch",
    "thao túng": "thao túng giá",
    "kiểm soát đặc biệt": "diện kiểm soát đặc biệt",
    "cảnh báo": "diện cảnh báo",
    "vỡ nợ": "vỡ nợ",
    "chậm thanh toán": "chậm thanh toán trái phiếu",
    "từ nhiệm": "lãnh đạo từ nhiệm",
    "bán toàn bộ": "cổ đông lớn thoái vốn",
}

TICKER_RE = re.compile(r"\b([A-Z]{3})\b")


@dataclass
class NewsItem:
    source: str
    tier: str
    title: str
    summary: str
    link: str
    published: str
    tickers: list[str] = field(default_factory=list)
    tripwire: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        """Dedup theo URL chuẩn hóa + hash tiêu đề (cùng tin đăng lại nhiều nơi)."""
        t = re.sub(r"\W+", "", self.title.lower())[:80]
        return hashlib.sha1(t.encode()).hexdigest()[:16]

    @property
    def text(self) -> str:
        return f"{self.title}. {self.summary}"


def _tickers(text: str, universe: set[str]) -> list[str]:
    """Chỉ nhận mã nằm trong universe — tránh bắt nhầm 'USD', 'GDP', 'CEO'."""
    return sorted({m for m in TICKER_RE.findall(text) if m in universe})


def _tripwire_hits(text: str) -> list[str]:
    low = text.lower()
    return sorted({label for kw, label in TRIPWIRE.items() if kw in low})


def collect(universe: set[str], limit_per_feed: int = 40) -> list[NewsItem]:
    """Poll mọi feed, dedup, gắn mã và cờ tripwire.

    Một feed hỏng không được làm sập cả pipeline — tin tức là đầu vào phụ trợ,
    khác với giá và BCTC (những thứ thiếu thì phải dừng hẳn).
    """
    seen: set[str] = set()
    out: list[NewsItem] = []

    for name, url, tier in FEEDS:
        try:
            parsed = feedparser.parse(url)
        except Exception as e:
            print(f"  [bỏ qua] feed {name}: {type(e).__name__}: {e}")
            continue
        if getattr(parsed, "bozo", 0) and not parsed.entries:
            print(f"  [bỏ qua] feed {name}: không parse được")
            continue

        for e in parsed.entries[:limit_per_feed]:
            title = (e.get("title") or "").strip()
            if not title:
                continue
            summary = re.sub(r"<[^>]+>", "", e.get("summary", "") or "").strip()
            item = NewsItem(
                source=name, tier=tier, title=title, summary=summary[:400],
                link=e.get("link", ""), published=str(e.get("published", "")),
            )
            if item.key in seen:
                continue
            seen.add(item.key)
            item.tickers = _tickers(item.text, universe)
            item.tripwire = _tripwire_hits(item.text)
            out.append(item)

    return out


def risk_alerts(items: list[NewsItem]) -> list[NewsItem]:
    """Tin dính tripwire — vào thẳng mục cảnh báo, không qua LLM."""
    return [i for i in items if i.tripwire]


def demo() -> None:
    """python -m src.news"""
    from .datasource import vn30_symbols

    universe = set(vn30_symbols())
    print(f"Universe {len(universe)} mã. Đang poll {len(FEEDS)} feed…\n")
    items = collect(universe)
    assert items, "không lấy được tin nào — kiểm tra mạng hoặc feed đã chết"

    tagged = [i for i in items if i.tickers]
    alerts = risk_alerts(items)

    print(f"Tổng tin (đã dedup) : {len(items)}")
    print(f"Có gắn mã VN30      : {len(tagged)}")
    print(f"Dính tripwire       : {len(alerts)}")

    if tagged:
        print("\n── Tin có gắn mã ──")
        for i in tagged[:8]:
            print(f"  [{','.join(i.tickers)}] {i.title[:78]}")
    if alerts:
        print("\n── ⚠ CẢNH BÁO RỦI RO ──")
        for i in alerts[:8]:
            print(f"  [{'/'.join(i.tripwire)}] {i.title[:70]}")

    # Tripwire phải bắt được cụm từ nguy hiểm dù viết hoa/thường khác nhau
    probe = NewsItem("t", "press", "CTCP X bị KHỞI TỐ vì thao túng giá", "", "", "")
    probe.tripwire = _tripwire_hits(probe.text)
    assert "khởi tố — rủi ro pháp lý" in probe.tripwire, probe.tripwire
    assert "thao túng giá" in probe.tripwire, probe.tripwire

    # Không được bắt nhầm từ viết hoa 3 chữ không phải mã
    assert _tickers("Tăng trưởng GDP và USD hôm nay", universe) == []
    print("\n[OK] mọi self-check của news đã pass")


if __name__ == "__main__":
    demo()
