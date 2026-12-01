# STACK — NVIDIA T1200 local

> Nguyễn Bình An cung cấp nhận định và chốt quyết định ngày 01/12/2026; Codex hỗ trợ biên tập, trích bảng số liệu và kiểm phép tính. Các JSON gốc được giữ nguyên.

| Tầng | Cấu hình / bằng chứng |
|---|---|
| Máy / OS / Python | Windows 11, AMD64, 16 logical CPUs, Python 3.12.10, `.venv` tái sử dụng |
| GPU | NVIDIA T1200 Laptop GPU, 4096 MiB, compute capability 7.5 (`sm_75`) |
| NVIDIA Driver | 580.92 |
| CUDA runtime của PyTorch | 12.6, `torch 2.9.1+cu126`, `torchvision 0.24.1+cu126` |
| Thư viện CUDA DNN | cuDNN 91002 theo fingerprint |
| Pipeline | ResNet-18 FP32; ảnh 64×64; train batch16, infer batch64; DataLoader workers0 |

Nguồn: [env.json](../../results/env.json), [local.json](../../results/local.json), [raw GPU](../../results/s1/bench_batch_normalize.json). `cuda_available=true`, device inference=`cuda`, `valid_device=true`; có train 10.000 ảnh/625 steps và infer 2.000 ảnh thực. Không dùng fixture.

Wheel PyTorch sử dụng CUDA runtime mới hơn mức driver hỗ trợ sẽ gặp vấn đề tương thích tại tầng **CUDA runtime – NVIDIA Driver**. Phiên bản driver và runtime là hai thành phần khác nhau; phiên này không cài lại CP1 hoặc đổi driver. Số CUDA runtime trên là fingerprint của wheel, không phải bằng chứng đã cài CUDA Toolkit hệ thống.

Binary chỉ chứa mã máy `sm_90` không chạy được trên GPU `sm_75` nếu không có mã tương thích khác. Cần đối chiếu kiến trúc GPU với mã máy/PTX được đóng gói; không suy tương thích chỉ từ việc import PyTorch thành công.

Verification đã có: Python/spawn/IO đều đạt trong local.json; PyTorch nhận CUDA trong env.json; benchmark GPU hợp lệ trong raw JSON. Batch p95 trong S1 không phải latency giao dịch hoặc LLM.
