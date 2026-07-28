# 04 — Adobe Stock: pipeline sinh asset bằng AI trên cloud

**Điểm 64/100 — hạng 10.** Setup 35h · duy trì 1,75h/tuần · đều 3/5 · thụ động 4/5 · vốn ~$300.

> **Project tốt nhất trong danh sách nếu bạn gần như không có vốn.** Cũng là project duy nhất mà search engine của nền tảng *thật sự* đẩy người mua tới file của một người hoàn toàn vô danh.

## Vì sao nó sống sót trong khi các kèo "bán sản phẩm" khác đều chết

Đây là ngoại lệ với phát hiện distribution ở [research/FINDINGS.md](../../research/FINDINGS.md).

Search nội bộ của Adobe **thật sự route người mua trả tiền** tới một file mới toanh, không review, không audience. Người mua là subscriber Creative Cloud đang tiêu credit **họ đã trả tiền mua từ trước**. Bạn không bao giờ có khách hàng, không trả lời tin nhắn, không bảo trì gì cả.

**Asset bán được năm 2026 vẫn trả tiền năm 2030.**

## Cơ chế

Pipeline chỉ chạy trên cloud (API sinh ảnh + LLM viết title/keyword + upload FTP tự động) → nộp lên Adobe Stock, mỗi asset **gắn nhãn generative AI**. Adobe thu tiền, trả **33% với ảnh / 35% với video**. Rút ở ngưỡng $25 qua PayPal hoặc Payoneer.

Không đụng máy bạn ở bất kỳ khâu nào.

## Con số — và hãy tỉnh táo

**PHẦN LỚN CONTRIBUTOR KIẾM GẦN NHƯ BẰNG 0.** Sàn thật là **$0**, và rất nhiều người upload hàng nghìn asset để nhận royalty một chữ số mỗi tháng.

Project này có mặt ở đây **thuần túy vì nó khớp thứ tự ưu tiên bạn nêu** (effort thấp, không tiếp xúc khách, thụ động thật, tiền xếp cuối) — **không phải vì tiền tốt. Nó sẽ không thay thế thu nhập.**

| Quy mô catalog | Ước tính/tháng |
|---|---|
| 100–500 asset | $30–200 |
| 1.000 asset | $100–300 |

Chi phí: ~$60/tháng tiền API sinh ảnh. Khoảng 75 ngày tới lần rút đầu tiên.

## Hai trần cứng

1. **Khấu trừ thuế Mỹ 30%.** Không có hiệp định thuế Mỹ–Việt đang hiệu lực (ký 07/07/2015, chưa bao giờ có hiệu lực). **Nộp W-8BEN ngay ngày đầu tiên.**
2. **Quy tắc "tối đa ba biến thể" của Adobe** — và nó chặn đúng cái throughput mà kỹ năng engineering của bạn lẽ ra tạo ra lợi thế. Đây là ràng buộc phải **code cứng vào pipeline**, không phải khuyến nghị: hình phạt ghi rõ là **khóa hoặc chấm dứt tài khoản** vì spam nội dung.

## Rủi ro ban — cao, và là kịch bản thất bại số 1

Kết cục dễ xảy ra nhất **không phải kiếm ít tiền, mà là bị khóa tài khoản** vì upload quá nhiều asset giống nhau. Nếu bạn áp throughput kỹ thuật mà không tự kiềm chế, đây gần như chắc chắn xảy ra.

Rủi ro khác: nội dung AI tràn ngập làm giảm doanh thu mỗi lượt tải, và Adobe đổi chính sách hạn chế nội dung generative AI (động cơ của Adobe ở đây **mâu thuẫn**, vì họ cũng bán Firefly).

## Pháp lý

**Hoàn toàn hợp pháp.** Bản quyền tác phẩm do AI tạo còn chưa ngã ngũ ở hầu hết các nước gồm VN — nhưng đó là câu hỏi *bạn kiện được ai*, không phải *bạn có được bán license không*.

Điều khoản Adobe yêu cầu bạn nắm quyền cần thiết và **prompt không được nhắc tới nghệ sĩ còn sống, người thật, nhân vật hư cấu, hay thương hiệu**. Đọc kỹ nguyên văn — vi phạm ở mức keyword là nguyên nhân từ chối và đình chỉ rất phổ biến.

Thu nhập là thu nhập nước ngoài, chịu thuế tại VN.

## Rút tiền — sạch, đã xác minh

Adobe trả qua **PayPal, Payoneer hoặc Skrill**. Tối thiểu **$25**, kèm điều kiện đã qua **45 ngày kể từ lần bán đầu tiên**. Tiền về sau 7–10 ngày làm việc. **Payoneer** khả dụng cho mọi contributor ngoài Mỹ và là lựa chọn an toàn nhất cho người ở VN.

Không phụ thuộc Stripe ở bất kỳ khâu nào.

## Ba việc đầu tiên

1. **Upload 30–50 asset thật sự đa dạng BẰNG TAY trước**, đo tỉ lệ duyệt trước khi build bất kỳ pipeline nào. Kiểm duyệt Adobe từ chối rất nặng, và **lý do từ chối chính là spec thật**. Chỉ build pipeline sau khi một ngách hẹp vượt 60% tỉ lệ duyệt.
2. **Xây lớp metadata (title + 25–49 keyword) bằng LLM**, đối chiếu với từ khóa tìm kiếm thật trên Adobe Stock — vì **keyword chứ không phải hình ảnh** mới quyết định thứ gì bán được.
3. **Chặn cứng số lượng nộp mỗi ngày ở mức khiêm tốn**, ép đa dạng ý tưởng trong code, coi quy tắc "tối đa ba biến thể" là **ràng buộc cứng trong code**.

> Nộp **W-8BEN ngày đầu tiên**. 30% khấu trừ là mất mát lớn nhất của project này.

## Nguồn

**VERIFIED** — Tài liệu contributor `helpx.adobe.com`: royalty ~33% ảnh/vector/minh họa, ~35% video; ngưỡng rút $25 kèm điều kiện 45 ngày từ lần bán đầu; trả qua PayPal, Payoneer (khả dụng ngoài Mỹ), Skrill; thanh toán 7–10 ngày làm việc.

**VERIFIED** — Hướng dẫn contributor Adobe: nội dung generative AI được chấp nhận khi tick ô *"Created using generative AI tools"*; prompt và metadata **không được** nhắc nghệ sĩ còn bản quyền, người thật, nhân vật hư cấu, thương hiệu; khuyến nghị *"tối đa ba biến thể"* với hình phạt ghi rõ là **khóa/chấm dứt tài khoản**.

**ESTIMATED** *(nguồn tự báo cáo của contributor, chất lượng blog — không đáng tin ở mức chính xác)* — ~$0,25–1,00 trung bình mỗi lượt tải; 100–500 asset → $30–200/tháng; 1.000 asset → $100–300/tháng. 35 giờ setup, ~$60/tháng API, 75 ngày tới lần rút đầu.
