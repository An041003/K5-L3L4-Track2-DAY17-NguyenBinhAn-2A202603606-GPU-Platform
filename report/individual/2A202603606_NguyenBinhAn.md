# Báo cáo cá nhân · Lab 17

## 1. Thông tin học viên

- Họ và tên: Nguyễn Bình An.
- MSSV: 2A202603606.
- Lớp: K5-L3A.
- Email: annlaeta@gmail.com.
- Repo: [K5-L3L4-Track2-DAY17-NguyenBinhAn-2A202603606-GPU-Platform](https://github.com/An041003/K5-L3L4-Track2-DAY17-NguyenBinhAn-2A202603606-GPU-Platform).
- Ngày học Day17 theo LMS: 01/12/2026.
- Môi trường S1/S2: Windows 11, Python 3.12.10, NVIDIA T1200 Laptop GPU 4 GiB, driver 580.92, torch 2.9.1+cu126; tái sử dụng `.venv` local.
- Nguồn S1: số đo GPU trên máy cá nhân, không dùng fixture. Bằng chứng: [env](../../results/env.json), [local](../../results/local.json).

## 2. Tóm tắt cách làm

Quá trình thực thi có AI hỗ trợ: lưu baseline/profile trước tối ưu; thử riêng infer batch, batch Normalize và DataLoader workers; giữ lượt không hiệu quả. Sau đó sửa spawn/executors, đo matrix/scaling, sửa sharding và queue policy rồi export S2. CP5 dùng FIN-19 với Risk Engine, Agent Orchestrator, RAG CPU và Managed LLM. Workload 100× là giả định thiết kế đã chọn, chưa được kiểm thử production ở 100 RPS.

Nhận định, lựa chọn và thông tin cá nhân do học viên cung cấp. Codex hỗ trợ sắp xếp vào mẫu, trích số liệu và kiểm phép tính. Sản phẩm CP1–CP5 được đối chiếu bằng checker/grader; điểm TA, hidden seed và vấn đáp được đánh giá riêng.

## 3. Kết quả và bằng chứng

### S1 — GPU

[STACK](../../submission/s1/STACK.md) và [OPTIMISE](../../submission/s1/OPTIMISE.md) chứa stack, giả thuyết từng lượt và bảng throughput/latency/cold/loss. Baseline/profile được lưu ở commit `000cc87`: [bench_baseline](../../results/s1/bench_baseline.json), [profile summary](../../results/s1/profile_baseline_summary.json).

| Tag | Raw evidence | Commit |
|---|---|---|
| infer_b64 | [benchmark](../../results/s1/bench_infer_b64.json) | `b651031` |
| infer_b64_repeat, không tính cấu hình mới | [benchmark](../../results/s1/bench_infer_b64_repeat.json) | `20d7143` |
| batch_normalize | [benchmark](../../results/s1/bench_batch_normalize.json) | `3a33aaa` |
| workers2 | [benchmark](../../results/s1/bench_workers2.json) | `e900bb2` |

Tag chọn `batch_normalize`, [s1.json](../../results/s1.json): 2504,17 img/s, infer 1,970×, train 1,086×, agreement 100%, cold 0,1767 s. Workers2 là thay đổi không hiệu quả và được giữ nguyên evidence; `bc11ad4` khôi phục workers0 và export.

### S2 — Cụm worker

[Dự đoán gốc](../../submission/s2/predictions.yaml), commit `c126ecc` trước matrix; [FINDINGS](../../submission/s2/FINDINGS.md), [s2.json](../../results/s2.json). [Matrix](../../results/s2/matrix.json) đạt 12/12 ô; spawn/executors ở commit `58eb3c0`, giữ [starter 8/12](../../results/s2/matrix_initial.json). [Scaling](../../results/s2/scale_w1_processes.json) cho phần tuần tự Amdahl hiệu dụng 20,63%; [shard](../../results/s2/shard.json) có 0 missing/0 duplicates, imbalance 1,030667.

[CPU policy](../../results/s2/autoscale_cpu_sim.json) và [queue policy](../../results/s2/autoscale_queue_sim.json) cùng phục vụ 1603 tasks: p95 wait 120→2 s, cost 18796,4→300,2, giảm 98,4029%. Commit cuối S2: `4acd65f`.

### S3 — Thiết kế scale

[design.yaml](../../submission/s3/design.yaml) và [DESIGN.md](../../submission/s3/DESIGN.md) trả lời tám câu hỏi theo đúng tám mục. Có ba manifests: [Risk](../../submission/s3/manifests/risk-engine.yaml), [Agent](../../submission/s3/manifests/agent-orchestrator.yaml), [RAG](../../submission/s3/manifests/rag-cpu.yaml).

Peak 10/3/2 replicas được tính từ X giả định 15/10/4 RPS và utilization 0,7. Dự toán $143,40/ngày, khoảng $0,06639/1000 assessments, không phải hóa đơn. Không làm bonus, deploy cloud hoặc gọi LLM live.

## 4. Quyết định kỹ thuật

Chọn batch_normalize vì bottleneck liên quan preprocessing/data loading và hiệu quả batch: inference tăng 1,97×, agreement 100%, cold giảm. Giữ workers0 vì workers2 làm throughput, cold và p95 xấu đi. W1 phù hợp với processes do GIL; W2 tận dụng threads vì SHA256 có thể giải phóng GIL; W3 phù hợp với async do chờ IO. Queue policy tăng worker-seconds nhưng giảm thời gian chờ vượt SLO nên tổng cost thấp hơn.

VERIFY 5% là giả định tập trung tài nguyên LLM vào giao dịch cần xác minh chuyên sâu. Managed LLM kết hợp BGE-M3 CPU giảm độ phức tạp vận hành và không cần GPU tự quản. Một con số để đối chiếu: Risk replicas = `ceil(100 RPS / (15 RPS/replica × 0,7)) = 10`. Khi tải tăng và X/utilization giữ nguyên, tính lại theo cùng công thức. X = 15 RPS ở đây là giả định, không phải kết quả load test.

## 5. Khó khăn và cách xử lý

Khó khăn là overhead DataLoader và multiprocessing trên Windows. Workers2 có cold 8,0246 s so với 0,1767 s ở parent; đã khôi phục workers0 và giữ raw. Spawn/executors starter không chạy đủ matrix; sau khi dùng callable có thể pickle và entry-point phù hợp, matrix đạt 12/12, vẫn giữ spawn. Không setup lại CP1; không nhận biến thiên phép đo là quan hệ nhân quả nếu chưa tách nguyên nhân.

## 6. Tự đánh giá

Kiến thức học viên nêu: GPU profiling, giới hạn của multiprocessing và autoscaling theo đặc điểm workload. Evidence đã kiểm gồm agreement/loss/timing S1, matrix/shard S2 và công thức sizing/cost S3. Giới hạn còn lại: FIN-19 chưa kiểm thử production ở 100 RPS; provider quota/latency, container/readiness và availability 99,9% chưa kiểm chứng. Mục tiêu tạm thời S1 infer 2×/train 1,2× chưa đạt; không điều chỉnh số hoặc tối ưu thêm.

Public grader đạt **64/67 điểm script**: S1 23/25, S2 29/30, S3 12/12; [score_public.json](../../results/score_public.json) là output nguyên bản. Train nhận 2/4 và queue policy nhận 7/8; infer 1,97× được grader làm tròn thành 8/8 dù chưa đạt mục tiêu 2×. Status 14/14, S3 consistency 21/21. Đây là điểm script ước tính, các ngưỡng GPU chưa hiệu chuẩn; còn 33 điểm TA, hidden seed/máy sạch và vấn đáp hai phút. Chưa push hoặc nộp LMS.

Công cụ: Codex hỗ trợ nghiên cứu/khái niệm, phân tích lỗi, gợi ý và thực thi thay đổi/phép đo được cho phép ở CP1–CP4, trích evidence, kiểm phép tính và biên tập các ý học viên cung cấp. Học viên đã cung cấp nhận định và xác nhận các giả định thiết kế. Không dùng AI tạo hoặc sửa số đo, viết lại dự đoán sau đo. Học viên cần tự đọc lại bài và giải thích được nguồn, đơn vị của các con số trong vấn đáp.

## 7. Tài liệu tham khảo

- [Repo đề bài](https://github.com/VinUni-AI20k/K5-L3L4-Track2-Day17-GPU-Platform): code/harness/dữ liệu Lab17; [RULES](../../RULES.md), [RUBRIC](../../RUBRIC.md), [S1](../../docs/s1-gpu.md), [S2](../../docs/s2-cluster.md), [S3](../../docs/s3-design.md).
- [PyTorch DataLoader](https://docs.pytorch.org/docs/2.9/data.html): batching/workers và multiprocessing; [tuning guide](https://docs.pytorch.org/tutorials/recipes/recipes/tuning_guide.html): profiling/tối ưu.
- FIN-19/P-031: benchmark lịch sử đã kiểm nguồn/runner; giới hạn và provenance ghi tại DESIGN mục 2. Không sao chép private corpus hoặc dùng làm số đo LAB17 hay capacity production.
- [Gemini pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite), [rate limits](https://aistudio.google.com/docs/rate-limits): cost/quota giả định; [Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/): readiness/startup contract.
