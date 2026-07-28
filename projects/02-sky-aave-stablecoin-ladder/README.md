# 02 — Cho vay stablecoin blue-chip (Sky sUSDS + Aave v3 core)

**Điểm 88/100 — hạng 2.** Setup 6h · duy trì ~9 phút/tuần · đều 5/5 · thụ động 5/5 · không rủi ro ban.

> Gửi một lần rồi không đụng vào nữa. Đây cũng là **project bắt buộc phải làm trước** — nó dựng và kiểm chứng cái rail on-chain mà project 03 và 05 đều dựa vào.

## Cơ chế

Nạp USDC/USDS vào Aave v3 core, hoặc Sky Savings Rate (nhận sUSDS). Lãi cộng vào số dư on-chain **mỗi block**. Không ai phải mua gì từ bạn — người vay ở phía bên kia pool trả lãi, và họ tồn tại độc lập với bạn. Máy tính của bạn chỉ là bàn phím để ký giao dịch nạp ban đầu. Rút = một giao dịch, bất cứ lúc nào.

`sUSDS` là token không rebase, tỉ giá quy đổi so với USDS **tăng dần mỗi block**. Tổng số thao tác trọn đời sau khi setup: **không có gì, cho tới khi rút.**

Lợi suất đến từ ba nguồn nội bộ của Sky: lãi trái phiếu kho bạc Mỹ trên tài sản thế chấp RWA, lãi vay Spark do người vay USDS trả, và phí ổn định CDP.

## Con số

**Đọc bảng này trước mọi thứ khác.** Ở mức sUSDS 3,52%:

| Vốn | Lãi/tháng |
|---|---|
| $0 | **$0** |
| $1.000 | $2,93 |
| $5.000 | $14,67 |
| $20.000 | $58,67 |

Ở $5.000, kèo này mua được **hai bữa tối một tháng**. Nói thẳng như vậy để bạn không nhầm nó là kế hoạch thu nhập.

Và một sự thật khó chịu: **sUSDS 3,52% trả THẤP HƠN T-bill Mỹ 3 tháng (3,81%)**, trong khi mang thêm rủi ro hợp đồng thông minh mà T-bill không có.

## Rủi ro

**Vốn CÓ THỂ về 0, và 2026 là năm tệ nhất từ trước tới nay về mặt này.** TRM Labs ghi nhận H1/2026 có **số vụ hack crypto kỷ lục**; các đơn vị theo dõi khác ước tính DeFi mất ~$840 triệu chỉ trong 5 tháng đầu 2026, số vụ nhiều hơn ~70% so với cùng kỳ 2025 — gồm vụ KelpDAO ~$292 triệu và Drift ~$285 triệu (4/2026).

Aave core và Sky **chưa từng** để người gửi mất vốn, và đó chính xác là lý do project này chỉ định đích danh hai cái tên đó, **không phải** các vault "curated" lợi suất cao.

**Quy tắc sống còn:** nếu APY quảng cáo cao hơn ~2 lần lãi Aave core, phần chênh là tiền trả cho một rủi ro **đã từng nổ một lần rồi**. Vụ Stream Finance xUSD (11/2025) xóa sổ người gửi ở các vault curated của MEV Capital, Re7 Labs, Telos, Silo — những người đuổi theo ~18% APY. Thiệt hại trực tiếp $93 triệu, lây lan ước tính $285–700 triệu.

**Rủi ro lớn nhất không phải mất vốn, mà là RỦI RO LÃI SUẤT.** SSR là một tham số quản trị, không phải lãi suất thị trường — người nắm token Sky bỏ phiếu quyết định. Tiền thân của nó (DAI Savings Rate) từng ở **0,01%** suốt 2020–2021 và 1% đầu 2023, đỉnh trên 8% năm 2024. Mức 3,52% hôm nay là **thấp nhất mọi thời đại** của pool này. Quản trị có thể cắt về gần 0 vào tháng sau, không cần báo trước, không có kháng nghị. Đó chính là kịch bản $17/tháng.

Tiền lệ mất neo giá: DAI rơi xuống ~$0,88 trong ~3 ngày (3/2023) khi dự trữ USDC của Circle kẹt ở Silicon Valley Bank — đã hồi phục hoàn toàn.

## Pháp lý Việt Nam — vùng xám thật

- Crypto là **tài sản hợp pháp** tại VN từ 01/01/2026 (Luật 71/2025/QH15 — Công nghiệp Công nghệ số).
- **Nghị định 284/2026/NĐ-CP**, ký 16/07/2026, **hiệu lực 01/09/2026**: phạt hành chính nhà đầu tư giao dịch ngoài nền tảng được Bộ Tài chính cấp phép — **30–50 triệu VND** với cá nhân.
- Tilleke & Gibbins lưu ý nghị định **không đề cập rõ** ví tự quản, tham gia DeFi, đào, hay airdrop. Nên DeFi nằm trong vùng chưa định nghĩa: câu chữ *có thể* bao trùm, còn khả năng cưỡng chế với một ví tự quản gần như bằng 0. Thực thi tới nay nhắm vào **nền tảng và người quảng cáo**, không phải người nắm ví.
- **Thuế:** Thông tư 32/2026 và 41/2026/TT-BTC áp 0,1% TNCN trên giá chuyển nhượng gộp **qua nhà cung cấp được cấp phép**, không VAT. Baker McKenzie xác nhận rõ các thông tư này **không đề cập DeFi, airdrop hay staking** — đây là **khoảng trống tuân thủ, không phải miễn trừ**.

## Rút tiền

**Không cần rail fiat để kiếm lãi** — lợi suất tích lũy bằng stablecoin trong ví của chính bạn, vô thời hạn.

Khi cần tiền mặt: USDT/USDC → VND qua P2P (sổ lệnh VND của Binance sâu nhất VN, ~60% thị phần, phí P2P 0), bán cho merchant đã xác minh, nhận qua Vietcombank/Techcombank/MB, MoMo hoặc ZaloPay — VND về trong vài phút.

**Quan trọng:** Wise, Payoneer và PayPal **không** đóng vai off-ramp crypto và sẽ đóng tài khoản nếu phát hiện dòng tiền liên quan crypto. Chúng vô dụng ở đây.

**Rủi ro thật nằm ở off-ramp, không nằm ở hợp đồng:** tài khoản ngân hàng VN bị đóng băng khá thường xuyên khi VND của đối tác P2P sau đó bị truy vết tới đường dây lừa đảo — gỡ với công an mất hàng tháng. Giảm thiểu bằng cách dùng merchant lớn, lâu năm, và **lưu chứng từ mọi giao dịch**.

## Ba việc đầu tiên

1. **Mở ví tự quản mới** (khóa cứng hoặc passphrase chỉ mình bạn giữ), nạp **$500 làm test thật**, gửi vào Aave v3 USDC trên Base hoặc Arbitrum, xác nhận lãi có chạy, rồi **rút toàn bộ ra một lần** để chứng minh đường thoát hoạt động.
2. **Đọc lãi suất LIVE** tại `app.aave.com` và `sky.money` đúng ngày xuống tiền — mọi APY trong báo cáo này là ảnh chụp, lãi suất đổi theo tuần. Nếu quản trị đã cắt sUSDS xuống dưới ~3%, chuyển sang Aave Umbrella hoặc kèo T-bill.
3. **Chia ra 2 nơi** (ví dụ 60% Aave core, 40% sUSDS hoặc PT-sUSDS) thay vì dồn một chỗ, và **ghi lại số tiền** phục vụ hồ sơ thuế trước khi quy định VN được lấp đầy.

> **Dùng ví cứng ngay từ giao dịch đầu tiên, không phải "để sau".** Ở mức lợi suất này, một lần lộ khóa xóa sạch thu nhập của cả thập kỷ.

## Nguồn

**VERIFIED** — DeFiLlama yields API (sơ cấp, lấy 27/07/2026): `sky-lending` sUSDS trên Ethereum, TVL $4.688.756.167, APY 3,52%, trung bình 30 ngày 3,59%. Chuỗi lịch sử 521 ngày (21/02/2025 → 26/07/2026): min 3,52% · max 8,75% · trung bình 365 ngày 4,11% · **độ lệch chuẩn 90 ngày 0,03** — thấp nhất trong mọi pool được lấy mẫu, chính là lý do đạt điểm đều 5/5. TVL thấp hơn đỉnh $6,75 tỷ 31%.

**VERIFIED** — Fed H.15 (24/07/2026): fed funds 3,63% · T-bill 3 tháng 3,81% · T-bill 1 năm 3,96%.

**VERIFIED** — Sky thông qua tái cấu trúc vốn 14/03/2026, chuyển thặng dư vào quỹ dự phòng $150 triệu, cắt buyback từ 75% xuống 7,5% thặng dư.

**VERIFIED** — Luật 71/2025/QH15 (hiệu lực 01/01/2026); Thông tư 32/2026 & 41/2026/TT-BTC; Nghị định 284/2026/NĐ-CP ký 16/07/2026; số vụ hack kỷ lục H1/2026 (TRM Labs); vụ Stream Finance xUSD 11/2025.

**ESTIMATED** — Kịch bản thấp $17/tháng, ngoại suy từ tiền lệ DSR 0,01–1% giai đoạn 2020–2023; hiện **chưa có** đề xuất cắt nào đang chờ bỏ phiếu.

**DISTRUSTED** — Nhiều trang SEO/affiliate (eco.com, earnpark.com) trả về *"Aave 15% APY"* và *"sUSDS 3,75%"*. Dữ liệu giao thức live **bác bỏ hoàn toàn** cái đầu và không tái lập được cái thứ hai.
