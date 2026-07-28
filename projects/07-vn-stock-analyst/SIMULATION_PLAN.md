# Kế hoạch thử nghiệm giả lập — 20 triệu VND

**Trả lời ngắn cho câu hỏi "đã sẵn sàng thực chiến chưa": CHƯA.** Pipeline mới xây ~20%. Chi tiết ở §1.

**Và một điều bạn cần biết trước khi lên kế hoạch: 1 tuần không đủ để đánh giá chiến thuật này.** Không phải vì hệ thống chưa xong — mà vì toán học không cho phép. Chi tiết ở §2. Nhưng 1 tuần *rất* đủ để kiểm tra thứ khác, và thứ đó đáng làm. Đó là nội dung §3 trở đi.

---

## 1. Thực trạng: pipeline đã có gì

| Thành phần | Trạng thái | Ghi chú |
|---|---|---|
| PRD + ARCHITECTURE | ✅ xong | đã sửa 4 lỗi sau khi chạy thật |
| `smoke_test.py` | ✅ chạy được, 11 check | pass từ IP VN; **chưa test từ GitHub Actions** |
| `market_rules.yaml` | ✅ xong | biên độ, T+2, lô, bước giá, phí, loại trừ |
| `paper_portfolio.py` | ✅ chạy được, self-check pass | T+2, lô 100, bước giá, phí, thuế bán khi lỗ |
| `datasource.py` | ✅ chạy được, self-check pass | chuẩn hóa đơn vị giá, throttle, cache BCTC 20 ngày |
| `factors.py` | ✅ chạy được, sàng đủ VN30 | E/P, gần đỉnh 52T, ROE (½), turnover thấp |
| `news.py` | ✅ chạy được, 210 tin/phiên | 6 RSS feed, dedup, tripwire 13 từ khóa |
| `llm.py` | ✅ validator pass (chưa test live) | Haiku batch sentiment + Sonnet deep-dive + chống bịa số |
| `ledger.py` | ✅ chạy được, self-check pass | SQLite, chấm theo lợi nhuận **vượt VN-Index**, Brier |
| `email_render.py` | ✅ chạy được, có bản xem trước | HTML, Gmail SMTP, cảnh báo lên đầu |
| `run_daily.py` | ✅ tích hợp đủ 6 lớp | cờ `--news --llm --email --execute` |

**Ước lượng: ~85% hoàn thành.** Đủ để chạy thử nghiệm giấy tuần 1 ngay hôm nay bằng `--news` (không cần API key). Tầng LLM và email đã viết xong nhưng **chưa test live** vì máy chưa có `ANTHROPIC_API_KEY` — pipeline suy giảm êm khi thiếu key (báo lý do, chạy tiếp, exit 0), đã kiểm chứng.

Còn thiếu để gọi là hoàn chỉnh: workflow GitHub Actions chạy hằng ngày, job chấm điểm hằng tuần, và tầng đọc PDF báo cáo tài chính (tháng 2 theo lộ trình).

### Cách chạy

```bash
python run_daily.py --date 2026-07-27              # sàng lọc + đề xuất (không ghi sổ)
python run_daily.py --date 2026-07-27 --news       # + tin tức và cảnh báo tripwire
python run_daily.py --date 2026-07-27 --execute    # ghi lệnh vào sổ giấy
python run_daily.py --news --llm --email           # đủ luồng (cần API key + Gmail app password)
```

### Ràng buộc dữ liệu, tất cả phát hiện bằng cách CHẠY THẬT

- **Fundamentals chỉ có 4 quý** trên tier miễn phí (chính vnstock in cảnh báo). → E/P và ROE tính được; **PEAD không tính được**.
- **`Finance.ratio()` trả dữ liệu 2018** → tự tính mọi chỉ số từ KQKD + CĐKT.
- **Lệch đơn vị giá**: `Quote.history` trả nghìn đồng, `price_board` trả đồng. Đã chuẩn hóa trong `datasource.py`.
- **Rate limit 20 req/phút** (khách vãng lai) — sàng 30 mã cần ~91 request nên bị chặn giữa chừng. Đã xử lý bằng throttle 3,1s + cache BCTC 20 ngày. **Nên đăng ký miễn phí tại vnstocks.com để lên 60 req/phút**, rồi hạ `MIN_INTERVAL_S` xuống 1.0.
- **`exchange` trả "HSX"** chứ không phải "HOSE"; **`trading_status_code` là số** (20) chứ không phải mã chữ RES/CTR/SUS. Bộ lọc trạng thái trong `market_rules.yaml` **chưa đúng thực tế và chưa dùng được** — cần tra bảng mã trạng thái của VCI.

### ⚠️ Vấn đề chưa giải quyết, ảnh hưởng trực tiếp tới thử nghiệm

**Nhóm ngân hàng có P/E đáng ngờ.** Lần sàng đầu tiên cho **ACB P/E 41,5** và **TPB P/E 3,1** — cả hai đều bất thường với ngân hàng VN (thường 5–15). BCTC ngân hàng có cấu trúc khác doanh nghiệp sản xuất nên tổng 4 quý `eps_basic_vnd` có thể sai hoặc thiếu quý.

**Ngân hàng chiếm khoảng 1/3 rổ VN30**, nên đây không phải lỗi nhỏ. **Việc bắt buộc trước khi bắt đầu thử nghiệm: đối chiếu tay P/E của 3 ngân hàng với CafeF.** Cho tới lúc đó, điểm số của nhóm ngân hàng chưa đáng tin.

Ngoài ra 4/30 mã bị rớt khỏi kết quả sàng vì thiếu dữ liệu — cần tìm ra là mã nào và vì sao.

---

## 2. Vì sao 1 tuần không đo được hiệu quả — phép tính

Đây là phần quan trọng nhất tài liệu này. Xin đọc kỹ.

**Biên lợi thế kỳ vọng của hệ thống: 2–5%/năm** so với VN-Index (§5.2 PRD).
Quy ra tuần: **0,04–0,10%/tuần**.

**Biến động của thị trường VN: ~20–25%/năm** → mỗi tuần dao động ngẫu nhiên khoảng **±3%**.

```
Tín hiệu / nhiễu mỗi tuần  =  0,07% / 3%  ≈  0,023
```

Để phân biệt kỹ năng với may mắn ở mức tin cậy thống kê tối thiểu (t = 2), bạn cần:

```
n = (2 / 0,023)²  ≈  7.500 tuần  ≈  144 năm
```

Ngay cả khi chỉ đo **lợi nhuận vượt chỉ số** (loại bỏ biến động thị trường chung, sai số theo dõi còn ~1%/tuần), vẫn cần **~1.600 tuần ≈ 30 năm**.

**Kết luận thẳng: kết quả lãi/lỗ sau 1 tuần của bạn là 100% ngẫu nhiên.**
Lãi 5% không chứng minh hệ thống tốt. Lỗ 5% không chứng minh nó tệ. Nếu bạn quyết định "triển khai thật" hay "bỏ đi" dựa trên con số tuần đó, bạn đang tung đồng xu.

### Hai ràng buộc cơ học nữa

**T+2 chặn vòng quay.** Mua thứ Hai → sớm nhất **chiều thứ Tư** mới bán được. Một tuần cho tối đa **1 vòng mua-bán**. Không đủ mẫu để nói bất cứ điều gì.

**Chi phí ăn hết biên lợi thế ngắn hạn.** Khứ hồi ~0,4%. Biên lợi thế cả năm là 2–5%. Nghĩa là **mỗi vòng giao dịch tiêu mất ~1/10 lợi thế của cả năm**. Giao dịch nhiều trong 1 tuần là cách chắc chắn nhất để thua.

> **Chiến thuật này giữ 20–90 ngày.** Đánh giá nó bằng 5 phiên cũng như chấm điểm một cuốn tiểu thuyết bằng cách đọc một đoạn văn.

---

## 3. Vậy 1 tuần NÊN test cái gì

Đổi mục tiêu: **không đo lợi nhuận, mà đo tính vận hành.** Đây là những câu hỏi 1 tuần trả lời được, và tất cả đều đáng tiền:

| # | Câu hỏi | Đạt khi |
|---|---|---|
| 1 | Pipeline có chạy mỗi phiên không sập? | 5/5 phiên có output |
| 2 | Số liệu có đúng không? | đối chiếu tay 3 mã/ngày, sai lệch 0 |
| 3 | Khuyến nghị có **đặt lệnh được thật** không? | mọi lệnh hợp lô, hợp bước giá, đủ tiền, thanh khoản đủ |
| 4 | Email đọc trong 5 phút có ra quyết định được không? | tự chấm mỗi ngày |
| 5 | Luật T+2 / trần sàn có bị vi phạm chỗ nào không? | 0 lệnh bị `paper_portfolio` từ chối vì lý do đáng lẽ phải biết trước |
| 6 | 20 triệu chia giỏ có khả thi cơ học không? | xem §4 |

**Thành công của tuần 1 = "hệ thống chạy đúng và tôi đặt được lệnh theo nó", không phải "tôi lãi bao nhiêu".**

---

## 4. Ràng buộc 20 triệu — số liệu thật, giá phiên 2026-07-27

Lô tối thiểu 100 cổ phiếu. Đây là bảng thật, không phải ví dụ:

| Số giỏ | Vốn mỗi giỏ | Số mã VN30 mua nổi |
|---|---|---|
| 3 giỏ | 6.667.000đ | 23/30 |
| **4 giỏ** | **5.000.000đ** | **18/30** |
| 5 giỏ | 4.000.000đ | 17/30 |
| 6 giỏ | 3.333.000đ | 15/30 |

**Những mã bị loại thẳng vì quá đắt:**

| Mã | Giá | 1 lô | Vấn đề |
|---|---|---|---|
| **VIC** | 214.000đ | **21.400.000đ** | **vượt cả vốn — không mua nổi 1 lô** |
| VHM | 132.000đ | 13.200.000đ | 1 lô = 66% vốn |
| VJC | 127.600đ | 12.760.000đ | 1 lô = 64% vốn |

**Khuyến nghị: 4 giỏ × 5 triệu.** Lý do: 18/30 mã khả dụng là đủ rộng để lựa chọn, mỗi vị thế đủ lớn để phí không nuốt mất (phí tối thiểu của nhiều CTCK là 10.000–20.000đ/lệnh — trên lệnh 2 triệu thì đó đã là 0,5–1%), và 4 vị thế đủ để không phụ thuộc một mã.

**Bắt buộc mã hóa vào bộ lọc:** loại mọi mã có `giá × 100 > 35% vốn`. Đã có trong `market_rules.yaml` → `exclusions.max_lot_cost_pct_of_capital: 35.0`.

---

## 5. Giao thức thử nghiệm — 1 tuần

**Nguyên tắc: tiền giấy, không tiền thật.** Không nạp một đồng nào trong tuần này.

### Trước tuần test (cuối tuần)
1. Chạy `.github/workflows/vn-stock-smoke-test.yml` trên GitHub → xác nhận IP datacenter vào được API VN. **Nếu fail thì dừng, đổi hạ tầng trước.**
2. Xây nốt `datasource.py` + `factors.py` (phần còn thiếu để có khuyến nghị).
3. Khởi tạo danh mục giấy 20.000.000đ, chia 4 giỏ.

### Mỗi phiên (T2 → T6)

| Giờ | Việc |
|---|---|
| **~15:30** | Chạy pipeline sau khi HOSE đóng cửa (14:45). Sinh bảng xếp hạng. |
| **~16:00** | **Đối chiếu tay 3 mã**: mở CafeF/Vietstock, so giá + P/E + ROE với output. Ghi lại sai lệch. |
| **~16:15** | Ghi lệnh giấy vào `paper_portfolio`. **Dùng giá đóng cửa thật của phiên đó.** |
| **~16:30** | Xuất báo cáo: tổng tài sản, lãi/lỗ, phí lũy kế, vị thế nào chưa về T+2. |
| **5 phút** | Tự chấm: *"Nếu chỉ đọc email này, tôi có ra được quyết định không?"* — ghi có/không + lý do. |

### Quy tắc kỷ luật trong tuần

- **Không giao dịch quá 1 lần/mã.** Mục tiêu là kiểm tra hệ thống, không phải lướt sóng.
- **Không bán trước T+2** — dù `paper_portfolio` đã chặn, hãy tự để ý xem bạn có *muốn* vi phạm không. Đó là dữ liệu về chính bạn.
- **Ghi lý do mọi lệnh.** Cuối tuần đọc lại: bao nhiêu lệnh là theo hệ thống, bao nhiêu là theo cảm tính?
- **Không đổi chiến thuật giữa chừng** vì thấy lỗ. Đây là phản xạ giết tài khoản nhanh nhất.

### Cuối tuần — bảng tổng kết

Chỉ ghi lại, **không kết luận về lợi nhuận**:

```
Vận hành
  Số phiên pipeline chạy thành công   : __/5
  Số sai lệch số liệu phát hiện       : __
  Số lệnh bị từ chối (và vì sao)      : __
  Số lần email ra được quyết định     : __/5

Cơ học
  Số mã khuyến nghị mua KHÔNG NỔI 1 lô: __
  Phí + thuế lũy kế                   : ______ đ  (___% vốn)

Kết quả (CHỈ ĐỂ THAM KHẢO, KHÔNG KẾT LUẬN)
  Tổng tài sản cuối tuần              : ______ đ
  Lãi/lỗ                              : ______ đ (___%)
  VN-Index cùng kỳ                    : ___%
```

Dòng cuối tồn tại để bạn **luyện thói quen so với chỉ số**, không phải để chấm điểm hệ thống.

---

## 6. Lộ trình thật để biết hệ thống có tốt không

| Mốc | Việc | Kết luận rút được |
|---|---|---|
| **Tuần 1** | Test vận hành (tài liệu này) | Hệ thống có chạy đúng không |
| **Tháng 1–3** | Giấy, không tiền thật. Tích lũy ≥30 khuyến nghị đã chấm | Tỉ lệ đúng thô, độ tự tin có hiệu chỉnh chưa |
| **Tháng 4–6** | Tiền thật **rất nhỏ** (5–10 triệu), giữ nguyên kỷ luật | Có chịu nổi tâm lý khi lỗ tiền thật không |
| **Tháng 6–12** | Tăng dần **nếu và chỉ nếu** vượt VN-Index sau chi phí | Chiến thuật có biên lợi thế không |
| **Tháng 12+** | Đánh giá nghiêm túc | Vẫn còn nhiễu, nhưng đã có tín hiệu |

**Nếu sau 12 tháng hệ thống không vượt được VN-Index sau chi phí:** kết luận trung thực là mua **quỹ ETF VN30 (E1VFVN30, FUEVFVND)** và dừng. Đó không phải thất bại — đó là kết quả có giá trị, và nó tiết kiệm cho bạn nhiều năm.

---

## 7. Rủi ro của chính kế hoạch thử nghiệm này

| Rủi ro | Vì sao nguy hiểm | Cách chặn |
|---|---|---|
| **Lãi tuần đầu → tự tin thái quá** | Nguy hiểm hơn lỗ. Sẽ nạp tiền thật quá sớm với size quá lớn | Cam kết trước bằng văn bản: **không tiền thật trước tháng 4**, bất kể kết quả |
| **Lỗ tuần đầu → bỏ hệ thống** | Vứt bỏ thứ có thể tốt vì nhiễu ngẫu nhiên | Đọc lại §2 |
| Bắt đầu tự "chỉnh" khuyến nghị | Không còn test hệ thống, mà test cảm tính của bạn | Ghi lý do mọi lệnh, cuối tuần đếm |
| Coi giá đóng cửa = giá khớp được | Thực tế có trượt giá và thanh khoản | Chỉ chọn mã thanh khoản > 2 tỷ/phiên |
| Quên rằng đây là 4 mã trong một thị trường | 4 vị thế **không** phải danh mục phân tán | Chấp nhận: đây là test, không phải cách đầu tư lâu dài |

---

## 8. Việc cần làm ngay, theo thứ tự

1. **Chạy smoke test trên GitHub Actions.** Cổng gác — mọi thứ khác phụ thuộc kết quả này.
2. **Xây `datasource.py`** — chuẩn hóa đơn vị giá về đồng nguyên tại một chỗ duy nhất.
3. **Xây `factors.py`** — E/P + gần đỉnh 52 tuần + ROE (nửa trọng số) + turnover thấp, tính từ KQKD/CĐKT chứ không dùng `ratio()`.
4. **Khởi tạo danh mục giấy** 20 triệu, 4 giỏ, bộ lọc `max_lot_cost_pct 35%`.
5. Chạy 5 phiên theo §5.

Bước 2–3 là phần còn thiếu để có khuyến nghị. Chưa có chúng thì chưa test được gì.
