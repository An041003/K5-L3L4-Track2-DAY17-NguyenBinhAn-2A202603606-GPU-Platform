# Minh họa hướng dẫn Lab 17

Các ảnh dưới đây giới thiệu những mô phỏng trong hướng dẫn. Giá trị hiển thị là ví dụ để giải thích cơ chế; số liệu bài nộp phải lấy từ các phép đo của bạn. Bấm ảnh hoặc link “Mở ảnh gốc” để xem chữ và biểu đồ rõ hơn.

Để dùng bản tương tác, clone repo rồi mở [guide/index.html](../guide/index.html) trên máy bằng trình duyệt. GitHub chỉ hiển thị mã nguồn của file HTML. Giữ `index.html`, `styles.css` và `app.js` trong cùng thư mục `guide/`.

## S1 — Thời gian một step đi đâu?

Mô phỏng tách thời gian chuẩn bị trên CPU, truyền qua PCIe và tính trên GPU. Thay batch, số worker hoặc độ chính xác để quan sát vị trí nút thắt.

[![Mô phỏng ba giai đoạn CPU, PCIe và GPU trong một step train](../guide/img/s1-bottleneck.png?raw=true)](../guide/img/s1-bottleneck.png)

[Mở ảnh gốc pipeline GPU](../guide/img/s1-bottleneck.png) · Trang tương tác local: [Thời gian đi đâu](../guide/index.html#s1-pipe).

## S2 — Autoscaler theo CPU và hàng đợi

Đồ thị so sánh thời gian chờ và số worker của hai policy. Điều chỉnh cold start, tốc độ xử lý hoặc tải để thấy khi nào tín hiệu CPU phản ứng không đủ.

[![Đồ thị hàng đợi và số worker của policy CPU và policy queue](../guide/img/s2-autoscaler.png?raw=true)](../guide/img/s2-autoscaler.png)

[Mở ảnh gốc autoscaler](../guide/img/s2-autoscaler.png) · Trang tương tác local: [Autoscaler playground](../guide/index.html#s2-auto).

## S2 — Chia dữ liệu: hai lỗi

Mô phỏng 6.000 kiện cho 4 process cho thấy kiện bị mất, bị trùng và lệch tải khi khóa chia hoặc hàm băm chưa phù hợp.

[![Mô phỏng chia kiện hàng cho bốn process trong giao diện tối](../guide/img/s2-shard-dark.png?raw=true)](../guide/img/s2-shard-dark.png)

[Mở ảnh gốc chia dữ liệu](../guide/img/s2-shard-dark.png) · Trang tương tác local: [Chia dữ liệu](../guide/index.html#s2-shard).

## S3 — Sizing và xuất YAML

Nhập tải, throughput một replica, mức sử dụng mục tiêu và cold start để tính sizing cho một tầng. Thay giá trị ví dụ bằng số liệu và giả định có giải thích trong bài của bạn.

[![Máy tính replica, Little's Law, cold start và chi phí với kết quả YAML](../guide/img/s3-sizing.png?raw=true)](../guide/img/s3-sizing.png)

[Mở ảnh gốc sizing](../guide/img/s3-sizing.png) · Trang tương tác local: [Máy tính sizing](../guide/index.html#s3-size).

Khi xem trên GitHub, cần đăng nhập tài khoản có quyền truy cập repo private để mở ảnh gốc. Hướng dẫn dùng bàn phím, mức gợi ý và chế độ sáng/tối nằm trong [README](../README.md).
