# 03 — Pendle PT lãi suất cố định (thang 4 kỳ hạn)

**Điểm 86/100 — hạng 3.** Setup 10h · duy trì ~18 phút/tuần · đều 5/5 · thụ động 5/5 · ~8 giao dịch/năm.

> Cấu trúc **thụ động nhất và đều nhất** trong toàn bộ không gian crypto trung tính thị trường — và gần như không ai giới thiệu nó, đơn giản vì **không có gì để bán**.

## Cơ chế

Mua Principal Token (PT) trên Pendle với **giá chiết khấu so với $1**. Mỗi PT quy đổi đúng 1 đơn vị tài sản gốc tại ngày đáo hạn cố định. **Phần chiết khấu chính là lợi suất, và nó được chốt ngay lúc mua** — không rủi ro lãi suất, không theo dõi, không cân bằng lại.

Mua thang 3–4 kỳ hạn để mỗi quý có một bậc đáo hạn.

Khác biệt cốt lõi so với project 02: ở Sky, quản trị có thể cắt lãi bất cứ lúc nào. Ở đây **lãi đã khóa từ lúc mua**. Đổi lại, bạn không rút sớm được mà không chịu chiết khấu thị trường.

Lợi suất cao hơn Sky **2–4 điểm phần trăm**.

## Con số

| Vốn | Lãi/tháng (blended 7–9%) |
|---|---|
| $1.000 | $7 |
| $5.000 | $34 |
| $20.000 | $137 |

## Cấu trúc barbell bắt buộc

**Viết ra giấy trước khi xuống tiền:**

| Tỉ trọng | Loại | Lãi suất |
|---|---|---|
| **65%** | PT blue-chip (PT-sUSDS, PT-sUSDe, PT-syrup) | 4–6% |
| **25%** | Tầm trung | 7–11% |
| **10%** | Exotic | 13–22% |

Và ghi thẳng vào ghi chú: **phần exotic được kỳ vọng sẽ về 0 vào một lúc nào đó.** Đó không phải bi quan, đó là định giá đúng.

## Rủi ro

**Vốn CÓ THỂ về 0 ở bất kỳ nhánh nào.** Lãi suất chỉ "cố định" **nếu tài sản gốc sống tới ngày đáo hạn** — PT là quyền đòi trên tài sản gốc, không phải trên Pendle.

**Tiền lệ chính xác và rất gần đây:** ngày 22–23/03/2026, USR của Resolv bị khai thác qua khóa ký off-chain bị lộ. 80 triệu USR không có tài sản đảm bảo được đúc từ ~$100k, ~$25 triệu bị rút, **USR về $0,025 trên Curve trong 17 phút**. Nhánh junior RLP gánh lỗ trước. Ai giữ PT trên sản phẩm Resolv đều ăn trọn khoản lỗ đó. Hôm nay DefiLlama hiển thị Resolv RLP và stUSR ở **0,00% APY** — sản phẩm coi như đã chết.

**Rủi ro thanh khoản:** PT-sUSD3 lãi 22,58% chỉ nằm trên ~$1,0 triệu thanh khoản. Thoát sớm = ăn trượt giá nặng. **Coi nhánh exotic là giữ-tới-đáo-hạn, hoặc không mua.**

**Điểm chết chung:** hợp đồng AMM/router của chính Pendle là điểm lỗi dùng chung cho mọi nhánh.

## Lợi thế thuế — điểm mạnh nhất của project này

Đây **không phải chi tiết nhỏ**.

Thông tư 32/2026/TT-BTC áp 0,1% TNCN trên **giá trị giao dịch**, không phải lợi nhuận. Nghĩa là:

| Chiến lược | Số giao dịch/năm | Chi phí thuế |
|---|---|---|
| **Thang PT** | ~8 | ~0,008% vốn/năm |
| Bot funding-rate | hàng nghìn | **lỗ về mặt cấu trúc** |

Nếu VN mở rộng báo cáo thuế trên doanh thu sang hoạt động DeFi/nước ngoài — điều mà khung thí điểm **có nhắc tới** trong 5 năm — thì project này mất ~0,008% vốn/năm, còn **mọi kèo chạy bot trong danh sách đều trở thành lỗ cấu trúc.**

Phần pháp lý còn lại giống hệt project 02: hợp pháp để nắm giữ, nhưng từ 01/09/2026 Nghị định 284/2026 phạt 30–50 triệu VND cho giao dịch trên nền tảng chưa cấp phép, **không có ngoại lệ rõ ràng cho DeFi**.

## Rút tiền

Cộng dồn on-chain và **không cần off-ramp** — PT đáo hạn trả bằng stablecoin gốc, quay thẳng vào bậc thang kế tiếp.

Khi cần VND: bán USDT/USDC qua P2P (sổ Binance sâu nhất, phí 0, nhận qua ngân hàng/MoMo/ZaloPay), hoặc sàn nội địa được cấp phép khi có (mục tiêu Q3/2026, **chưa có sàn nào live tính đến cuối 7/2026**).

Payoneer, Wise, PayPal đều **không liên quan** — không cái nào off-ramp crypto.

## Điều gì giết nó

1. Khai thác hợp đồng lõi Pendle → **mất tất cả nhánh cùng lúc**.
2. Một tài sản gốc sụp → mất một nhánh.
3. **Quên roll** — âm thầm biến tài sản 8% thành tài sản 0%.
4. Đuôi rủi ro thật: nếu nhu cầu vay crypto tiếp tục co lại, PT blue-chip rơi về 2–3% và toàn bộ project **hết đáng để chịu rủi ro hợp đồng** so với gửi tiết kiệm VND ~5,9% ở [project 01](../01-vnd-term-deposit-ladder/).

## Ba việc đầu tiên

1. **Mua $200 PT-sUSDS** (đáo hạn 11/2026, cố định 5,34%, thanh khoản $4,6 triệu) và giữ — xác nhận phần chiết khấu có tích lũy và bạn thoát được ở giá thị trường.
2. **Viết script 20 dòng** gọi `https://api-v2.pendle.finance/core/v1/1/markets/active`, email cho bạn `impliedApy` và thanh khoản của mọi market trên $1 triệu TVL, **mỗi tuần một lần**. Đó là toàn bộ việc theo dõi mà project này từng cần — và nó chạy trên **VPS $4/tháng, không phải máy bạn**.
3. **Dựng barbell trên giấy trước khi xuống tiền**: 65/25/10, kèm dòng ghi chú rằng nhánh exotic được kỳ vọng về 0.

## Nguồn

**VERIFIED** — Pendle API v2 `core/v1/1/markets/active`, lấy 27/07/2026, **58 market đang hoạt động**, lọc thanh khoản >$1 triệu. Mọi lãi suất cố định và con số thanh khoản trích từ trường `details.impliedApy` và `details.liquidity` của chính phản hồi đó.

**VERIFIED** — Vụ khai thác Resolv USR 3/2026 (The Block, CoinDesk, OAK Research): 80 triệu USR không đảm bảo đúc từ ~$100k, ~$25 triệu bị rút, USR về $0,025 trên Curve trong 17 phút, nhánh junior RLP gánh lỗ. DefiLlama hiện hiển thị Resolv RLP và stUSR ở 0,00% APY trên TVL $2,9 triệu/$0,37 triệu.

**VERIFIED** — Thông tư 32/2026/TT-BTC, 0,1% TNCN trên giá trị chuyển nhượng, hướng dẫn hiệu lực 27/03/2026; Luật TNCN sửa đổi hiệu lực 01/07/2026; không VAT (technode.global, Baker McKenzie, 3–5/2026).

**ESTIMATED** — Con số blended 7–9%, tỉ trọng barbell 65/25/10, và khoảng $21–55/tháng.
