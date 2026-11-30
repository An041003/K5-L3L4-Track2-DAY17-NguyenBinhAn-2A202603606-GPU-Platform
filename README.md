# LAB 17 · Từ một GPU đến một cụm

> **Bài cá nhân · K5 · dùng chung L3/L4 · Track 2 · Day17**
> **AI20K · GĐ2 · AI Infrastructure & GPU Platform** · thực hành 11:00–12:45, kiểm tra tiến độ 12:45–13:00.
> **Hạn nộp: 23:59 GMT+7 ngày học Day17**, theo lịch lớp; mỗi học viên tự nộp link repo trên LMS.
> LogiX-VN trong bài là công ty **hư cấu**. Dịch vụ dùng làm ví dụ là phân loại ảnh kiện hàng tại trạm phân loại.

Bạn sẽ đo một model trên **GPU thật**, dựng một **cụm worker** ngay trên laptop rồi để nó tự scale, và cuối cùng **thiết kế cách scale một ứng dụng AI do bạn chọn**. Số đo ở phần trước là đầu vào của phần sau.

Repo đề bài: [K5-L3L4-Track2-Day17-GPU-Platform](https://github.com/VinUni-AI20k/K5-L3L4-Track2-Day17-GPU-Platform). Mỗi học viên làm và nộp kết quả của chính mình.

## Mục tiêu học tập và sản phẩm

Sau bài lab, bạn cần giải thích được thời gian của pipeline GPU đi đâu; chọn cách chạy song song phù hợp với công việc Python, thư viện C và IO; và tính số replica, cold start, chi phí cho một ứng dụng AI bằng số liệu đã đo.

Bài nộp gồm code đã sửa, kết quả đo trong `results/`, các phân tích và thiết kế trong `submission/`, cùng báo cáo cá nhân `report/individual/MSSV_HoTen.md` dẫn đến những bằng chứng đó. Rubric có **100 điểm chính và tối đa 10 điểm bonus**, chấm bằng script, TA và vấn đáp 2 phút.

## Chuẩn bị và thứ tự đọc

Bạn cần laptop có **Python ≥ 3.11**, Git, khả năng chạy process theo `spawn` và server IO cục bộ. Phần ① cần GPU NVIDIA hoặc AMD ROCm được PyTorch nhận diện; có thể dùng Colab, Kaggle hoặc GPU local. Môi trường GPU cần PyTorch, torchvision và dữ liệu 10k ảnh; laptop dùng các gói trong `requirements.txt`.

1. Đọc [RULES.md](RULES.md) để biết phạm vi dùng AI và các file được sửa.
2. Làm bước chuẩn bị trong [docs/setup.md](docs/setup.md).
3. Theo [CHECKPOINTS.md](CHECKPOINTS.md), mở [src/README.md](src/README.md) để tìm lệnh chạy, input/output và code cần sửa.
4. Đối chiếu [RUBRIC.md](RUBRIC.md), rồi hoàn tất [SUBMISSION.md](SUBMISSION.md).

Chuẩn bị trước buổi khoảng **15–20 phút**. Trong buổi có 5 phút brief, 40 phút cho ①, 40 phút cho ②, 20 phút cho ③ và 15 phút kiểm tra tiến độ. Bạn hoàn thiện bài trước deadline ở trên; mốc 13:00 là kết thúc phần kiểm tra tại lớp.

## Luồng thực hành

```mermaid
flowchart LR
  subgraph S1["① Một GPU · Colab / Kaggle / local · 40′"]
    A1[baseline chậm có chủ đích] --> A2[profile: gọi tên nút thắt] --> A3[sửa 1 thứ · đo lại]
    A3 -->|lặp| A2
  end
  subgraph S2["② Một cụm trên laptop · CPU là đủ · 40′"]
    B1[1 process] --> B2[threads] --> B3[processes] --> B4[async] --> B5[worker cluster + shard] --> B6[autoscaler]
  end
  subgraph S3["③ Scale ứng dụng CỦA BẠN · chủ đề tự do · 20′"]
    C1[ứng dụng + tải] --> C2[nút thắt] --> C3[sizing] --> C4[kiến trúc · GPU · manifest] --> C5[hỏng thế nào · tốn bao nhiêu]
  end
  S1 -- "results/s1.json<br/>X img/s · p95 · T_cold" --> S2
  S1 -- X_gpu, T_cold --> S3
  S2 -- "results/s2.json<br/>scaling · policy" --> S3
```

## Bản đồ

| | ① Một GPU | ② Một cụm trên laptop | ③ Scale ứng dụng của bạn |
|---|---|---|---|
| **Chạy ở đâu** | Colab · Kaggle · GPU local. **Bắt buộc có GPU** | macOS · Linux · Windows. Chỉ cần CPU | Ở đâu cũng được |
| **Bạn sửa** | `lab/s1/pipeline.py` | `lab/s2/executors.py` · `demo_spawn.py` · `shard.py` · `policy.py` | `submission/s3/` |
| **Đọc** | [docs/s1-gpu.md](docs/s1-gpu.md) | [docs/s2-cluster.md](docs/s2-cluster.md) | [docs/s3-design.md](docs/s3-design.md) |
| **Câu hỏi cốt lõi** | Thời gian thực sự đi đâu? | Thêm "người làm" có nhanh hơn không, và vì sao? | Nếu có 100× người dùng thì làm thế nào? |
| **Thử thách** | [YOLOX-tiny](docs/yolox-challenge.md): tự dựng môi trường, rồi tối ưu | gloo all-reduce · Ray · Python 3.14t | Nhiều tầng · multi-region · so 2 kiến trúc |

Sau khi clone repo, mở file **[guide/index.html](guide/index.html)** trên máy bằng trình duyệt để dùng sơ đồ tương tác, mô phỏng và gợi ý theo từng mức. GitHub hiển thị mã nguồn HTML; bản tương tác chạy từ file local.

[![Hướng dẫn trực quan LAB 17: ba phần và số liệu chuyền giữa chúng](guide/img/cover.png?raw=true)](guide/img/cover.png)

[Xem ảnh tổng quan kích thước gốc](guide/img/cover.png). Các ảnh pipeline GPU, autoscaler, chia dữ liệu và sizing nằm trong **[trang minh họa](docs/visual-guide.md)**, mỗi ảnh có đường dẫn mở riêng để đọc chi tiết.

Hướng dẫn chạy offline, không cần cài gì. Phím ← → để lật trang, chọn **Mức 1 / 2 / 3** ở cột trái để mở thêm gợi ý, ☾ để đổi giao diện tối. Trên điện thoại, các trang xếp thành cột dọc.

## Bắt đầu

```bash
# trước buổi (15–20′) — xem docs/setup.md
python run.py check env        # trên Colab/Kaggle: GPU, driver, CUDA, torch
python run.py s1 data          # 10k ảnh, ~30 MB
python run.py check local      # trên laptop: Python, spawn, cổng IO

# trong buổi
python run.py status           # đang ở đâu
python run.py s1 bench --tag baseline
# ghi và commit submission/s2/predictions.yaml trước lệnh matrix
python run.py s2 matrix
python run.py s3 check
python run.py grade            # ước tính điểm phần script
```

## Ba mức cho mỗi phần

| | Mức 1 · ai cũng xong | Mức 2 · phần lõi | Mức 3 · thử thách |
|---|---|---|---|
| ① | Đo baseline, sửa 3 thứ dựa trên hint, đọc stack | Profile trước, sửa theo nút thắt, giải thích một bước không giúp gì | YOLOX, ONNX/TensorRT, cold start do compile |
| ② | Ghi dự đoán trước, rồi chạy matrix | Sửa spawn/pickle/shard, viết `policy_queue` | gloo all-reduce, Ray, free-threaded Python |
| ③ | Ứng dụng + tải + sizing + chi phí | Đủ 8 câu hỏi, manifest hợp lệ, dẫn số từ ①② | Kiến trúc nhiều tầng, so 2 phương án |

Gợi ý trong `docs/` mở ra theo từng lớp. Mở gợi ý đầu tiên trước, chỉ mở gợi ý tiếp theo khi thật sự kẹt.

## Cấu trúc

```
run.py                 launcher: một lệnh cho mọi thứ
CHECKPOINTS.md         năm checkpoint: chuẩn bị, GPU, matrix, cluster, thiết kế
src/                   cli.py điều phối lệnh · console.py định dạng output · README.md
lab/s1/                pipeline.py (bạn sửa) · bench.py (frozen) · prepare_data.py
lab/s2/                workloads · executors (sửa) · demo_spawn (sửa) · shard (sửa) · policy (sửa)
                       measure · cluster · sim · trace · iosrv  (frozen)
lab/s3/check.py        kiểm tính nhất quán của thiết kế (frozen)
templates/             predictions.yaml · design.yaml · DESIGN.md
grader/                evaluate.py · thresholds.py · reference_costs.json
guide/                 index.html · styles.css · app.js · img/ (hướng dẫn offline)
docs/                  một trang cho mỗi phần, gợi ý theo lớp
notebooks/             s1_colab.ipynb
report/individual/     mẫu báo cáo MSSV_HoTen.md, dẫn đến bằng chứng S1/S2/S3
submission/            mã học viên, dự đoán, phân tích và thiết kế để chấm
results/               kết quả do lệnh sinh ra sau khi chạy
```

CLI và console dùng chung nằm trong `src/`; chạy qua entry point `run.py` ở root. Code thực hành giữ tại `lab/` để tương thích import và hợp đồng FROZEN của bộ chấm. Xem [src/README.md](src/README.md) để biết input/output và các file học viên được sửa.

## Hoàn thành và nộp bài

Đặt repo cá nhân theo mẫu `K5-L3L4-Track2-DAY17-HoVaTen-MSSV-GPU-Platform`, dùng tên không dấu và không khoảng trắng. Đổi tên mẫu báo cáo thành `report/individual/MSSV_HoTen.md`; báo cáo dẫn link đến các phân tích S1/S2 và thiết kế S3 để người chấm tìm được bằng chứng.

Chạy `python run.py status`, `python run.py s3 check`, `python run.py grade`; đọc các mục chưa đạt và tự kiểm theo [SUBMISSION.md](SUBMISSION.md). Sau đó commit, push và tự nộp link repo trên LMS trước **23:59 GMT+7 ngày học Day17**. `status` chỉ kiểm tra tiến độ; điểm công khai là ước tính phần script, TA vẫn chấm nội dung và vấn đáp.
