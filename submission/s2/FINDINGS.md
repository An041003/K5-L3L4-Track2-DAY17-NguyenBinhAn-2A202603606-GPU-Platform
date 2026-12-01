# FINDINGS — dự đoán, scaling, sharding và autoscale

> Nguyễn Bình An cung cấp nhận định và chốt quyết định ngày 01/12/2026; Codex hỗ trợ biên tập, trích bảng số liệu và kiểm phép tính. Các JSON gốc được giữ nguyên.

## Dự đoán trước đo và matrix

[predictions.yaml](predictions.yaml) được lưu ở commit **c126ecc**, trước starter matrix `a446e33`; giữ nguyên sau đo. SHA256: `842722b810371028da9e130be5380e969f002ba7ebe4b40b7e849100e51f1dcd`. Matrix ghi predictions_mtime1796120632,5098886 ≤ time1796138647,793692. Starter8/12 ô và lỗi spawn được giữ tại [matrix_initial.json](../../results/s2/matrix_initial.json). Sau sửa top-level callable/entry-point và executors, matrix đạt12/12 với8 workers, giữ start method spawn; commit `58eb3c0`.

| Workload | Mode | Dự đoán speed-up | Thời gian đo s | Speed-up đo |
|---|---|---:|---:|---:|
| W1 | threads | 0.9× | 2.069520 | 0.9553× |
| W1 | processes | 5× | 0.778323 | 2.5402× |
| W1 | async | 1× | 2.089456 | 0.9462× |
| W2 | threads | 6× | 0.308131 | 5.6135× |
| W2 | processes | 4× | 0.612471 | 2.8241× |
| W2 | async | 1× | 1.603010 | 1.0790× |
| W3 | threads | 8× | 0.916554 | 7.6239× |
| W3 | processes | 6× | 1.175436 | 5.9448× |
| W3 | async | 7× | 0.934271 | 7.4793× |

Nguồn [matrix.json](../../results/s2/matrix.json). Sequential W1/W2/W3 lần lượt1,977115/1,729687/6,987709s; speed-up lấy sequential của **cùng workload** chia thời gian mode.

W1 phù hợp với processes do GIL; W2 tận dụng threads vì thư viện SHA256 giải phóng GIL khi xử lý buffer đủ lớn; W3 phù hợp với async vì chủ yếu chờ IO. Trong lần đo này W3 threads7,624× nhỉnh hơn async7,479×; async phù hợp không có nghĩa luôn nhanh nhất. W1 processes2,540× thấp hơn dự đoán5× và W2 processes2,824× thấp hơn4×: kết quả bao gồm khởi tạo/IPC/điều phối của16 tasks nên không kỳ vọng speed-up tuyến tính. W2 threads5,613× gần6×; W3 async7,479× cao hơn7×. Không sửa dự đoán để khớp kết quả; dao động quanh1× của async CPU không chứng minh parallel compute.

## Đường scaling và Amdahl

| Processes | Tn s | T1/Tn | Efficiency |
|---|---:|---:|---:|
| 1 | 2.338899 | 1.0000× | 100.00% |
| 2 | 1.337774 | 1.7484× | 87.42% |
| 4 | 0.842768 | 2.7753× | 69.38% |
| 8 | 0.845174 | 2.7674× | 34.59% |

Nguồn [scale_w1_processes.json](../../results/s2/scale_w1_processes.json). Dùng T1 **của scaling**, không trộn sequential của matrix. Fit OLS `Tn/T1 = s + (1-s)/n`: đặt `x=1-1/n`, `y=Tn/T1-1/n`, `s=Σxy/Σx²=0.2062827126`. Phần tuần tự **hiệu dụng khoảng20,63%**; giới hạn lý tưởng1/s≈4,85×. Fit không tách được spawn/scheduling/clock khỏi phần tuần tự thực; RMSE khoảng0,09105s. Tăng4→8 processes không nhanh hơn trong lượt này.

## Sharding

[Shard ban đầu](../../results/s2/shard_initial.json): processed_once2677, duplicates284, missing3039. Sau dùng full ID+SHA256 ổn định, [shard.json](../../results/s2/shard.json) có6000/6000processed_once, **0missing/0duplicates**; counts1546/1529/1418/1507, imbalance1,030667≤1,25. Commit `4acd65f` giữ kết quả cuối; không dùng Python hash biến đổi theo process.

## CPU policy và queue policy

Cùng seed1469 và cold0,17668390000471845 s từ GPU S1 thật:

| Policy | p95 wait s | Worker-seconds | Late-task-seconds | Cost | Served |
|---|---:|---:|---:|---:|---:|
| CPU | 120 | 202 | 92972 | 18796,4 | 1603 |
| Queue | 2 | 300 | 1 | 300,2 | 1603 |

Nguồn [CPU raw](../../results/s2/autoscale_cpu_sim.json), [queue raw](../../results/s2/autoscale_queue_sim.json), [export S2](../../results/s2.json). Cost=`worker_seconds + 0,2×late_task_seconds`, là đơn vị mô phỏng **không phải USD**. Queue dùng thêm98worker-seconds nhưng giảm late-task-seconds92972→1, giúp tổng cost giảm **98,4029%**. Policy dùng queue/ready/starting/cold và hysteresis, không đọc seed và không cộng starting thành ready; policy_cpu giữ nguyên.

Đây là evidence simulator của lab, không chứng minh FIN-19 đạt p95 hay availability production. Cold start dài cần pre-warm/headroom; scale phản ứng sau backlog không tự bảo đảm SLO.
