"""Sổ ghi khuyến nghị + tự chấm điểm. Đây là cơ chế "học" DUY NHẤT được xây.

Vì sao quan trọng hơn phần LLM: một hệ thống nói "độ tự tin 85%" mà chưa từng
kiểm chứng 85% đó thì con số ấy vô nghĩa. Sổ này biến nó thành số đo được.

Ba quy tắc chống tự lừa:
  1. Ghi MỌI rating, kể cả GIỮ. Chỉ chấm mã đã mua = survivorship bias.
  2. Chấm theo LỢI NHUẬN VƯỢT VN-INDEX, không phải lãi tuyệt đối. Thị trường
     tăng 10% mà mã tăng 3% là DỰ ĐOÁN SAI, dù tài khoản vẫn xanh.
  3. Hiển thị "chưa hiệu chỉnh" tới khi có ≥50 mẫu mỗi bucket. Dưới ngưỡng đó
     tỉ lệ đúng chỉ là nhiễu.

Đổi model → reset lịch sử hiệu chỉnh (ledger version theo model_id).

Chạy:  python -m src.ledger
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "ledger.db"
HORIZON_SESSIONS = 10          # chấm sau 10 phiên
MIN_SAMPLES_PER_BUCKET = 50    # dưới ngưỡng này: "chưa hiệu chỉnh"

SCHEMA = """
CREATE TABLE IF NOT EXISTS calls (
    id            INTEGER PRIMARY KEY,
    date          TEXT NOT NULL,
    symbol        TEXT NOT NULL,
    rating        TEXT NOT NULL,
    confidence    INTEGER NOT NULL,
    entry_price   INTEGER NOT NULL,
    index_at_call REAL,
    thesis_hash   TEXT,
    model_id      TEXT NOT NULL,
    resolved_date TEXT,
    exit_price    INTEGER,
    index_at_exit REAL,
    excess_return REAL,
    correct       INTEGER,
    UNIQUE(date, symbol, model_id)
);
"""

# Rating → kỳ vọng vượt chỉ số. GIỮ đúng khi mã đi sát chỉ số (±3%).
_BAND = 0.03


@dataclass
class Scorecard:
    n: int
    hit_rate: float | None
    brier: float | None
    calibrated: bool
    by_bucket: dict[int, tuple[int, float]]

    def summary(self) -> str:
        if not self.n:
            return "Chưa có dự đoán nào được chấm."
        hr = f"{self.hit_rate*100:.0f}%" if self.hit_rate is not None else "—"
        br = f"{self.brier:.3f}" if self.brier is not None else "—"
        tag = "" if self.calibrated else "  (CHƯA HIỆU CHỈNH — cần ≥50 mẫu/bucket)"
        return f"{self.n} dự đoán đã chấm · đúng {hr} · Brier {br}{tag}"


def _conn() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    return c


def record(d: date, symbol: str, rating: str, confidence: int,
           entry_price: int, index_level: float, thesis_hash: str,
           model_id: str) -> None:
    """Ghi một khuyến nghị. Ghi CẢ rating GIỮ — bỏ GIỮ là survivorship bias."""
    with _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO calls "
            "(date,symbol,rating,confidence,entry_price,index_at_call,thesis_hash,model_id)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (d.isoformat(), symbol, rating, confidence, entry_price,
             index_level, thesis_hash, model_id),
        )


def _was_correct(rating: str, excess: float) -> bool:
    """Đúng/sai so với LỢI NHUẬN VƯỢT CHỈ SỐ, không phải lãi tuyệt đối."""
    if rating in ("MUA MẠNH", "MUA"):
        return excess > _BAND
    if rating in ("BÁN MẠNH", "BÁN"):
        return excess < -_BAND
    return abs(excess) <= _BAND      # GIỮ: đi sát chỉ số là đúng


def resolve(symbol_prices: dict[str, int], index_level: float, d: date) -> int:
    """Chấm mọi dự đoán đã đủ 10 phiên. → số dòng vừa chấm."""
    with _conn() as c:
        rows = c.execute(
            "SELECT id,date,symbol,rating,entry_price,index_at_call FROM calls "
            "WHERE resolved_date IS NULL"
        ).fetchall()

        n = 0
        for cid, cdate, sym, rating, entry, idx0 in rows:
            if sym not in symbol_prices or not idx0:
                continue
            if _sessions_between(date.fromisoformat(cdate), d) < HORIZON_SESSIONS:
                continue
            exit_p = symbol_prices[sym]
            stock_ret = exit_p / entry - 1
            index_ret = index_level / idx0 - 1
            excess = stock_ret - index_ret
            c.execute(
                "UPDATE calls SET resolved_date=?,exit_price=?,index_at_exit=?,"
                "excess_return=?,correct=? WHERE id=?",
                (d.isoformat(), exit_p, index_level, excess,
                 int(_was_correct(rating, excess)), cid),
            )
            n += 1
    return n


def _sessions_between(a: date, b: date) -> int:
    """Xấp xỉ số phiên bằng ngày làm việc (chưa trừ lễ)."""
    from datetime import timedelta
    n, cur = 0, a
    while cur < b:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            n += 1
    return n


def scorecard(model_id: str | None = None) -> Scorecard:
    with _conn() as c:
        q = "SELECT confidence,correct FROM calls WHERE correct IS NOT NULL"
        args: tuple = ()
        if model_id:
            q += " AND model_id=?"
            args = (model_id,)
        rows = c.execute(q, args).fetchall()

    if not rows:
        return Scorecard(0, None, None, False, {})

    hit = sum(r[1] for r in rows) / len(rows)
    # Brier: (độ tự tin đã quy về 0-1 − kết quả)². Thấp hơn = hiệu chỉnh tốt hơn.
    brier = sum((conf / 100 - corr) ** 2 for conf, corr in rows) / len(rows)

    buckets: dict[int, list[int]] = {}
    for conf, corr in rows:
        buckets.setdefault(conf, []).append(corr)
    by_bucket = {k: (len(v), sum(v) / len(v)) for k, v in sorted(buckets.items())}
    calibrated = all(n >= MIN_SAMPLES_PER_BUCKET for n, _ in by_bucket.values())

    return Scorecard(len(rows), hit, brier, calibrated, by_bucket)


def calibration_note(model_id: str | None = None, max_chars: int = 500) -> str:
    """Khối hiệu chỉnh tiêm vào system prompt — vòng phản hồi duy nhất."""
    sc = scorecard(model_id)
    if not sc.calibrated:
        return ""
    lines = []
    for conf, (n, actual) in sc.by_bucket.items():
        gap = actual * 100 - conf
        if abs(gap) >= 8:
            verb = "quá tự tin" if gap < 0 else "quá dè dặt"
            lines.append(f"ở mức {conf}% bạn {verb} (thực tế đúng {actual*100:.0f}%, n={n})")
    return ("HIỆU CHỈNH TỪ LỊCH SỬ: " + "; ".join(lines))[:max_chars] if lines else ""


def demo() -> None:
    """python -m src.ledger — dùng DB tạm, không đụng dữ liệu thật."""
    global DB
    import tempfile
    from datetime import timedelta
    DB = Path(tempfile.mkdtemp()) / "t.db"

    d0 = date(2026, 7, 1)
    d1 = d0 + timedelta(days=20)          # >10 phiên
    record(d0, "HPG", "MUA", 75, 20_000, 1200.0, "h1", "m1")
    record(d0, "FPT", "GIỮ", 65, 60_000, 1200.0, "h2", "m1")
    record(d0, "SSI", "BÁN", 75, 25_000, 1200.0, "h3", "m1")

    # Chỉ số +4%. HPG +10% (vượt +6% → MUA đúng), FPT +4% (sát chỉ số → GIỮ đúng),
    # SSI +12% (vượt +8% → BÁN sai).
    n = resolve({"HPG": 22_000, "FPT": 62_400, "SSI": 28_000}, 1248.0, d1)
    assert n == 3, n

    sc = scorecard()
    print(sc.summary())
    for conf, (cnt, acc) in sc.by_bucket.items():
        print(f"  bucket {conf}%: n={cnt}, đúng {acc*100:.0f}%")

    assert sc.n == 3
    assert abs(sc.hit_rate - 2 / 3) < 1e-9, sc.hit_rate
    assert not sc.calibrated, "3 mẫu mà báo đã hiệu chỉnh là sai"

    # Lãi tuyệt đối KHÔNG được coi là đúng nếu thua chỉ số
    assert not _was_correct("MUA", 0.01), "mã tăng nhưng thua chỉ số phải tính là SAI"
    assert _was_correct("GIỮ", 0.0)
    assert _was_correct("BÁN", -0.10)

    assert calibration_note() == "", "chưa đủ mẫu thì không được tiêm hiệu chỉnh"
    print("\n[OK] mọi self-check của ledger đã pass")


if __name__ == "__main__":
    demo()
