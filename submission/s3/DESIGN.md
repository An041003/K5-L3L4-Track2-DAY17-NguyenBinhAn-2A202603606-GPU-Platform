# FIN-19 — thiết kế scaling 100× trong MVP Sandbox

> Nguyễn Bình An cung cấp nhận định và chốt quyết định ngày 01/12/2026; Codex hỗ trợ biên tập, trích bảng số liệu và kiểm phép tính. Các JSON gốc được giữ nguyên.

**Phạm vi:** Risk Engine, Agent Orchestrator, RAG BGE-M3 CPU và Managed LLM. Đây là **DESIGN-ONLY**, chưa triển khai cloud hoặc gọi LLM live, không sửa FIN-19. Tất cả X/mean latency/cold của từng tier và token budget là giả định học viên đã duyệt; evidence đo thật được ghi riêng. Không thêm background service hay thay công nghệ.

## 1. Ứng dụng và workload

Một root request là một assessment rủi ro giao dịch trong Sandbox, không phải một lượt GET danh sách ngân hàng. Kịch bản từ1 simulated active user/1 RPS đến 100 users/100 RPS peak là stress target **giả định**, không suy RPS tự động từ users và không nhận là production metrics. Peak4 h/ngày 100 RPS, ngoài peak20 h/ngày 10 RPS ⇒ average 25 RPS, peak/average4.

| Luồng | Tỷ lệ / peak | Tổng/ngày theo average |
|---|---:|---:|
| Risk Engine | 100% / 100RPS | 2.160.000 assessments |
| SKIP | 80% / 80RPS | 1.728.000 |
| EXPLAIN_ONLY | 15% / 15RPS | 324.000, structured, không LLM |
| VERIFY | 5% / 5RPS | 108.000, một retrieval và một LLM call/case |
| Agent tổng | 20% / 20RPS | 432.000 |

Chọn VERIFY 5% để tập trung tài nguyên LLM vào giao dịch cần xác minh chuyên sâu; đây không phải tỷ lệ fraud đo được. Mục tiêu p95 Risk ≤300 ms, Agent gồm RAG/LLM ≤2500 ms, E2E ≤3000 ms; chỉ tính server-side, loại thời gian người dùng suy nghĩ/trả lời. **Nhóm VERIFY được báo riêng** với cùng mục tiêu Agent 2500 ms/E2E 3000 ms; không để95% fast path che slow path trong p95 tổng. Không cộng p95 các tầng rồi nhận là p95 E2E. Availability 99,9% là mục tiêu, chưa chứng minh; trước triển khai phải quy định cửa sổ đo và success/fallback.

## 2. Bottleneck và evidence

Risk là giả thuyết CPU/model/rules và truy cập state; Orchestrator thiên về IO, concurrency và kiểm version; RAG là CPU encode/search; Managed LLM bị chi phối bởi provider latency, token budget và quota. Chưa có profile tách đủ các tier của thiết kế này.

| Evidence thật | Số liệu / phạm vi |
|---|---|
| [S1 GPU export](../../results/s1.json) | **2504,167560839153 img/s**, cold**0,17668390000471845 s**, p95 batch 14,829935 ms; ResNet-18/batch 64/T1200, không phải RPS LLM |
| [S2 export](../../results/s2.json) | Queue p95 wait**2s** so CPU**120s**; cost 300,2 vs 18796,4 đơn vị simulator; không phải USD hoặc SLO FIN-19 |
| [S2 scaling](../../results/s2/scale_w1_processes.json) | W1 từ4→8 processes: 0,842768→0,845174 s, cho thấy overhead và giới hạn scale CPU |

S1 cho thấy cần cân bằng throughput/batch latency và đo cold; S2 cho thấy CPU signal đơn lẻ có thể bỏ lỡ backlog. Chúng hỗ trợ phương pháp, **không** quy đổi image/s thành transaction/s hoặc LLMtoken/s.

FIN-19 có benchmark lịch sử đã đối chiếu artifact và runner trên máy học viên; **không chạy lại, không tạo fixture mới**, không dùng thay evidence LAB17:

| Nguồn lịch sử P-031 | Kết quả / điều kiện |
|---|---|
| `docs/gate_2/eval/performance_benchmark.csv` / runner `eval/fin19/performance_benchmark.py` | GET `/transfers/banks` loopback40 requests, c4:330,56 RPS, p95 69,4 ms. Chỉ bank-list, không là Risk/LLM capacity |
| `engine-monitoring-v3/benchmark-after.json` / `benchmark.py` |40 requests, c2, 15,8761 HTTP-RPS, p95 173,0579 ms; risk/evaluate B1 thật nhưng ML disabled, synthetic ASGI/SQLite/tracemalloc |
| `agent-v2-real-qa/performance-benchmark.json` / `real_rag.py` | BGE-M3 CPU 4 threads, batch 1, 8 encodes sau 3 warmup: c1=4,5337 RPS, p95 232,46 ms; encoder-only, không full RAG |
| `full-runtime-activation/agent-http-performance.json` / `benchmark_agent.py` |8 requests/mức sau 2 warmup: c1/2/4=3,1793/4,1268/3,9937 RPS; p95=340,24/569,37/1054,13 ms. SQLite,shared BGE CPU 4 threads; provider_live_calls=0; không đo provider/human/confirm |
| `agent-v2-real-qa/model-provisioning.json` / `real_rag.py` | BGE CPU FP32 load 9,2896 s; encoder load, không full pod cold start |

Các đường dẫn rút gọn sau dòng đầu nằm dưới `.myagents/checks/` của repo FIN-19 và là **nguồn nội bộ không kèm bài nộp**, reviewer không được mặc định truy cập. Các số này chỉ làm bối cảnh chọn giả định; mọi kiểm chứng công khai của LAB17 dùng raw S1/S2 được link ở trên. Một benchmark composite không được gán làm X riêng cho cả Agent lẫn RAG. Capacity Risk 15/Agent 10/RAG 4 dưới đây vẫn là **giả định**, chưa xác nhận trên các resource requests đã chọn. Không lấy1/p95 làm X.

## 3. Sizing, Little và cold headroom

Với `λ_i=100×share`, `ρ=0,7`, `X_i` là tier-requests/s/replica giả định: `N_peak=ceil(λ_i/(X_i×ρ))`. Little dùng **mean residence time W_i**, không dùng SLO p95: `L_i=λ_i×W_i` trong trạng thái ổn định. RAG tính theo VERIFY case, giả định1 retrieval/case nên không ẩn fan-out.

| Tier | λ peak | X giả định | Mean W s | Min→peak | L=λW | Cold s | λ×cold arrivals |
|---|---:|---:|---:|---:|---:|---:|---:|
| Risk |100|15|0,1|2→10|10|5|500|
| Agent |20|10|0,5|2→3|10|3|60|
| RAG CPU |5|4|0,25|2→2|1,25|15|75|

Ví dụ Risk `ceil(100/(15×0,7))=10`; Agent `ceil(20/7)=3`; RAG `ceil(5/2,8)=2`. Min 2 giữ dịch vụ ấm và dự phòng pod; không tự chứng minh 99,9% hoặc chịu được mọi node failure. Ngoài peak, tải tương ứng10/2/0,5 RPS đều dưới công suất mục tiêu của 2 replicas. Giả định các bottleneck state/DB hiện tại được giữ trong X; SQLite sandbox lịch sử chưa chứng minh scale ngang/HA, nên thiết kế chưa deployable production và không thực hiện migration trong lab.

`λ×T_cold` là số arrivals trong thời gian startup, **không phải** số replica hoặc lượng queue có thể chấp nhận. Nếu chưa có ready capacity: Risk có 500 arrivals trong 5 s. Với Risk min 2, công suất kế hoạch2×15×0,7=21RPS; peak đến đột ngột có thể tạo `(100−21)×5=395` pending trong 5 s, vượt SLO. Vì vậy profile đã chọn **pre-warm đủ 10/3/2 Ready trước 4 giờ peak**, không chờ backlog rồi mới scale. Starting pod không tính vào capacity. Ba manifest giữ peak tĩnh; lịch pre-warm là kế hoạch vận hành, chưa có scheduler tự động. Burst ngoài lịch phải admission control/bounded pending và trả trạng thái chưa hoàn tất, không tự bỏ xác minh.

ManagedLLM cần 5 calls/s = 300 RPM, 108.000 calls/ngày. Nếu dùng ρ 0,7 cho quota thì cần ít nhất 429 RPM; input trung bình 1000 tokens tạo300.000 input TPM peak, headroom 428.572 input TPM. Quota thực tùy project/model, chưa xác nhận; scale pod không tăng quota. Mean latency LLM chưa đo, nên `L_LLM=5×W_LLM_mean` chỉ là công thức, không thay2,5s p95 thành mean. Cap runtime50 calls/ngày của FIN-19 **không đổi**, thấp hơn kịch bản108.000 calls/ngày 2160 lần: lab không chạy tải này và không gỡ cap.

## 4. Kiến trúc tối giản

```mermaid
flowchart LR
  U[Assessment giao dịch] --> R[Risk Engine CPU]
  R --> G{Decision Gate}
  G -->|SKIP 80%| O[Kết quả có version]
  G -->|EXPLAIN_ONLY 15%| A[Agent Orchestrator]
  G -->|VERIFY 5%| A
  A -->|Structured explanation| O
  A -->|VERIFY: 1 retrieval| B[RAG BGE-M3 CPU]
  B --> A
  A -->|VERIFY: 1 call| M[Managed LLM]
  M --> A
  A --> O
```

Ba tầng tự quản dùng CPU Deployments; LLM là dịch vụ ngoài cluster. Managed LLM+BGE-M3 CPU giảm độ phức tạp vận hành và không cần GPU tự quản. Orchestrator giữ bounded concurrency/pending theo deadline; không giữ worker/DB transaction suốt human think time. LLM giải thích và hỗ trợ xác minh, không sửa risk policy hoặc tự commit giao dịch; owner/version/TTL và confirm tường minh vẫn thuộc luồng deterministic FIN-19.

Scale signal đã chọn là **schedule** cho peak biết trước, đi kèm theo dõi queue age, latency, ready capacity và provider429. CPU không phản ánh đủ IO chờ provider hay pod starting; chưa thêm autoscaler/custom metrics adapter vào bài thiết kế. Nếu X thực thấp hơn giả định, cần tính lại replicas theo cùng công thức; không coi checker PASS là kết quả load test.

## 5. GPU và VRAM

GPU tự quản **0**; không yêu cầu NVIDIA device, MIG/MPS/time-slicing hoặc Kueue quota cho phương án này. T1200 chỉ phục vụ số đo S1. GPU của provider được bao gồm trong giá API và ngoài quyền cấp phát của bài thiết kế.

Nếu tự host LLM, VRAM cần `weights_bytes + KV_cache_bytes + runtime/workspace`; weights≈`parameter_count×bytes_per_weight`, KV còn phụ thuộc số layer, KVheads, head_dim, context tokens, batch/concurrency và dtype. Managed model không công bố cấu hình đủ để tính chính xác các hạng này trong bài; không bịa VRAM hoặc gán T1200 đủ LLM. BGE-M3 dùng RAM CPU, 8 Gi/pod là resourcebudget giả định chưa đo peak RSS.

## 6. Ba manifests và readiness

| File | Resources / peak replicas |
|---|---|
| [risk-engine.yaml](manifests/risk-engine.yaml) | Deployment+Service,10 pods, mỗi pod 2 CPU/2 Gi |
| [agent-orchestrator.yaml](manifests/agent-orchestrator.yaml) | Deployment+Service,3 pods, mỗi pod 1 CPU/1 Gi |
| [rag-cpu.yaml](manifests/rag-cpu.yaml) | Deployment+Service,2 pods, mỗi pod 4 CPU/8 Gi |

Đây là **design artifacts**: image dưới domain`.invalid` là image đề xuất chưa build; không phải image production sẵn có. `/readyz` là **contract cần triển khai**: RAG trả 503 cho tới khi BGE và index load xong, approved KB release/version được kiểm tra; Risk/Agent chỉ Ready sau dependency/version initialization. StartupProbe cho tối đa 60 s kiểm readiness; đây là probe budget, không phải cold start đo được. Không nhận HTTP server listening là model ready. Quá trình triển khai thực phải kiểm semantics này và provider health riêng; checker chỉ kiểm cấu trúc.

## 7. Failure modes cụ thể

| Hỏng | Phát hiện | Phản ứng |
|---|---|---|
| Assessment cũ sau đổi nháp | Version mismatch/TTL expired | Invalidate và đánh giá lại; kiểm owner/version/TTL trước confirm |
| Provider timeout/429 | Timeout/429rate, pending VERIFY age, quota | Timeout và bounded retry trong deadline/budget; fallback an toàn, giữ trạng thái cần xác minh; không bỏ VERIFY bắt buộc |
| KB sai phiên bản/chưa duyệt | Release approval/version mismatch | Pin approved release, unready khi load sai; rollback bản đã duyệt, dừng giải thích phụ thuộc KB lỗi |

## 8. Cost và phương án rẻ hơn

GPU-hours/ngày tự cấp ở cả min và peak = **0**; giá GPU tự cấp=0, nhưng API và CPU hạ tầng vẫn tốn tiền. Rate tham khảo đã kiểm 01/12/2026 cho Gemini 3.5 Flash-Lite Standard: input$0,30/1Mtokens, output$2,50/1Mtokens. Mean 1000 input + 300 output tokens/call là **giả định**, output budget cần bao gồm phần tính phí thinking nếu có. Không có hóa đơn thực hoặc token usage đo được.

`C_call=(1000×0,30+300×2,50)/1.000.000=$0,00105`.
`N_call=25×86400×0,05=108.000/ngày`.
`C_API=108000×0,00105=$113,40/ngày`.
`C_total=$113,40+$30infra_budget=$143,40/ngày`.
`C_1000 assessments=143,40/2.160.000×1000=$0,0663889`.

Mẫu số là **root assessments**, không phải1000 LLM calls. $30 infra/ngày là budget chưa có báo giá; không được nhận là chi phí đã đủ cho cluster. Requests peak 31 CPU/39 GiB, offpeak 14 CPU/22 GiB ⇒404 CPU-hours/596 GiB-hours/ngày cho container; chưa gồm node overhead/redundancy. Nếu báo giá vượt budget hoặc X/RSS không đạt, cost/sizing phải tính lại. Chưa cộng retry, thuế, thay đổi giá hoặc dịch vụ vượt budget; giả định1 call/case không retry là basecase, bounded retry làm chi phí tăng.

Một **sensitivity scenario, chưa chọn**: rút output budget 300→150 tokens, giữ input 1000 và VERIFY 5%, API unit$0,000675; API $72,90/ngày,total $102,90/ngày,$0,0476389/1000 assessments. Tiết kiệm$40,50/ngày nhưng giải thích ngắn hơn và cần kiểm chất lượng; không được bỏ xác minh bắt buộc. Không thay cấu hình FIN-19 hoặc gọi model để thử trong lab.

Nguồn: [design.yaml](design.yaml), raw LAB17 đã dẫn; [giá API](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite), [quota API](https://aistudio.google.com/docs/rate-limits), [Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/). Nguồn ngoài được dùng để hiểu contract/giá; mọi traffic/sizing/cost là kịch bản học viên chọn, không phải kết quả production.
