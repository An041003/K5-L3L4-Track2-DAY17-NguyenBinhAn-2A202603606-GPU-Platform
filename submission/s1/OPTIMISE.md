# OPTIMISE — profile, từng yếu tố và lựa chọn export

> Nguyễn Bình An cung cấp nhận định và chốt quyết định ngày 01/12/2026; Codex hỗ trợ biên tập, trích bảng số liệu và kiểm phép tính. Các JSON gốc được giữ nguyên.

## Bottleneck và giả thuyết trước thay đổi

Bottleneck liên quan đến preprocessing, data loading và hiệu quả tính toán theo batch. [Profile baseline](../../results/s1/profile_baseline_summary.json), đã lưu ở commit `000cc87` trước tối ưu, ghi data wait **22,5092 ms**, move+compute **72,6853 ms**. Data wait chiếm 23,65% tổng hai median; đây là vòng profile có instrumentation, không phải tổng epoch. Baseline infer end-to-end 1,573655 s, tổng GPU batch timing 0,856141 s: 45,60% nằm ngoài khoảng timing batch, gồm chuẩn bị dữ liệu/truyền/điều phối, chưa quy riêng được cho một nguyên nhân.

| Lượt / commit | Đúng một yếu tố so với parent | Giả thuyết trước đo |
|---|---|---|
| infer_b64 / `b651031` | INFER_BATCH 16→64, train batch 16 giữ nguyên | Giảm 125 batch xuống32 để giảm chi phí gọi/đồng bộ theo batch; có thể tăng p95 batch |
| infer_b64_repeat / `20d7143` | Không thay source | Kiểm biến thiên train; **không tính** là tối ưu mới |
| batch_normalize / `3a33aaa` | Normalize từng ảnh→Normalize CPU theo batch trong collate | Giảm thao tác lặp preprocessing; giữ resize/ToTensor, FP32 và workers0 |
| workers2 / `e900bb2` | NUM_WORKERS 0→2 | Thử overlap data loading; rủi ro overhead spawn/iterator trên Windows |

Ba cấu hình thay đổi riêng đã được đo thật. Lịch sử chứa source và raw của từng tag; `bc11ad4` chỉ khôi phục workers0 và export tag chọn. Không sửa baseline hoặc xóa lượt chậm.

## Kết quả đo trên cùng GPU

| Tag | Train img/s | Infer img/s | Train/base | Infer/base | p50 batch ms | p95 batch ms | Cold s | Loss tail |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [baseline](../../results/s1/bench_baseline.json) | 584.88 | 1270.93 | 1.000× | 1.000× | 6.636 | 8.524 | 0.2225 | 1.871340 |
| [infer_b64](../../results/s1/bench_infer_b64.json) | 352.97 | 1901.35 | 0.604× | 1.496× | 11.002 | 11.616 | 0.2291 | 1.968125 |
| [infer_b64_repeat](../../results/s1/bench_infer_b64_repeat.json) | 591.38 | 1957.12 | 1.011× | 1.540× | 11.069 | 11.465 | 0.2296 | 1.848232 |
| [batch_normalize](../../results/s1/bench_batch_normalize.json) | 635.09 | 2504.17 | 1.086× | 1.970× | 12.066 | 14.830 | 0.1767 | 1.848401 |
| [workers2](../../results/s1/bench_workers2.json) | 445.85 | 229.48 | 0.762× | 0.181× | 12.187 | 95.449 | 8.0246 | 1.911195 |

Speed-up = throughput tag / throughput baseline. Tất cả lượt có agreement **100% ≥98%**, loss tail ≤ **2.152040749** (=1,15× baseline), đủ 625 train steps/10.000 ảnh và 2.000 ảnh infer; tổng GPU batch time không vượt end-to-end×1,02. `valid` của raw riêng lẻ không thay thế các guard này.

## Chọn tag và thay đổi không hiệu quả

Chọn **batch_normalize** vì inference throughput tăng **1,970×**, giữ agreement100% và giảm cold start từ0,2225 xuống0,1767s. Train tăng1,086×. Đã export bằng CLI gốc vào [s1.json](../../results/s1.json); source hiện tại khớp `pipeline_sha` của tag này. Tensor/nhãn trước và sau batch Normalize đã đối chiếu bitwise trên ảnh thật với batch 16/64 và tail16.

`workers2` không hiệu quả: so parent batch_normalize, infer **2504,17→229,48 img/s**, p95 **14,83→95,45ms**, cold **0,1767→8,0246s**. Overhead khởi tạo process, truyền dữ liệu và điều phối trên Windows là các nguyên nhân **có khả năng** giải thích kết quả; chưa có phép đo tách riêng để quy nguyên nhân tuyệt đối. Khôi phục workers0, giữ nguyên raw và commit thử nghiệm.

Throughput cao hơn không có nghĩa batch latency thấp hơn: tag chọn có p95 batch14,83ms so baseline8,52ms, với batch 64 thay vì16. Không nhận đây là p95 của một request đơn. Train lượt infer_b64 đầu chậm dù train source không đổi; repeat cùng source quay về591,38img/s nên chưa gán giảm train cho việc đổi infer batch.

Mục tiêu thực hành tạm thời của grader: infer2×, train1,2×; số đo chọn vẫn thấp hơn. Các ngưỡng GPU chưa hiệu chuẩn theo RUBRIC. Không đo thêm hoặc thay số để đuổi điểm.
