# ARCHITECTURE — vn-stock-analyst

Mọi quyết định dưới đây dựa trên facts đã verify trong [research/data/vn-stock-analyst-research.json](../../research/data/vn-stock-analyst-research.json). Mục có gắn **⚠ CẦN VERIFY** là chưa chắc chắn, kèm bước kiểm tra cụ thể.

---

## 1. Sơ đồ luồng

```
                     GitHub Actions cron '37 11 * * 1-5'  (18:37 giờ VN)
                                      │
        ┌─────────────────────────────┼──────────────────────────────┐
        ▼                             ▼                              ▼
   ingest_prices              ingest_fundamentals              ingest_news
   CafeF zip (toàn TT)        vnstock VCI (quý, VAS)           4 RSS feeds
   vnstock VCI (điều chỉnh)   ratios, sự kiện DN               dedup + tripwire
        │                             │                              │
        └─────────────┬───────────────┘                              │
                      ▼                                              ▼
              factor_engine  (Python tính TOÀN BỘ số)        sentiment (Haiku, Batch)
              6 factor → z-score composite                   {tickers, sentiment,
              lọc thanh khoản, loại RES/CTR/SUS               event_type, urgency}
                      │                                              │
                      └──────────────┬───────────────────────────────┘
                                     ▼
                            DATA block (bảng số đã tính)
                                     │
                                     ▼
                      deep_dive  (Sonnet 5, Batch, 3-5 mã)
                      structured output → Pydantic
                                     │
                                     ▼
                      number_validator  ← từ chối số không có trong input
                                     │
                      ┌──────────────┴──────────────┐
                      ▼                             ▼
              ledger (SQLite, commit)         email (Gmail SMTP)
                      │
                      ▼
              weekly_score job → Brier/hit-rate → calibration block → prompt
```

## 2. Quyết định stack

| Lớp | Chọn | Vì sao (facts đã verify) |
|---|---|---|
| **Giá EOD toàn TT** | CafeF zip hằng ngày | HEAD 200, ~49,5MB, không auth, 1 request thay vì 1.600. **Giá thô** → chỉ lọc thanh khoản |
| **Giá điều chỉnh + fundamentals** | `vnstock` v4, nguồn **VCI** | Gói free duy nhất có đủ: OHLCV điều chỉnh, BCTC quý tới 2026-Q1, ratios, sự kiện DN, VN30/HNX30, room ngoại. Tier đăng ký free = 60 req/phút |
| **Fallback giá** | VNDIRECT dchart, DNSE Entrade | Cả hai verify 200 hôm nay, không auth, shape UDF giống nhau → adapter drop-in |
| **Escape hatch chính thức** | SSI FastConnect Data | API broker chính thức duy nhất, có hợp đồng. Mở TK SSI tuần 1 |
| **KHÔNG dùng** | ~~TCBS API~~ | **Đã chết** — Cloudflare JS challenge, kể cả từ IP VN. vnstock v4 đã bỏ hẳn module này |
| **KHÔNG dùng** | ~~Fireant~~ | Token Bearer lấy lén từ session web, xoay bất cứ lúc nào — không hợp hệ thống chạy không người trông |
| **Tin tức** | 4 RSS: CafeF ×2, Vietstock ×4, VnEconomy | Verify 200 từ hạ tầng US. Feed Vietstock `giao-dich-noi-bo`/`co-tuc`/`niem-yet` **thay cho API công bố thông tin HOSE/HNX vốn không tồn tại** |
| **Sentiment** | **LLM (Haiku 4.5)**, không phải PhoBERT | Không có model finance tiếng Việt nào được bảo trì; PhoBERT lệch domain (e-commerce) và không trích được mã/sự kiện |
| **LLM deep-dive** | Sonnet 5 qua Batch API | −50% giá. Haiku cho bulk, Sonnet cho 3–5 phân tích sâu + tổng hợp |
| **Hạ tầng** | GitHub Actions, private repo | $0. ~300 phút/tháng trong 2.000 phút free. Commit kết quả mỗi ngày → vừa là lịch sử, vừa giữ workflow không bị tự tắt |
| **Email** | Gmail SMTP app password, tự gửi mình | Deliverability hoàn hảo, không cấu hình DNS |
| **KHÔNG dùng** | ~~Cloudflare Workers~~ | Free tier 10ms CPU — verify là không dùng được |
| **Backtest** | pandas thuần | Không framework nào mô hình hóa microstructure VN (T+2.5, biên độ, lô 100) — phải tự code |

**Fallback ladder (đã chốt, không bàn lại):** GHA bị chặn → **Modal** ($30 credit/tháng ≈ $0 thật) → cần IP tĩnh → **Hetzner CX23** ~€4,50/tháng.

## 3. Cấu trúc code

```
vn-stock-analyst/
├── .github/workflows/
│   ├── smoke-test.yml        # ⚠ CHẠY ĐẦU TIÊN — cổng gác
│   ├── daily.yml             # cron '37 11 * * 1-5'
│   └── weekly-score.yml      # chấm điểm dự đoán
├── config/
│   ├── market_rules.yaml     # luật TT VN, có gắn ngày hiệu lực
│   └── watchlist.yaml
├── src/
│   ├── datasource.py         # ★ MỌI truy cập dữ liệu qua đây (NFR-4)
│   ├── ingest/  prices.py · fundamentals.py · news.py
│   ├── signals/ factors.py · composite.py
│   ├── llm/     sentiment.py · deep_dive.py · schemas.py · validator.py
│   ├── ledger.py             # SQLite: ghi + chấm điểm
│   └── email_render.py
├── data/                     # commit về repo mỗi ngày
│   ├── ledger.db
│   └── signals/YYYY-MM-DD.json
└── tests/
```

## 4. `market_rules.yaml` — luật thị trường mã hóa cứng

Mọi mục có `source_url` + `verified_date`. **Task tái kiểm tra hằng quý** — 2026–2028 là giai đoạn thay đổi quy định mạnh nhất lịch sử TTCK VN (pilot intraday/bán khống, CCP Q1/2027, nghị định TNCN, FTSE 21/09/2026).

Năm ràng buộc hệ thống **bắt buộc** ép trong code:

1. **T+2.5** — không khuyến nghị nào được giả định thoát trước **T+2 13:00** giờ VN.
2. **Nhận biết trần/sàn** — mã đóng cửa ở giá trần/sàn phải gắn cờ *"lệnh BÁN có thể không khớp nhiều ngày"*. **VN không có ngắt mạch, chỉ có biên độ ±7% (HOSE) / ±10% (HNX) / ±15% (UPCoM)** → sàn có thể kéo dài nhiều phiên liên tiếp.
3. **Ma sát khứ hồi** — thuế bán 0,1% + 2× phí môi giới trừ vào mọi tính toán lợi nhuận kỳ vọng.
4. **Lô 100 + bước giá** — làm tròn mọi giá/khối lượng gợi ý.
5. **Loại cờ trạng thái** — RES/CTR/SUS không bao giờ xuất hiện trong khuyến nghị.

## 5. Giao thức chống bịa số (quan trọng nhất)

Bốn lớp, tất cả bắt buộc:

1. **Python tính mọi số** — ratio, tăng trưởng, z-score, size. LLM nhận một **bảng DATA** đã gán nhãn.
2. **System prompt cấm số học:** *"Never perform arithmetic. Only reference numbers verbatim from the DATA block."* — LLM sụp về gần 0% độ chính xác khi tính toán tài chính đa biến (arXiv 2511.21756).
3. **Validator hậu kiểm** — regex trích mọi số trong output LLM, assert nó tồn tại trong input (có sai số làm tròn). Lệch → retry 1 lần → vẫn lệch thì gắn cờ trong email.
4. **Số VND tiêm sẵn dạng đã scale** (`"1.234,6 tỷ VND"`) — không bao giờ đưa số thô 13 chữ số cho LLM.

Với tier PDF (tháng 2+): validate số học nội tại (subtotal cộng đúng; `270 = 100 + 200`; tổng tài sản = nợ + vốn CSH) **và** đối chiếu 3–5 con số đầu bảng với vnstock. Lệch → gắn cờ, **không tin cái nào**.

## 6. Điều phối LLM

**Giá đã verify:** Haiku 4.5 $1/$5 per MTok · Sonnet 5 $3/$15 (khuyến mãi $2/$10 tới 31/08/2026 — **lập ngân sách theo giá niêm yết, không phải giá KM**) · Batch API −50% · cache read ~0,1×.

- **Tier 1 — Haiku 4.5, Batch:** 100–500 tin/ngày sentiment + tóm tắt sàng lọc từng mã.
- **Tier 2 — Sonnet 5, Batch:** 3–5 phân tích sâu + 1 call tổng hợp soạn email.
- **Structured output:** `client.messages.parse()` + Pydantic. `rating` enum, thesis ≤3 câu **phải trích metric theo tên**, catalyst có ngày, rủi ro kèm **giá invalidation**, `confidence` bucket thô, `position_size_pct` **chọn từ options Python tính sẵn**. Luôn check `stop_reason` trước khi parse.
- **Prompt caching:** system prompt đóng băng (persona + luật TT + schema + few-shot) gắn `cache_control` ở block cuối; ngày/mã chỉ nằm trong user message.
  > ⚠ **Bẫy Haiku:** prefix cache tối thiểu của Haiku 4.5 là **4096 token** — phải pad prompt chung vượt 4096 hoặc chấp nhận chỉ tiết kiệm từ batch. Assert `usage.cache_read_input_tokens > 0` trong CI.
- **Lịch:** submit batch ~15:30 giờ VN (HOSE đóng 14:45), poll có deadline; chưa xong lúc 18:00 → fallback sang call đồng bộ **chỉ cho deep-dive + tổng hợp** (batch hiếm khi mất tới 24h).

**Chi phí ước tính: $8–15/tháng.** ⚠ CẦN VERIFY: chạy `count_tokens` trên 50 bài tiếng Việt thật + 1 BCTC trong tuần 1 — **tiếng Việt tokenize nặng hơn tiếng Anh 1,3–2×**.

## 7. Vòng tự chấm điểm

Đây là **cơ chế "học" duy nhất được xây** — bỏ hẳn fine-tuning.

```
Mỗi rating (kể cả GIỮ) → ledger.db
   {ngày, mã, rating, confidence, horizon, giá đóng, hash luận điểm, model_id}
                    │
   Job hằng tuần: chấm sau 10 phiên theo LỢI NHUẬN VƯỢT VN-INDEX
                    │
   Tính hit-rate + Brier score theo từng bucket confidence
                    │
   Sinh block hiệu chỉnh <500 token:
   "Bạn đang quá tự tin ở mức 85%; các lần sai tập trung ở nhóm X"
                    │
   Tiêm vào system prompt (sau phần prefix đã cache)
```

Quy tắc: chấm **mọi** rating kể cả GIỮ (chống survivorship). Hiển thị *"chưa hiệu chỉnh"* tới khi n≥50/bucket. **Đổi model → reset lịch sử hiệu chỉnh** (ledger version theo `model_id`).

## 8. Bố cục email

```
Tiêu đề: VN Daily — 2 MUA, 1 BÁN, 3 cảnh báo — 28/07

[1] BẢNG XẾP HẠNG        rating · Δ vs hôm qua · score · confidence · lý do 1 dòng
                          ↑ THAY ĐỔI LÊN ĐẦU (mã mới vào/ra, đổi rating)
[2] TOP 3 PHÂN TÍCH SÂU   ≤120 từ mỗi mã · số liệu · catalyst có ngày
                          · GIÁ INVALIDATION · gợi ý size
[3] CẢNH BÁO RỦI RO       mã trần/sàn · tripwire từ khóa · phá giá invalidation
[4] FOOTER                hit-rate & Brier 90 ngày · timestamp độ tươi TỪNG NGUỒN
                          · VN-Index · disclaimer
```

Disclaimer bắt buộc: *"Dùng cho mục đích cá nhân — không phải khuyến nghị đầu tư. Chia sẻ công khai cần giấy phép tư vấn của UBCKNN."*

## 9. Xử lý lỗi

**Nguyên tắc: thà không có email còn hơn email sai.**

| Sự cố | Xử lý |
|---|---|
| Nguồn dữ liệu chết/stale | **Fail job lớn tiếng** → GitHub gửi thông báo lỗi (kênh thứ 2). Không gửi email trên dữ liệu thiếu |
| LLM trả số không có trong input | Retry 1 lần → vẫn sai thì gắn cờ rõ trong email |
| Batch chưa xong lúc 18:00 | Fallback sang call đồng bộ cho deep-dive + tổng hợp |
| Gmail SMTP auth hỏng | Fail job → thông báo lỗi GitHub |
| CafeF zip thiếu (ngày nghỉ) | Bỏ qua — pattern URL phải bỏ cuối tuần/lễ |

## 10. Trạng thái verify

### ✅ Đã verify — chạy `smoke_test.py` từ IP dân dụng VN, 27/07/2026, 9/9 pass

| Nguồn | Kết quả |
|---|---|
| vnstock import | OK |
| vnstock VN30 constituents | 30 mã |
| vnstock OHLCV điều chỉnh (FPT) | 23 phiên |
| vnstock KQKD quý (FPT) | **4 quý** (2026-Q1..2025-Q2) |
| vnstock CĐKT quý (FPT) | **4 quý** (2026-Q1..2025-Q2) |
| vnstock `ratio()` | ⛔ **trả dữ liệu 2018 — KHÔNG DÙNG** |
| CafeF EOD zip toàn thị trường | phiên 24/07, 49,6 MB |
| VNDIRECT dchart (fallback) | 278 phiên |
| DNSE Entrade chart (fallback) | 278 phiên |
| RSS CafeF + Vietstock | HTTP 200, có `<item>` |

**Bốn đính chính quan trọng, tất cả phát hiện bằng cách chạy thật:**

1. **Trần 4 quý fundamentals — do chính vnstock in ra:** *"Phiên bản cộng đồng: Dữ liệu báo cáo tài chính giới hạn tối đa 4 kỳ."* Research đoán 8 quý, tôi từng ghi nhầm thành 54 quý (đếm 54 *chỉ tiêu* thành 54 *quý* — bảng bị transposed). **Sự thật là 4 quý.** Hệ quả cho §5: **E/P và ROE tính được** (TTM từ 4 quý), nhưng **PEAD KHÔNG tính được** — cần nhiều năm lịch sử bất ngờ lợi nhuận. PEAD phải chờ tier trả phí hoặc tự tích lũy dữ liệu theo thời gian.
2. **`Finance.ratio()` hỏng trên tier free** — trả về 2018-Q1..2018-Q4; `ratio(period='year')` còn trả 19 cột cùng nhãn '2018'. **Mọi chỉ số phải tự tính từ `income_statement` + `balance_sheet`**, không được lấy sẵn từ `ratio()`.
3. **Lệch đơn vị giá giữa hai endpoint:** `Quote.history()` trả **nghìn đồng** (FPT = 62.9), `Trading.price_board()` trả **đồng** (FPT = 64.700). Trộn hai nguồn mà không chuẩn hóa sẽ sai 1000 lần. `datasource.py` phải quy về **đồng nguyên** ở một chỗ duy nhất.
4. **Hai bài học code, đã sửa trong `smoke_test.py`:** file CafeF của phiên hôm nay chỉ lên **sau giờ đóng cửa** (thứ Hai 27/07 trả 404, phải lùi về thứ Sáu 24/07) — pipeline bắt buộc lùi dần, không được giả định file hôm nay tồn tại. Và endpoint UDF phải **parse JSON**: mảng `"t"` dài tới mức nuốt mất khóa `"c"` nếu chỉ kiểm tra chuỗi trên 2000 ký tự đầu.

### ⚠ Còn phải verify

| # | Việc | Cách kiểm | Nếu hỏng |
|---|---|---|---|
| 1 | **IP GHA có vào được endpoint VN?** *(rủi ro nền tảng lớn nhất — mới chỉ chứng minh từ IP VN)* | Chạy `.github/workflows/vn-stock-smoke-test.yml` từ tab Actions | → Modal → Hetzner/VPS VN |
| 2 | **Phiên bản vnstock chính xác** *(research mâu thuẫn 4.0.5 vs 4.0.4; bản local không có `__version__`)* | Bước `pip show vnstock` trong workflow | Pin chính xác; bỏ class `Vnstock` legacy (EOL 31/08/2026) |
| 3 | **Token count thật** | `count_tokens` trên 50 bài VN + 1 BCTC | Hiệu chỉnh lại ngân sách |
| 4 | **Chất lượng sentiment VN của Haiku** | Gán nhãn tay 50 tiêu đề, đo agreement | Nâng lên Sonnet cho sentiment |
| 5 | **SSI FastConnect kích hoạt thế nào** | Đăng ký + hỏi trực tiếp | — |
| 6 | **CafeF zip có bản giá điều chỉnh không** | Kiểm pattern URL biến thể | Suy ra điều chỉnh từ sự kiện DN vnstock |

---

## Bước tiếp theo

**Đúng một việc:** push repo lên GitHub rồi chạy workflow `vn-stock-smoke-test` từ tab Actions.

Nó trả lời câu hỏi quyết định toàn bộ kiến trúc — **IP datacenter US của GitHub có gọi được API chứng khoán VN không, hay bị Cloudflare chặn như TCBS đã bị.** Từ IP Việt Nam mọi thứ đã xanh; câu hỏi còn lại chỉ là địa lý.

- **Exit 0** → xây pipeline trên GitHub Actions, hạ tầng $0.
- **Exit 1** → chuyển Modal (~$0 với credit) hoặc VPS Việt Nam (~$5/tháng). Vẫn thừa ngân sách.

Mọi code pipeline chờ kết quả này.
