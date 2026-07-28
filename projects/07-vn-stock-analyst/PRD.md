# PRD — Trợ lý phân tích cổ phiếu Việt Nam tự động

**Tên mã:** `vn-stock-analyst` · **Người dùng:** 1 (bạn) · **Ngày:** 2026-07-27
**Nền tảng nghiên cứu:** [research/data/vn-stock-analyst-research.json](../../research/data/vn-stock-analyst-research.json) — 9 nhánh, 1,86 triệu token, đã live-test nguồn dữ liệu từ IP Việt Nam.

---

## 0. Đọc cái này trước — hệ thống này KHÔNG làm gì

Bạn nói bạn chưa nhiều kinh nghiệm, nên phần quan trọng nhất của tài liệu này là phần nói về **giới hạn**, không phải tính năng.

**Không mô hình nào dự đoán được giá cổ phiếu ngắn hạn một cách đáng tin cậy.** Đây không phải ý kiến — đây là kết luận nhất quán của mọi nghiên cứu nghiêm túc. Deep learning dự đoán giá (LSTM, transformer) **thất bại out-of-sample**; trần lý thuyết của mô hình ML tốt nhất ở Mỹ chỉ là ~0,3–0,4% R² hằng tháng, và biên độ giá ±7% của VN còn làm nó tệ hơn. **Hệ thống này sẽ không xây những thứ đó** (lý do đầy đủ ở §5).

Vậy nó làm được gì thật? **Kỷ luật và độ phủ.** Nó đọc 100% báo cáo tài chính không sót, không FOMO, không hoảng loạn, xếp hạng theo các factor *đã được kiểm chứng riêng cho thị trường VN*, và cảnh báo rủi ro trước khi bạn kịp phạm sai lầm. Đó là lợi thế thật của máy so với một nhà đầu tư cá nhân — không phải quả cầu tiên tri.

**Kỳ vọng thu nhập được phép có, và là con số duy nhất được ghi trong tài liệu này:**

> **+2 đến +5%/năm so với VN-Index**, kèm toàn bộ biến động thị trường ~20–25%/năm. Information Ratio 0,2–0,5.

Mọi con số "70%/126% lợi nhuận" bạn thấy trong các paper LLM-trading là **trước chi phí, ở thị trường Mỹ, và nhiễm lookahead** — bị **cấm** xuất hiện trong hệ thống này. Nếu năm đầu bạn thắng VN-Index 3–4 điểm phần trăm, hệ thống đã thành công rực rỡ.

**Và tuyệt đối không tự đặt lệnh.** Chỉ phân tích + email. Con người quyết định mọi giao dịch.

---

## 1. Vấn đề & mục tiêu

**Vấn đề:** Một nhà đầu tư cá nhân ở VN không thể mỗi ngày đọc hết báo cáo tài chính của 100+ mã, theo dõi tin tức 4 nguồn, tính lại factor score, và giữ kỷ luật cảm xúc. Kết quả: quyết định theo tin đồn, mua đuổi, bán hoảng.

**Mục tiêu:** Một pipeline chạy hằng ngày sau giờ đóng cửa, tự làm toàn bộ việc đó, gửi vào Gmail của bạn **một email đọc trong 5 phút**: bảng xếp hạng MUA/BÁN/GIỮ, luận điểm ngắn, catalyst, rủi ro kèm giá invalidation, độ tự tin, gợi ý size, và cảnh báo rủi ro nóng.

**Không mục tiêu (v1):** tự giao dịch, dự đoán giá intraday, bán cho người khác, short, phái sinh.

## 2. Người dùng & ràng buộc

| | |
|---|---|
| Người dùng | 1 — kỹ sư AI/ML, giỏi Python/TS, **ít kinh nghiệm tài chính** |
| Email đích | dangle16585@gmail.com (Gmail tự gửi cho chính mình) |
| Universe | VN30 + HNX30 + watchlist cá nhân; sàng lọc rộng toàn thị trường HOSE/HNX trên ngưỡng thanh khoản |
| Nhịp chạy | Hằng ngày, EOD (sau 14:45 giờ VN), T2–T6 |
| Hạ tầng | **Bắt buộc không phụ thuộc máy cá nhân** — chạy trên cloud, máy tắt vẫn chạy |
| Ngân sách | **< $30/tháng** tổng (LLM + hạ tầng). Kỳ vọng thực: ~$13/tháng |
| Pháp lý | Phân tích cá nhân hợp pháp ở VN. **Chia sẻ khuyến nghị công khai cần giấy phép tư vấn của UBCKNN** — email phải có disclaimer |

## 3. Yêu cầu chức năng

### 3.1 Thu thập dữ liệu (mỗi ngày)
- **FR-1** Tải 1 file zip EOD toàn thị trường của CafeF (đã verify 200, ~50MB, không auth) → lọc universe theo thanh khoản. Giá CafeF là **giá thô chưa điều chỉnh** — chỉ dùng lọc thanh khoản, **không** dùng tính lợi nhuận.
- **FR-2** Với ~60–100 mã sống sót: lấy OHLCV **đã điều chỉnh**, fundamentals quý (VAS), tỉ số, sự kiện doanh nghiệp/ngày GDKHQ, room ngoại + dòng tiền ngoại qua `vnstock` v4 (nguồn VCI, tier free 60 req/phút).
- **FR-3** Cờ trạng thái (RES/CTR/SUS) → loại khỏi khuyến nghị.
- **FR-4** Nếu bất kỳ nguồn nào chết/stale → **fail lớn tiếng** (job Actions báo lỗi), **không** gửi email trên dữ liệu thiếu.

### 3.2 Tín hiệu định lượng (§5 chi tiết)
- **FR-5** Tính composite z-score 6 factor có bằng chứng riêng cho VN. Python tính **toàn bộ số**.
- **FR-6** Mã hóa luật thị trường VN trong `market_rules.yaml` có gắn ngày hiệu lực (biên độ, T+2.5, lô 100, thuế bán 0,1%, cờ trạng thái).

### 3.3 Tin tức & sentiment
- **FR-7** Poll 4 nguồn RSS đã verify (CafeF, Vietstock gồm feed công bố thông tin, VnEconomy). Dedup theo URL + hash tiêu đề.
- **FR-8** **Tripwire từ khóa tiếng Việt** (giải chấp, call margin, khởi tố, bắt tạm giam, hủy niêm yết, thao túng, đình chỉ giao dịch...) chạy **trước** LLM → đẩy thẳng vào mục cảnh báo rủi ro bất kể LLM nói gì.
- **FR-9** Sentiment bằng **LLM (Haiku 4.5, Batch API)**, không dùng model NLP riêng — không có model finance tiếng Việt nào được bảo trì. Output có cấu trúc: `{tickers[], sentiment, event_type, urgency, confidence}`.

### 3.4 Phân tích sâu bằng LLM
- **FR-10** 3–5 mã top mỗi ngày: 1 call Sonnet 5 (Batch) sinh luận điểm ≤3 câu **phải trích số từ khối DATA đã tính sẵn**, catalyst có ngày, rủi ro kèm **giá invalidation**, rating enum, confidence bucket (55/65/75/85).
- **FR-11** **Chống bịa số (cứng):** system prompt cấm LLM làm toán; validator hậu kiểm trích mọi số trong output và assert nó tồn tại trong input — sai thì retry 1 lần rồi flag.
- **FR-12** (Tháng 2+) Đọc PDF BCTC gốc cho top candidate, trích theo Mã số Thông tư 200, validate số học + đối chiếu vnstock. Bắt red flag (phải thu tăng bất thường, thu nhập khác chiếm tỉ trọng lớn, ý kiến kiểm toán).

### 3.5 Email
- **FR-13** Email HTML gửi qua Gmail SMTP (app password, tự gửi cho mình). Tiêu đề dạng `VN Daily — 2 MUA, 1 BÁN, 3 cảnh báo — 28/07`.
- **FR-14** Bố cục: bảng xếp hạng (rating, Δ so hôm qua, score, confidence, lý do 1 dòng, **thay đổi lên đầu**) → top-3 phân tích sâu ≤120 từ → cảnh báo rủi ro → footer (hit-rate/Brier 90 ngày, timestamp độ tươi từng nguồn, mức VN-Index, disclaimer).

### 3.6 Tự chấm điểm (điểm khác biệt cốt lõi)
- **FR-15** Mọi rating (kể cả GIỮ) ghi vào sổ SQLite trong repo: `{ngày, mã, rating, confidence, horizon, giá đóng cửa, hash luận điểm}`.
- **FR-16** Job hằng tuần chấm dự đoán sau 10 phiên theo **lợi nhuận vượt VN-Index**, tính hit-rate + Brier theo từng bucket confidence, tiêm block hiệu chỉnh <500 token vào system prompt.
- **FR-17** Confidence hiển thị **"chưa hiệu chỉnh"** cho tới khi có ≥50 dự đoán đã chấm mỗi bucket. Đổi model → reset lịch sử hiệu chỉnh.

## 4. Yêu cầu phi chức năng
- **NFR-1** Tổng chi phí < $30/tháng. Mục tiêu ~$13.
- **NFR-2** Job hằng ngày < 15 phút. Trong 2.000 phút free của private repo.
- **NFR-3** Mọi số trong email truy vết được về dữ liệu nguồn (không bịa).
- **NFR-4** Nguồn dữ liệu cô lập sau 1 module `datasource.py` — đổi nguồn = sửa 1 file.
- **NFR-5** Idempotent — chạy lại cùng ngày cho cùng kết quả.

## 5. Chiến lược tín hiệu — phần trung thực

### 5.1 Sáu factor sẽ dùng (chỉ những cái có bằng chứng riêng cho VN)

Nguồn chính: Huang-Liu-Shu 2023 (Pacific-Basin Finance Journal), đã đọc toàn văn.

| # | Factor | Bằng chứng VN | Trọng số | Giai đoạn |
|---|---|---|---|---|
| 1 | **E/P (thu nhập/giá)** — không phải book-to-market | Lấn át BM/CFP trong Fama-MacBeth, t=2,08 | đầy đủ | MVP |
| 2 | **Gần đỉnh 52 tuần** | +0,33%/tuần alpha, t=2,49 — **kiểu momentum duy nhất chạy ở VN** | đầy đủ | MVP |
| 3 | **Chất lượng (ROE / gross profitability)** | t≈1,9 (yếu) | **nửa** | MVP |
| 4 | **Turnover 12 tháng THẤP** (chống đầu cơ) | t=−2,35 | đầy đủ | MVP |
| 5 | **PEAD** (bất ngờ lợi nhuận, drift 1–3 tháng) | tồn tại ở VN (RIBAF 2024) | đầy đủ | Tháng 2 |
| 6 | **Thay đổi dòng tiền ngoại/tổ chức** | Vo 2017 + Huang: +0,21%/tuần mỗi 1pp; đón sóng nâng hạng FTSE 21/09/2026 | đầy đủ | Tháng 2 |

**Thiết kế:** long-only, refresh tín hiệu hằng tuần, giữ dự kiến 20–90 ngày, composite z-score.

### 5.2 Vì sao kỳ vọng chỉ +2–5%/năm

Spread long-short gross đã công bố ~5–15%/năm → haircut 40–60% cho suy giảm hậu công bố (McLean-Pontiff) → **mất chân short** (VN cấm bán khống) → trừ 0,2–0,7% ma sát khứ hồi → **còn lại biên long-only 2–5%/năm vượt VN-Index**. Đây là success criterion, ghi nguyên văn.

### 5.3 SẼ KHÔNG xây — và vì sao

| Không xây | Lý do |
|---|---|
| **LSTM/transformer dự đoán giá** | Thất bại/rò rỉ out-of-sample; trần ~0,3–0,4% R² tháng ngay cả ML Mỹ tốt nhất; biên độ VN làm tệ hơn |
| **Momentum 12-2 cổ điển** | Không có ý nghĩa thống kê ở VN qua mọi nghiên cứu nghiêm túc |
| **Tín hiệu bán khống** | Bán khống bất hợp pháp ở VN suốt pilot 2026–2028 |
| **IVOL/low-vol làm alpha** | Không có bằng chứng VN đáng tin; volatility chỉ dùng để size |
| **Giao dịch intraday/ngắn hơn 3 ngày** | T+2.5 khiến thoát dưới 3 ngày bất khả thi về cơ học |
| **Backtest sentiment LLM trong cửa sổ training của model** | Nhiễm lookahead; tín hiệu LLM chỉ chấm trên hiệu suất live sau cutoff |
| **Fine-tune model** | Không có dataset finance VN; vòng Brier bắt được lợi ích thích nghi với chi phí $0 |

## 6. Top 5 cách hệ thống có thể đánh lừa bạn — và chốt chặn

| # | Chế độ hỏng | Chốt chặn |
|---|---|---|
| 1 | **Bịa số tự tin** — LLM chế P/E hoặc bóp méo số VND 13 chữ số | Python tính hết; LLM chỉ trích nguyên văn từ khối DATA; validator từ chối output chứa số không có trong input |
| 2 | **Quá tự tin với người mới** — confidence LLM tụ ở 80–95%, sai lệch hệ thống | Bucket thô (55/65/75/85), gắn nhãn "chưa hiệu chỉnh" tới khi n≥50/bucket; Brier hằng tuần vs VN-Index; feedback vào prompt |
| 3 | **Lời khuyên không khớp lệnh được** — BÁN mã đang sàn (không có ngắt mạch, sàn cả chuỗi ngày), thoát trước T+2 | `market_rules.yaml` ép trong code: không giả định thoát trước T+2 13:00; mã sàn gắn cờ "có thể không khớp nhiều ngày"; RES/CTR/SUS loại khỏi khuyến nghị |
| 4 | **Ảo tưởng hiệu suất** — kỳ vọng lợi nhuận kiểu quỹ vì paper Mỹ | PRD chỉ cho phép kỳ vọng +2–5%/năm vs VN-Index kèm drawdown đầy đủ; cấm số của paper Mỹ; luôn trừ ma sát VN |
| 5 | **Dữ liệu cũ/hỏng âm thầm** — endpoint bị Cloudflare, giá chưa điều chỉnh tạo momentum giả quanh ngày GDKHQ | Timestamp độ tươi từng nguồn in trong mỗi email; fail lớn tiếng thay vì gửi trên dữ liệu thiếu; lợi nhuận chỉ tính trên giá VCI đã điều chỉnh |

## 7. Phạm vi MVP (tuần 1) vs sau

**MVP tuần 1: pipeline EOD hằng ngày → email xếp hạng. Không gì khác.**

Thứ tự tuần 1:
1. **Workflow smoke-test GHA** đập vào mọi endpoint dữ liệu — **cổng gác cho mọi thứ** (xem §8 rủi ro #1)
2. Data layer: CafeF zip → lọc universe; vnstock (pin phiên bản) → OHLCV điều chỉnh + fundamentals + cờ trạng thái
3. Sàng 4 factor tính được ngay (E/P, gần đỉnh 52T, ROE nửa trọng số, turnover thấp) → composite z-score
4. Tin: collector RSS CafeF+Vietstock+VnEconomy, dedup, tripwire từ khóa, sentiment Haiku batch
5. 1 call Sonnet 5 batch → khuyến nghị có cấu trúc → email HTML qua Gmail SMTP
6. Ghi sổ từ ngày 1 + `market_rules.yaml` ràng buộc cứng

Hoãn lại (theo ưu tiên):
- **Tuần 2–4:** job Brier/hit-rate hằng tuần + footer thống kê; factor PEAD; factor dòng tiền ngoại; kích hoạt SSI FastConnect; health-check từng nguồn
- **Tháng 2:** tier đọc PDF (trích Mã số + red flag); pass tranh luận bull/bear; LLM judge; F247 buzz velocity; tiêm block hiệu chỉnh
- **Tháng 3+ (nếu xứng đáng):** LightGBM combiner (purged walk-forward CV); email cảnh báo tripwire intraday; ghi chú hedge VN30F

**Không bao giờ:** mọi thứ trong danh sách §5.3, tự giao dịch, scrape Facebook, feed dữ liệu trả phí, fine-tune.

## 8. Việc cần verify trước (tuần 1, chặn tiến độ)

1. **Phiên bản vnstock chính xác** — `pip index versions vnstock` + trang releases; pin chính xác; bỏ class `Vnstock` legacy (EOL 31/08/2026).
2. **IP datacenter GHA có vào được VCI/KBS/CafeF/dchart/RSS không** — workflow throwaway **trước khi viết code pipeline**. Hỏng → Modal → Hetzner. *(Rủi ro nền tảng lớn nhất: mọi nguồn mới chỉ test từ IP VN.)*
3. **Đếm token thật** — `count_tokens` trên 50 bài tiếng Việt + 1 BCTC; hiệu chỉnh lại ngân sách (tiếng Việt tốn 1,3–2× English).
4. **Chất lượng sentiment tiếng Việt của Haiku** — gán nhãn tay ~50 tiêu đề, đối chiếu trước khi tin.
5. **Cơ chế kích hoạt SSI FastConnect** — tin đồn "gia hạn 3 tháng" cần xác nhận khi đăng ký.

## 9. Thước đo thành công

- **Tháng 1:** email chạy đều mỗi ngày giao dịch, không bịa số, chi phí < $30/tháng. *(Thành công kỹ thuật.)*
- **Tháng 3:** sổ có ≥30 dự đoán đã chấm; hit-rate hiển thị trong email.
- **Tháng 6:** đủ mẫu để nói confidence đã hiệu chỉnh chưa; so sánh trung thực vs VN-Index.
- **Tháng 12:** danh mục ảo (paper) theo khuyến nghị vượt VN-Index sau chi phí, hoặc biết rõ nó không — cả hai đều là kết quả có giá trị.

> Thành công **không** phải "kiếm được X đồng". Là: **một cố vấn có kỷ luật, trung thực, tự biết mình đúng bao nhiêu %** — thứ mà không nhà môi giới nào cho bạn.
