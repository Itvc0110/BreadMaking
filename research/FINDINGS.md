# Kết quả nghiên cứu — những gì đã được kiểm chứng

Khóa nghiên cứu: **2026-07-27**. Nguồn: 114 cơ hội khảo sát qua 19 vertical, 20 verdict phản biện độc lập, 2 vòng critic.

Tài liệu này ghi lại **những kết luận sống sót sau phản biện**, không phải danh sách ý tưởng. Phần lớn ý tưởng đã chết — và lý do chúng chết mới là thứ đáng giá.

---

## 1. Phát hiện quan trọng nhất: nút thắt là distribution, không phải kỹ thuật

12 cơ hội hàng đầu được đưa qua 12 verifier độc lập, mỗi verifier được lệnh *cố gắng bác bỏ*. Kết quả:

| Verdict | Số lượng |
|---|---|
| strong | 0 |
| moderate | 0 |
| weak | 7 |
| avoid | 5 |

**Không một cơ hội nào sống sót.** Và gần như tất cả chết vì cùng một nguyên nhân — không phải thiếu năng lực kỹ thuật, mà là **không có ai đến mua**.

Trích nguyên văn từ các verifier:

- Apify Actor: *"Discovery, không phải engineering — và anh ấy là engineer. Yếu tố quyết định ở đây là marketplace SEO và distribution."*
- Micro-API trên RapidAPI/Zyla: *"Anh ấy đang thuê một quầy hàng trong trung tâm thương mại trống. Mọi điểm mạnh của anh ấy nằm ở phía cung của một bài toán 100% thuộc phía cầu."*
- SEA data feed: *"Anh ấy không bao giờ chốt được đơn đầu tiên. Không phải anti-bot, cũng không phải ToS — mà là động tác bán hàng."*
- Zalo OA chatbot: *"Anh ấy sẽ không đi bán, mà bán chiếm 90% công việc."*
- pSEO tool sites: *"Bỏ cuộc quanh tháng 3-5 với $0 kiếm được và 250+ giờ đã chôn."*

**Hệ quả:** mọi kế hoạch giả định "build tốt rồi khách sẽ tới" đều thất bại. Bộ lọc đúng không phải *"cái này kiếm được bao nhiêu"* mà là ***"tiền đến mà không cần ai phải tìm thấy tôi hay không"***.

---

## 2. Điểm passivity bị thổi phồng có hệ thống

Critic phát hiện lỗi hiệu chuẩn xuyên suốt: **passivity bị thổi phồng 2–3 điểm trên gần như mọi dòng.**

Ví dụ đã kiểm chứng:

| Cơ hội | Passivity công bố | Giờ/tuần thực tế |
|---|---|---|
| Apify pay-per-event actors | 4/5 | 20–30h/tuần trong 8–12 tuần đầu |
| Newsletter benchmark "Runs on 8GB" | 3/5 | 10–15h/tuần, không bao giờ dưới 6h |
| pSEO tool sites | 4/5 | 15–25h/tuần tháng 1–6 |
| B2B change-monitoring digest | công bố "1–2h/tuần" | 10–20h/tuần, chỉ ~3h là engineering |
| MCP server có tính phí | 4/5 | thực tế: không phải thị trường riêng (xem mục 4) |

Nguyên tắc rút ra: **bất cứ thứ gì cần giao tiếp khách hàng, cập nhật nội dung, hay bảo trì đều là passivity 1–3.** Chỉ dành 4–5 cho thu nhập thật sự không cần người trong vòng lặp.

Critic viết thẳng: *"mục tiêu 'passive/compute tự kiếm tiền' của anh ấy mâu thuẫn với mọi thứ thực sự trả tiền trong tháng 1–6."*

---

## 3. Phán quyết về phần cứng: RTX 5060 8GB gần như không kiếm được tiền

Đây là kết luận dứt khoát, đã được kiểm chứng nhiều lần:

- **Không thể serve inference tính phí.** 8GB VRAM trên một đường mạng dân dụng không đáp ứng được SLA production. Điều này giết mọi ý tưởng "host model, tính tiền mỗi call".
- **Cho thuê GPU trực tiếp (Vast.ai, Salad, io.net) trên card 8GB chỉ được vài xu** sau tiền điện. Bỏ qua.
- **CPU 20 nhân đáng giá hơn GPU** — nhưng chỉ như một công cụ *giảm chi phí biên* (chạy song song Playwright/scraping/CI/ETL), không phải một sản phẩm bán được.
- Hướng duy nhất GPU thật sự "kiếm tiền khi ngủ": **batch generate qua đêm một catalog tài sản trên marketplace** (stock media, POD, KDP) nơi bên thứ ba lo hosting và thanh toán. Tiền điện ~$15/tháng ở VN nên chi phí đầu vào không đáng kể — **ràng buộc thật là giá trị thị trường của đầu ra, vốn rất thấp mỗi đơn vị.**

Kết luận: **coi phần cứng cá nhân là con số không trong mọi kế hoạch kiếm tiền.**

---

## 4. Những đính chính thực tế mà nghiên cứu bắt được

Các verifier bác bỏ nhiều giả định phổ biến:

- **MCP server có tính phí không phải một thị trường riêng.** Tài liệu chính thức của Apify ghi rõ: *"không có phí MCP nào ngoài chi phí chạy Actor."* Kênh này không tồn tại như một nguồn thu độc lập.
- **RapidAPI chỉ trả qua PayPal**, không phải Payoneer — và nền tảng đã bị Nokia cắt giảm mạnh.
- **Shopify cho không** hai tính năng được đề xuất làm sản phẩm (product recommendations qua Search & Discovery, AI descriptions qua Magic) ở tầng nền tảng.
- **GPU kernel leaderboard hiện không có giải tiền mặt nào đang mở.** Sự kiện AMD × GPU MODE $1.1M đã kết thúc 15/05/2026; giải đang chạy trao *"swag hiếm và buổi gặp mặt ở SF"*. Chỉ **0,7% trong 1.475 người đăng ký** chạm được tiền thưởng.
- **Không có hiệp định thuế Mỹ–Việt đang hiệu lực.** Ký 07/07/2015, chưa bao giờ có hiệu lực. Giải thưởng nguồn Mỹ trả cho cư dân VN bị khấu trừ **30%** không được miễn giảm, rồi VN đánh tiếp 10% thuế TNCN với phần thưởng trên 10 triệu VND. Một giải $10K thực nhận ~$7.000 và vẫn còn bị đánh thuế hai lần một phần.
- **Turing/Mercor:** Việt Nam không nằm trong danh sách quốc gia đủ điều kiện cho các vị trí LLM-trainer trả lương cao. Mercor bắt buộc theo dõi thời gian qua Insightful (giám sát ảnh chụp màn hình).

---

## 5. Ràng buộc riêng của Việt Nam

- **Stripe không hỗ trợ Việt Nam.** Mọi việc bán sản phẩm cần merchant-of-record (Gumroad, Lemon Squeezy, Paddle) hoặc thanh toán qua marketplace. Đây là lý do nhiều kế hoạch "bán sản phẩm" chết ở bước thu tiền.
- Rail hoạt động được: **Payoneer, Wise, PayPal, crypto, tài khoản ngân hàng VN.**
- Nhiều nền tảng ghi "toàn cầu" nhưng chặn VN ở khâu KYC hoặc rút tiền — **luôn kiểm tra khâu RÚT TIỀN trước khi bỏ công sức xây.**

---

## 6. Lợi thế thật sự chưa được khai thác

Critic chỉ ra điểm bị bỏ sót lớn nhất: **thị trường ngách AI tiếng Việt.**

Đây là *moat thật* duy nhất xuất hiện lặp lại trong các đánh giá — thứ mà một kỹ sư giỏi ở Mỹ hay Ấn Độ không sao chép được trong một cuối tuần. Các dạng cụ thể:

- Xây và cấp phép **dataset đánh giá NLP/RAG tiếng Việt** cho các lab AI vào thị trường SEA
- **API hẹp cho tiếng Việt** nơi OpenAI/Cohere yếu đo được: khôi phục dấu, chuẩn hóa văn bản, ẩn danh PII tiếng Việt, kiểm duyệt nội dung VN
- **Red-team / eval tiếng Việt** — điểm yếu classifier đã biết, và gần như không ai trên các leaderboard viết được tiếng Việt

Lưu ý: những hướng này *vẫn* vướng bài toán distribution ở mục 1, trừ khi đi qua nền tảng tự định tuyến người mua.

---

## Dữ liệu thô

- [data/opportunities-expansion.json](data/opportunities-expansion.json) — 54 cơ hội, 9 vertical ngoài luồng chính
- [data/opportunities-mainstream.json](data/opportunities-mainstream.json) — 60 cơ hội, 10 vertical chính, kèm xếp hạng và critic
- [data/verdicts-expansion.json](data/verdicts-expansion.json) — 12 verdict phản biện đầy đủ

Mọi con số thu nhập trong dữ liệu thô là **ước lượng chưa qua phản biện** trừ khi xuất hiện trong file verdict. Ưu tiên verdict hơn ước lượng ban đầu — chúng thấp hơn đáng kể và có căn cứ hơn.
