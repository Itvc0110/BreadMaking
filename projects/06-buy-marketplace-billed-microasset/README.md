# 06 — Mua micro-asset đã có sẵn ranking (WordPress plugin + Freemius)

**Điểm 70/100 — hạng 8.** Setup 70h · duy trì 4h/tuần · đều 4/5 · thụ động 3/5 · vốn $5.000+ · **~1/3 khả năng mất phần lớn vốn.**

> Đây là project duy nhất cho phép bạn **MUA cái distribution mà bạn sẽ không tự xây.** Đó chính xác là câu trả lời cho nút thắt lớn nhất trong toàn bộ nghiên cứu.

## Vì sao nó quan trọng

[research/FINDINGS.md](../../research/FINDINGS.md) kết luận rằng mọi project "tự bán hàng" đều chết vì bạn sẽ không đi kiếm khách. Project này **né hoàn toàn vấn đề đó bằng cách mua đứt một thứ đã có khách rồi**: bạn thừa hưởng install base, số review, thứ hạng và **sổ gia hạn** ngay ngày đầu tiên.

Bạn **không** đi launch một listing mới. Bạn **mua** một listing đã có ranking.

## Cơ chế — dòng tiền đầu-cuối

```
User search trong wp-admin
  → WordPress.org search trả về plugin bạn vừa mua
  → cài bản free
  → prompt nâng cấp trong plugin
  → Freemius (merchant of record) charge thẻ, lo VAT/hóa đơn
  → trả bạn hằng tháng qua Wise/PayPal/Payoneer/SWIFT (tối thiểu $100)
```

**Gia hạn tự lặp lại hằng năm mà bạn không phải làm gì.**

Mục tiêu chính: **plugin WordPress** có listing sẵn trên WordPress.org (hàng nghìn active install), kiếm tiền qua bản trả phí tính tiền bởi **Freemius**. Mục tiêu phụ: Chrome extension qua Paddle, Shopify app qua Shopify.

## Định giá thị trường — đã xác minh

| Loại tài sản | Bội số |
|---|---|
| Plugin WordPress | **2–3× doanh thu gộp NĂM** |
| Chrome extension | 24–40× doanh thu tháng |
| SaaS (trung vị Acquire.com, 1/2026) | 3,9× lợi nhuận năm |

| Vốn | Mua được |
|---|---|
| $1.000 | về cơ bản không có gì đáng sở hữu |
| $5.000 | ~$140–180/tháng (thường là plugin một dev, 5–20k install) |
| $20.000 | ~$550–700/tháng |

Ở bội số 3× doanh thu gộp năm, bạn đang định giá **lợi suất gộp ~33%/năm trên một tài sản đang suy giảm**.

## Ba cách mất trắng $20.000

**Vốn CÓ THỂ về 0 và chuyện đó xảy ra thường xuyên.**

1. **Người bán thổi phồng doanh thu.** Phần lớn listing micro trên Flippa/Acquire hiển thị **charge gộp, không phải số ròng sau hoàn tiền và sau churn**. Doanh thu "lifetime deal" được hóa trang thành doanh thu định kỳ.
2. **WordPress.org từ chối chuyển quyền sở hữu.** Đội plugin **phải duyệt** việc đổi committer — **không tự động** — hoặc gỡ niêm yết plugin sau khi bán vì một vi phạm nguyên tắc mà **bạn thừa kế**.
3. **Sổ gia hạn bị dồn về đầu.** Bạn mua ở tháng 1 rồi phát hiện 60% license năm **đã gia hạn trước khi bán** — nên tiền mặt năm đầu thấp hơn hẳn con số trượt 12 tháng.

**Giảm thiểu:** dùng escrow (Escrow.com), đòi quyền xem read-only dashboard Freemius/Stripe **24 tháng**, xác minh tỉ lệ gia hạn **theo cohort chứ không theo tổng**, và **định giá trên doanh thu ròng sau hoàn tiền**.

## Rail thanh toán — đây là lý do chọn Freemius

**ĐÃ XÁC MINH CHẠY:** Freemius trả hằng tháng qua **Wise, PayPal, Payoneer hoặc SWIFT/IBAN**, số dư tối thiểu $100 — cả bốn rail bạn đều đang có. Freemius là **merchant of record**, nên bạn không bao giờ đụng tới xử lý thẻ. Phí: 4,7% + 2,3% phụ phí WordPress + phí cổng.

**TRÁNH:** ExtensionPay và bất kỳ tài sản nào tính tiền qua **Stripe Connect** — **bạn không thể tiếp quản tài khoản Stripe từ Việt Nam.** Đây là bộ lọc không thương lượng.

**Shopify:** payout tồn tại (PayPal tới $100k, tài khoản ngân hàng tới $500k, wire tới $5M) nhưng Shopify nói rõ quyền truy cập tùy quốc gia/tiền tệ và **không công bố xác nhận cho Việt Nam** — coi Shopify app là **chưa xác minh payout** cho tới khi bạn tự test một khoản $1.

## Pháp lý Việt Nam — hai vướng mắc thật

Sở hữu và vận hành IP phần mềm nước ngoài **hoàn toàn hợp pháp**. Nhưng:

1. **Chuyển $20.000 ra nước ngoài để mua tài sản số là một giao dịch vốn.** Theo cơ chế ngoại hối VN (và **Nghị định 103/2026/NĐ-CP, hiệu lực 31/07/2026**), vốn đầu tư ra nước ngoài **phải đăng ký trước với NHNN**; phạt hành chính cá nhân **10–15 triệu VND**. Thực tế cá nhân vẫn chuyển tiền qua Wise/Payoneer/crypto và việc cưỡng chế với khoản chuyển cá nhân nhỏ là hiếm — nhưng về mặt kỹ thuật đây là **chưa tuân thủ, không sạch**.
2. **Royalty nhận về là thu nhập toàn cầu** của cá nhân cư trú thuế VN. Theo Luật TNCN sửa đổi (điều khoản thu nhập kinh doanh từ 01/01/2026, toàn luật 01/07/2026), thường phải kê khai dạng cá nhân/hộ kinh doanh. Tài liệu 2026 nêu ngưỡng doanh thu **500 triệu VND** (có nguồn ghi 1 tỷ) dưới đó không phát sinh TNCN/VAT — **các ngưỡng này đã thay đổi trong 2026, phải xác nhận với kế toán trong nước** trước khi dựa vào bất kỳ con số nào.

## Điều gì giết nó

Mua phải tài sản bị thổi phồng hoặc khai sai; chuyển quyền sở hữu thất bại ở cấp nền tảng; nguồn traffic thật hóa ra là **audience của người bán chứ không phải search của nền tảng**; nền tảng đổi chính sách; hoặc **bạn phớt lờ ticket hỗ trợ** cho tới khi điểm review sụp và thứ hạng đi theo.

## Ba việc đầu tiên

1. **Mở tài khoản và đặt alert** ở mục Plugins & Extensions của Flippa và trên Acquire.com, lọc giá chào **$3k–$25k**, và **đọc 30 listing mà không đấu giá** để hiệu chỉnh cảm giác đâu là số liệu thật, đâu là số liệu giả.
2. **Viết checklist thẩm định một trang và không đi chệch khỏi nó:** 24 tháng dữ liệu read-only Freemius/Paddle · tỉ lệ gia hạn theo cohort · tỉ trọng nguồn traffic (**search nền tảng phải >50%**) · lịch sử forum hỗ trợ trên WordPress.org · và **cam kết bằng văn bản** rằng người bán sẽ đồng ký yêu cầu chuyển committer trên .org.
3. **Chọn ĐÚNG MỘT loại tài sản — plugin WordPress tính tiền qua Freemius** — vì đó là tổ hợp duy nhất mà rail thanh toán về Việt Nam đã được xác minh và không cần tài khoản Stripe. **Bỏ qua mọi thứ khác cho tới khi bạn sở hữu được một cái.**

> **Bắt đầu ở $3–5k như học phí có chủ đích, không phải $20k.** Chỉ mở rộng sau khi bạn đã tự mình sống sót qua một thương vụ.

## Nguồn

**VERIFIED** — Phí Freemius 4,7% + 2,3% phụ phí WordPress + phí cổng, không phí tháng, merchant of record xử lý thuế bán hàng Mỹ và VAT EU/UK, trả hằng tháng qua wire/Wise/PayPal/Payoneer, tối thiểu $100 (`freemius.com/wordpress/pricing`).

**VERIFIED** — Bội số M&A plugin WP thường chốt ở 2–3× doanh thu gộp năm (hướng dẫn acquisition của Freemius); Chrome extension 24–40× doanh thu tháng, 2026 (exitbid); trung vị SaaS 3,9× lợi nhuận (báo cáo Acquire.com 1/2026).

**VERIFIED** — Shopify App Store ~18.000 app từ 11.000+ partner, **app trung vị kiếm dưới $1.000/tháng**, và install là "earned" chứ không organic (benchmark Week One Labs 2026).

**VERIFIED** — Hàng chờ duyệt plugin WordPress.org ở mức ~4.701 hồ sơ cuối tháng 6/2026, **~85% chờ trên 7 ngày** — chính là lý lẽ ủng hộ việc **mua một listing đã được duyệt** thay vì nộp mới.

**VERIFIED** — Nghị định 103/2026/NĐ-CP về đăng ký ngoại hối đầu tư ra nước ngoài, hiệu lực 31/07/2026; phạt cá nhân 10–15 triệu VND.

**ESTIMATED** — Con số $550/tháng ở mức $20k, tỉ lệ suy giảm 15–30%/năm, và tải hỗ trợ 4h/tuần — đây là mô hình hóa từ các bội số trên, **không phải quan sát trên một tài sản cụ thể**.
