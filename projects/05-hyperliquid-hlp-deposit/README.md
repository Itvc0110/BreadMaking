# 05 — Hyperliquid HLP vault (chia sẻ sổ market-making)

**Điểm 76/100 — hạng 6.** Setup 3h · duy trì ~15 phút/tuần · đều 3/5 · **thụ động 5/5** · khóa 4 ngày.

> Nạp một lần rồi quên. **Lợi suất thụ động cao nhất trong danh sách.** Cũng là project duy nhất ở đây có thể cho bạn **tháng âm** — và bạn cần trải qua một tháng như vậy trước khi tăng size.

## Cơ chế

HLP là vault market-making và thanh lý **do chính giao thức Hyperliquid sở hữu**, chạy trên một perp DEX có sổ lệnh trung tâm thật. Nạp USDC, nhận phần chia theo tỉ lệ trên P&L của vault: chênh lệch giá maker, một phần phí taker của nền tảng, lợi nhuận thanh lý, và funding.

**Không thu phí hiệu suất** — lợi nhuận chảy thẳng về người gửi.

Cùng bản chất kinh tế với việc "được trả tiền để yết giá", nhưng **thuê ngoài cho đội chiến lược của giao thức** — bạn viết 0 dòng code, vận hành 0 hạ tầng. Nạp một lần từ ví trình duyệt, và nó kiếm tiền khi máy bạn tắt, mãi mãi.

Khóa **4 ngày** kể từ lần nạp gần nhất.

## Con số

| Vốn | Lãi/tháng (ước tính bảo thủ ~1,4%/tháng) |
|---|---|
| $1.000 | ~$14 |
| $5.000 | ~$70 |
| $20.000 | ~$280 |

**Tất cả đều là con số TRƯỚC một tháng lỗ.**

Theo đúng thứ tự ưu tiên bạn nêu (effort thấp > đều > thụ động > size), đây là **project khớp nhất trong toàn bộ báo cáo** — dù không phải cái kiếm nhiều nhất.

## Rủi ro — VỐN CÓ THỂ GIẢM VÀ ĐÃ TỪNG GIẢM

HLP **là một market maker**: nó giữ phía thua trong các sổ lệnh đông người khi giá chạy nhanh một chiều. Mức sụt 5–12% trong các cú chạy mạnh đã được ghi nhận. **Tuần âm là chuyện thường.**

**Sự kiện đuôi đã được ghi chép đầy đủ — vụ JELLY, 26/03/2025:** một trader mở lệnh short ~$6 triệu JELLY, rồi **tự bơm giá token để ép chính mình bị thanh lý vào HLP**, đẩy lỗ chưa thực hiện của HLP lên khoảng **$12–13,5 triệu**. Validator bỏ phiếu **trong khoảng 2 phút** để tất toán toàn bộ vị thế JELLY ở $0,0095 và hủy niêm yết; Hyper Foundation bồi thường phần lớn người dùng bị ảnh hưởng.

Đọc điều đó theo **hai hướng**:

- **(a)** HLP **có thể bị tấn công theo thiết kế**.
- **(b)** Cái "phi tập trung" đứng ra đỡ thực chất là **một nhóm validator nhỏ can thiệp bằng quyết định chủ quan** — vừa là bảo vệ, vừa là rủi ro quản trị.

Mất trắng về 0 **không phải kịch bản cơ sở**, nhưng có thể xảy ra qua khai thác giao thức hoặc lỗi oracle. Đây là DeFi đang giữ số tiền chín chữ số **không có bảo hiểm tiền gửi, không có kháng nghị, và không có quyền khởi kiện nào từ Việt Nam.**

## Pháp lý Việt Nam

**Nằm ngoài luật cờ bạc một cách rõ ràng** — đây là cung cấp thanh khoản cho phái sinh, không phải đặt tiền vào một sự kiện, nên **Điều 321 BLHS không tự nhiên với tới**.

Chế độ áp dụng là crypto/phái sinh: Luật Công nghiệp Công nghệ số (hiệu lực 01/01/2026) công nhận tài sản crypto; Nghị quyết 05/2025/NQ-CP lập thí điểm 5 năm cấp phép **sàn nội địa** với trần sở hữu nước ngoài 49%, cấp phép từ 01/2026.

Giao dịch trên sàn ngoài lãnh thổ chưa cấp phép **nằm ngoài vành đai được phép — là vùng xám tuân thủ, không phải tội hình sự với cá nhân** theo luật đã công bố hiện hành. Riêng Nghị định 88/2019 có phạt hành chính với việc cư dân giao dịch phái sinh qua môi giới nước ngoài ở một số cách diễn giải, mà một cơ quan quản lý nghiêm khắc **có thể loại suy sang đây**.

**Thực thi với cá nhân gửi tiền vào DeFi: chưa có vụ nào được biết đến.**

## Rút tiền — rail sạch nhất trong toàn bộ danh sách

USDC vào, USDC ra, về ví của chính bạn, on-chain, không cần xin phép ai. Off-ramp qua Binance P2P/OTC sang VND, hoặc bridge sang sàn rồi rút.

**Không phụ thuộc Payoneer/Wise/PayPal/Stripe ở bất kỳ đâu.**

Lưu ý: khóa 4 ngày tính từ lần nạp gần nhất.

## Điều gì giết nó

1. Khai thác giao thức hoặc lỗi oracle — **rủi ro mất khả năng thanh toán thật sự**.
2. Lợi suất bị nén kéo dài về một chữ số.
3. Quyết định quản trị đổi nhiệm vụ của HLP hoặc áp phí.
4. Hyperliquid chặn địa lý Việt Nam.
5. **Và chính hành vi của bạn** — nếu coi nó là phi rủi ro và bỏ vào số tiền không được phép mất.

## Ba việc đầu tiên

1. **Bridge $500 USDC** sang Hyperliquid và nạp vào HLP. **Ghi lại chính xác APR và đường equity trên trang vault đúng ngày nạp** để có mốc chuẩn của riêng bạn, không phải của một cái blog.
2. **Theo dõi hằng ngày trong 30 ngày bằng spreadsheet.** Bạn cần **tự mình trải qua một ngày âm** trước khi tăng size — vì thất bại phổ biến nhất ở đây là hoảng loạn rút một vault market-making đúng đáy.
3. Nếu lợi suất thực hiện sau 30 ngày **vượt ~0,8%** và bạn chịu được biến động, mới nâng lên mức mục tiêu và đặt lịch kiểm tra **theo quý, không hơn**.

> ⚠️ **Bắt buộc đọc APR live trên trang vault trước khi tin bất kỳ con số nào trong tài liệu này.** Một nguồn nghiên cứu gọi API của chính vault và đọc được `apr = 0.00061` kèm **PnL tháng gần nhất ÂM**. Con số 1,4%/tháng ở trên là đáy bảo thủ của dải lịch sử, **không phải số liệu hiện tại đã xác minh.**

## Nguồn

**VERIFIED** — Cơ chế HLP (chênh lệch maker + chia phí + P&L thanh lý + funding), **không thu phí hiệu suất**, khóa 4 ngày từ lần nạp gần nhất, và **Việt Nam không nằm trong danh sách hạn chế** — nhất quán giữa GitBook chính thức của Hyperliquid và nhiều tracker độc lập.

**VERIFIED** — Sự kiện JELLY 26/03/2025, chi tiết khớp nhau giữa CoinDesk, The Block, Halborn và trang sự cố cộng đồng Hyperliquid: short thao túng ~$6 triệu, đỉnh lỗ chưa thực hiện của HLP $12–13,5 triệu, validator bỏ phiếu trong ~2 phút, tất toán ở $0,0095, hủy niêm yết, Hyper Foundation bồi thường phần lớn người dùng.

**ESTIMATED** — **APR hiện tại.** Các dải báo cáo tụ quanh 15–30% APR theo cửa sổ quý, ~1,75%/tháng hoặc ~20%/năm trong lịch sử, và CAGR 12 tháng gần nhất ở mức trên 20% tính đến Q1/2026 — kèm một khoản lãi đơn lẻ ~$15 triệu (~5,8%) trong **một ngày** 01/02/2026 làm méo mọi số liệu trượt. **Không lấy được APR tháng 7/2026 từ dashboard sơ cấp** (endpoint info của Hyperliquid chỉ nhận POST). Con số 1,4%/tháng là **cố ý chọn đáy bảo thủ** của dải lịch sử.
