# Hướng dẫn Lab 17

Bắt đầu từ [README.md](../README.md), rồi theo [CHECKPOINTS.md](../CHECKPOINTS.md). Các tài liệu dưới đây giải thích chi tiết từng phần:

- [Chuẩn bị môi trường](setup.md): khai báo MSSV, GPU, laptop và chuyển bằng chứng giữa hai môi trường.
- [S1 — Một GPU](s1-gpu.md): baseline, profile, tối ưu từng yếu tố và export.
- [S2 — Một cụm](s2-cluster.md): dự đoán, matrix, spawn, shard và autoscaling.
- [S3 — Thiết kế scale](s3-design.md): tám câu hỏi và kiểm tính nhất quán.
- [Thử thách YOLOX](yolox-challenge.md): phần bonus sau core S1.
- [Hướng dẫn trực quan offline](../guide/index.html): mô phỏng và gợi ý theo lớp.
- [Ảnh minh họa hướng dẫn](visual-guide.md): ảnh toàn chiều rộng và link mở ảnh gốc cho từng phần.

Các quy định nộp bài và chấm điểm nằm tại root: [RULES.md](../RULES.md), [RUBRIC.md](../RUBRIC.md), [SUBMISSION.md](../SUBMISSION.md). Bản đồ code nằm trong [src/README.md](../src/README.md), mẫu báo cáo trong [report/individual/](../report/individual/README.md).

Coach có thể chạy `python -m unittest discover -s tests -v` để kiểm tra ràng buộc worker, manifest và cảnh báo điểm GPU. Các test hạ tầng dùng thư mục tạm, không chứa lời giải cho bài tập hoặc số đo GPU, và không thay thế reference run thật.

Quy ước tổ chức repo dựa trên [skeleton-lab](https://github.com/khvavuong/skeleton-lab) và [quy ước chung cho repo lab và bài nộp](https://docs.google.com/document/d/1B8_fm3z2rF3puF3ehDucY5ZThoDqWEu2QV7tPaaq13g/edit). CLI được tổ chức trong `src/`; bài này giữ `lab/`, `submission/`, `results/` theo contract của bộ chấm. Báo cáo cá nhân dẫn đến các bằng chứng ở những đường dẫn đó.
