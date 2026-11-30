# Day 16 · Đề D · Tìm lỗ hổng độ phủ do ảnh gần trùng

So sánh số ảnh trước khi gộp với số cảnh khác nhau sau khi gộp. Tìm các điều kiện còn thiếu và đề xuất thu bù. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề D. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Khai báo các trục trong `protocol.coverage_axes`, ví dụ thời điểm × thời tiết. Trong `evidence/quota.csv`, mỗi dòng ghi một ô cần đo (`cell_id`) và số cảnh mục tiêu (`target`, số nguyên dương). Giữ cả ô có chỉ tiêu nhưng chưa có ảnh.
- Trong `evidence/observations.csv`, điền một dòng cho mỗi cặp mẫu và ô. Ghi `cell_id=unknown` nếu chưa biết điều kiện, hoặc `scene_id=unknown` nếu chưa biết cảnh. Đặt chỉ tiêu cho các ô đã định nghĩa.
- Dùng `scene_basis=verified` khi đã xác minh cảnh. Khi cả `scene_id` và `group_id` của manifest cùng chỉ một cảnh, dùng cùng mã. Dùng `scene_basis=estimate` nếu chỉ có cụm ảnh ước lượng và nêu giới hạn.
- Trong `evidence/pairs.csv`, `grouped` cho biết thuật toán đã gộp cặp hay chưa. `near_duplicate` cho biết kết quả kiểm bằng mắt. Một ca gộp sai có `grouped=true` và `near_duplicate=false`. Nếu chưa gặp ca này, ghi số cặp đã kiểm và giới hạn.
- Báo số ảnh trước gộp, số cảnh sau gộp, số cảnh thiếu từng ô và kế hoạch thu bù. Nếu một cảnh thuộc nhiều ô, tổng thiếu tính theo lượt cảnh trong ô.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "D",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "scene",
    "baseline": {
      "name": "Đếm ảnh trước khi gộp",
      "seed": null
    },
    "proposed": {
      "name": "Đếm cảnh sau khi gộp",
      "seed": null
    },
    "split_rule": "So sánh hai cách đếm trên cùng tập ảnh và cùng các ô.",
    "verification_rule": "Đối chiếu mã cảnh và xem lại cặp ảnh gần trùng.",
    "scene_basis": "verified",
    "coverage_axes": [
      "thoi_diem",
      "thoi_tiet"
    ],
    "grouping_rule": "Dùng mã cảnh đã xác minh để gộp."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/quota.csv`

```csv
cell_id,target
dem_mua,2
dem_suong,1
```

`evidence/observations.csv`

```csv
sample_id,cell_id,scene_id
img-01,dem_mua,scene-01
img-02,dem_mua,scene-01
img-03,unknown,unknown
```

`evidence/pairs.csv`

```csv
left_id,right_id,grouped,near_duplicate,reference
img-01,img-02,true,true,README.md
```

Ô `dem_mua` có 2 ảnh thuộc 1 cảnh, còn thiếu 1 cảnh. Ô `dem_suong` có 0 ảnh, còn thiếu 1 cảnh. `unknown` được báo riêng.

## Khung báo cáo nộp bài

Toàn bộ tham số chạy được khóa trong [config.json](config.json) (không hardcode trong mã nguồn), tái lập hoàn toàn bằng `python scripts/analyze_coverage.py --sync` và xuất bảng/hình minh chứng vào `evidence/`.

### Vấn đề và nghiên cứu

- **Phạm vi:** Trong thu thập dữ liệu ảnh giao thông ngoài thực tế (camera hành trình, ảnh hiện trường), các khung hình chụp liên tiếp hoặc cùng một địa điểm tạo ra nhiều ảnh gần trùng. Nếu đo độ phủ dữ liệu bằng **số lượng ảnh thô** (baseline), các ô có nhiều ảnh chuỗi sẽ tạo ảo giác "đã đủ dữ liệu", che lấp lỗ hổng thiếu cảnh độc lập ở các điều kiện bất lợi (mưa, sương mù, ban đêm).
- **Giả thuyết kiểm chứng (H1–H4):**
  - **H1:** Số cảnh phân biệt sau khi gộp nhỏ hơn đáng kể so với tổng số ảnh thô trong các ô đã biết.
  - **H2:** Tồn tại ô "đủ theo ảnh thô nhưng thiếu theo cảnh xác minh" (lỗ hổng ẩn do ảnh gần trùng).
  - **H3:** Các ô điều kiện bất lợi (ban đêm, mưa, sương mù) có tỷ lệ thiếu cảnh cao hơn ban ngày trời quang.
  - **H4:** Bộ lọc băm nhận thức đơn lẻ (`aHash <= 8`) có thể gây gộp sai xuyên điều kiện ở các ảnh đường bộ có bố cục sáng-tối tương đồng.
- **Trục độ phủ và chỉ tiêu:** Sử dụng 2 trục `thoi_diem` (`ngay`, `dem`) × `thoi_tiet` (`quang`, `mua`, `suong`) tạo thành 6 ô chuẩn trong [evidence/quota.csv](evidence/quota.csv) với chỉ tiêu đồng đều `target = 10` cảnh/ô (tổng chỉ tiêu `60` lượt cảnh). Các mẫu không rõ điều kiện được tách riêng vào `cell_id=unknown`.
- **Tài liệu kỹ thuật tham khảo:**
  1. Christoph Zauner (2010), *"Implementation and Benchmarking of Perceptual Image Hash Functions"*, University of Applied Sciences Upper Austria — phân tích độ ổn định và giới hạn của hàm băm nhận thức trước biến đổi ảnh.
  2. Neal Krawetz (2011), *"Looks Like It"* & *"Kind of Like That"*, Hacker Factor — cơ sở thuật toán `aHash` (8×8 trung bình độ sáng) và `dHash` (gradient ngang).
  3. Thư viện `ImageHash` (`4.3.2`, `github.com/JohannesBuchner/imagehash`) — triển khai chuẩn các hàm băm nhận thức trên Python.
- **Lý do chọn phương pháp:** Kết hợp quy trình tất định trên CPU (`seed = null`, không cần trọng số mô hình học máy): (1) dùng `imagehash.average_hash` (`hash_size=8`, ngưỡng Hamming <= 8) với union-find để sàng lọc ứng viên gần trùng và kiểm toán 38 cặp trong [evidence/pairs.csv](evidence/pairs.csv), và (2) đối chiếu `scene_id` (khớp `group_id` trong [data_manifest.csv](data_manifest.csv)) dựa trên chuỗi tệp Wikimedia Commons, dấu thời gian EXIF và kiểm tra trực quan để đạt `scene_basis=verified`.

### Dữ liệu và quyền sử dụng

- **Nguồn và lý do chọn:** Tập mẫu `wikimedia-traffic-weather-60-v1` gồm **60 ảnh** thật thu thập từ **Wikimedia Commons** (đạt khung quy mô 60–200 ảnh của bài lab; chi tiết từng URL, `pageid`, revision và checksum SHA-256 trong [data_manifest.csv](data_manifest.csv); danh sách ghi công đầy đủ tác giả tại [data/ATTRIBUTION.md](data/ATTRIBUTION.md)). Nguồn này có giấy phép mở rõ ràng, chứa cả các chuỗi ảnh chụp liên tiếp tại cùng hiện trường (Taipei, Manila, Brennero, A4 Brzezie, Rangun, Dnipro, Viçosa, Dunedin, Chicago, São Paulo/23 de Maio, Brussels) lẫn các cảnh đơn lẻ dưới nhiều điều kiện thời tiết/thời điểm.
- **Cách chia tập và gán nhãn:** Không chia `train/dev/test`; toàn bộ **60 ảnh** mang `role=pool` (kho dữ liệu đang kiểm toán độ phủ). Nhãn `cell_id` và `scene_id` được gán dựa trên mô tả, thẻ category, dấu thời gian EXIF tại nguồn và kiểm tra trực quan toàn bộ 60 ảnh:
  - **58 ảnh** thuộc 6 ô điều kiện đã xác định, tương ứng **39 cảnh xác minh** (`scene-01`..`scene-21` và `scene-23`..`scene-40`).
  - **2 mẫu `unknown`** báo cáo riêng: `img-39` (`Morning fog 164744.jpg`, rõ cảnh `scene-22` nhưng ánh sáng đèn đường lúc rạng sáng/tối nhập nhoạng nên `cell_id=unknown`) và `img-40` (`Dark1.jpg`, tối và thiếu ngữ cảnh hiện trường nên `cell_id=unknown, scene_id=unknown`).
- **Quyền sử dụng và giới hạn:** Toàn bộ 60 ảnh đều có `rights_status=allowed`, `approved_use=lab`, `share_allowed=yes` theo các giấy phép mở (`CC0 1.0`, `CC BY 2.0/3.0/4.0`, `CC BY-SA 2.0/3.0/4.0`), được kiểm tra ngày `2026-11-30` bởi `Trinh Vinh Khanh` (`img-01`..`img-40`) và `Nguyen Thien Phuc` (`img-41`..`img-60`). Không sử dụng dữ liệu tự thu có thông tin định danh cá nhân, không dùng dữ liệu mô phỏng và không sử dụng mô hình học máy. Giới hạn dữ liệu: quy mô mẫu thử nghiệm 60 ảnh cộng đồng nên phân bố địa lý không đồng đều và một số ảnh mang tính lịch sử/lưu trữ (như `scene-03` Brennero hay `scene-33` Amsterdam 1967).

### Cài đặt và chạy lại

- **Môi trường và phiên bản thư viện:** `Python 3.12.10`, cài đặt theo [requirements.txt](requirements.txt) (`ImageHash==4.3.2`, `Pillow==13.0.0`, `numpy==2.5.5`, `scipy==1.18.1`, `PyWavelets==1.10.0`, `pytest==9.2.0`).
- **Cấu trúc tệp nộp:**
  - Cấu hình & tham số: [submission.json](submission.json), [config.json](config.json), [requirements.txt](requirements.txt)
  - Bảng nguồn & quyền: [data_manifest.csv](data_manifest.csv) và [data/ATTRIBUTION.md](data/ATTRIBUTION.md)
  - Minh chứng độ phủ & cặp ảnh: [evidence/quota.csv](evidence/quota.csv), [evidence/observations.csv](evidence/observations.csv), [evidence/pairs.csv](evidence/pairs.csv), [evidence/cell_summary.csv](evidence/cell_summary.csv), [evidence/clusters.csv](evidence/clusters.csv), [evidence/grouping_metrics.json](evidence/grouping_metrics.json)
  - Ảnh & biểu đồ minh chứng: `evidence/pairs/*.jpg` (38 ảnh cặp), [evidence/pair_highlights.jpg](evidence/pair_highlights.jpg), [evidence/figures/coverage_comparison.png](evidence/figures/coverage_comparison.png), [evidence/figures/gap_heatmap.png](evidence/figures/gap_heatmap.png), [evidence/figures/hamming_distribution.png](evidence/figures/hamming_distribution.png)
  - Mã nguồn chạy lại & kiểm thử: [scripts/analyze_coverage.py](scripts/analyze_coverage.py), [tests/test_submission.py](tests/test_submission.py)
- **Lệnh cài đặt và chạy lại khi demo (tất định, `seed: null`):**

```powershell
pip install -r requirements.txt
python scripts/analyze_coverage.py --sync
pytest -v
```

### Đối chứng và kết quả

- **Điều kiện đối chứng:** So sánh trực tiếp trên cùng 60 ảnh trong [evidence/observations.csv](evidence/observations.csv) và cùng 6 ô chỉ tiêu (`target = 10` cảnh/ô) trong [evidence/quota.csv](evidence/quota.csv) giữa **Baseline** (đếm ảnh trước khi gộp), **Proposed** (đếm `scene_id` phân biệt với `scene_basis=verified`) và **cụm `aHash <= 8`** (union-find từ [config.json](config.json)). Bảng số liệu đầy đủ lưu tại [evidence/cell_summary.csv](evidence/cell_summary.csv) và [evidence/grouping_metrics.json](evidence/grouping_metrics.json).

| Ô điều kiện (`cell_id`) | Chỉ tiêu (`target`) | Baseline (Ảnh) | Proposed (Cảnh xác minh) | Cụm `aHash<=8` | Thiếu (`missing`) | Tỷ lệ đạt (Cảnh/Chỉ tiêu) | Lỗ hổng ẩn? |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `ngay_quang` | 10 | 16 | 10 | 10 | 0 | 10/10 (100.0%) | Không (phóng đại 1.6x) |
| `ngay_mua` | 10 | 8 | 7 | 8 | 3 | 7/10 (70.0%) | Không |
| `ngay_suong` | 10 | 5 | 5 | 4 | 5 | 5/10 (50.0%) | Bị gộp nhầm bởi `aHash` |
| `dem_quang` | 10 | 17 | 9 | 14 | 1 | 9/10 (90.0%) | **Có (17 >= 10 nhưng 9 < 10)** |
| `dem_mua` | 10 | 12 | 8 | 12 | 2 | 8/10 (80.0%) | **Có (12 >= 10 nhưng 8 < 10)** |
| `dem_suong` | 10 | 0 | 0 | 0 | 10 | 0/10 (0.0%) | Không (trống hoàn toàn) |
| **Tổng 6 ô đã biết** | **60** | **58** | **39** | **48** | **21** | **39/60 (65.0%)** | **2/6 ô lỗ hổng ẩn** |

- **Các tỷ lệ đo đạc chính (kèm tử số và mẫu số):**
  - Tỷ lệ ảnh dư thừa bị gộp trong 6 ô đã biết: **19/58 (32.8%)** (từ `58` ảnh còn `39` cảnh xác minh).
  - Số ô đạt chỉ tiêu theo Baseline: **3/6** (`ngay_quang`, `dem_quang`, `dem_mua`) so với theo Proposed (`scene_basis=verified`): **1/6** (chỉ `ngay_quang`).
  - Tổng cảnh thiếu thật: **21/60 (35.0%)** lượt cảnh (so với chỉ `17/60` nếu ước lượng theo Baseline).
  - Nhóm `unknown` báo cáo riêng: **2/60** ảnh (`img-39` với `scene-22`, `img-40` với `scene_id=unknown`).
  - Kiểm toán **38 cặp** trong [evidence/pairs.csv](evidence/pairs.csv) (hợp nhất toàn bộ `13` cặp `aHash <= 8`, `10` cặp biên `9–10`, và `25` cặp cùng `scene_id`): `TP = 7`, `FP = 6`, `FN = 3`, `TN = 22`. Precision của `aHash <= 8` là **7/13 (53.8%)**, tỷ lệ gộp sai **6/13 (46.2%)**, Recall **7/10 (70.0%)**, tỷ lệ bỏ sót trong các cặp trùng thật **3/10 (30.0%)**, tỷ lệ trùng thật ở biên `9–10` là **1/10 (10.0%)** (`img-04 <-> img-05`).
- **Biểu đồ đối chứng:** [coverage_comparison.png](evidence/figures/coverage_comparison.png), [gap_heatmap.png](evidence/figures/gap_heatmap.png), [hamming_distribution.png](evidence/figures/hamming_distribution.png).
- **Kết luận theo giả thuyết:**
  - **H1 (Chấp nhận):** 19/58 ảnh trong 6 ô là ảnh dư thừa cùng cảnh; số đơn vị độc lập giảm từ `58` xuống `39` cảnh.
  - **H2 (Chấp nhận):** 2/6 ô (`dem_quang`: 17 ảnh -> 9 cảnh; `dem_mua`: 12 ảnh -> 8 cảnh) đạt ngưỡng theo ảnh nhưng thiếu theo cảnh.
  - **H3 (Chấp nhận):** Ban ngày quang đạt `10/10 (100.0%)`, trong khi nhóm đêm/mưa/sương chỉ đạt `29/50 (58.0%)` (riêng `dem_suong` đạt `0/10`).
  - **H4 (Chấp nhận):** `aHash <= 8` gộp sai `5` cặp xuyên ô điều kiện (ví dụ `img-03 <-> img-38`) và `1` cặp cùng cảnh khác góc (`img-09 <-> img-10`).
- **Đề xuất kế hoạch thu bù (`21/60` cảnh thiếu):**
  1. **Ưu tiên 1 (`dem_suong`, thiếu 10/10 cảnh):** Thu tối thiểu 10 cảnh độc lập ban đêm có sương mù tại các tuyến đường/nút giao khác nhau (tách biệt theo chuyến và thời điểm cách nhau >15 phút hoặc khác tọa độ để tránh tạo ảnh gần trùng); kiểm tra bổ sung metadata cho `img-39` để xác định thuộc `dem_suong` hay `ngay_suong`.
  2. **Ưu tiên 2 (`ngay_suong` thiếu 5/10 và `ngay_mua` thiếu 3/10):** Thu thêm 5 cảnh sương mù ban ngày và 3 cảnh mưa ban ngày từ các địa điểm mới (giới hạn tối đa 1–2 khung hình đại diện/cảnh khi nạp pool).
  3. **Ưu tiên 3 (`dem_mua` thiếu 2/10 và `dem_quang` thiếu 1/10):** Bù các lỗ hổng bị che lấp bởi ảnh chuỗi (`scene-15` có 3 ảnh, `scene-08` có 4 ảnh, `scene-27` có 2 ảnh, `scene-35` có 2 ảnh) bằng 2 cảnh mưa đêm và 1 cảnh quang đêm tại địa điểm mới.

### Phân tích lỗi và bước tiếp theo

- **Ca gộp sai tiêu biểu (`grouped=true`, `near_duplicate=false`):**
  - [evidence/pairs/img-03__img-38.jpg](evidence/pairs/img-03__img-38.jpg): `img-03` (`201Bonifacio Drive Manila 13.jpg`, `ngay_quang`) ↔ `img-38` (`Transmission Gully Motorway driving in fog.jpg`, `ngay_suong`) có `aHash = 5 <= 8` nên bị thuật toán gộp làm một, dù hoàn toàn khác quốc gia, khác cảnh và khác thời tiết. Cùng nguyên nhân này, `img-03 <-> img-37` (`aHash = 6`), `img-04 <-> img-38` (`aHash = 7`), `img-05 <-> img-38` (`aHash = 8`), `img-25 <-> img-36` (`aHash = 7`) và `img-09 <-> img-10` (`aHash = 7`) tạo thành **6/13 ca gộp sai**, làm ô `ngay_suong` bị kéo từ `5` xuống `4` cụm nếu tin vào `aHash`.
  - **Nguyên nhân:** `aHash` thu nhỏ ảnh về lưới xám 8×8 và so với độ sáng trung bình toàn ảnh. Ảnh đường bộ có nửa trên sáng (trời quang hoặc sương mù trắng) và nửa dưới tối (mặt đường nhựa) đều cho cùng mẫu bit phân đôi trên-dưới, gây va chạm băm giữa hai cảnh hoàn toàn khác nhau.
- **Ca bỏ sót gần trùng (`grouped=false`, `near_duplicate=true`):**
  - [evidence/pairs/img-29__img-30.jpg](evidence/pairs/img-29__img-30.jpg) (`Chuva na rua em Viçosa 01` & `02`, `aHash = 27`): lóa đèn pha xe đi qua làm đảo độ sáng cục bộ trên lưới 8×8 dù cùng khung cảnh vỉa hè.
  - [evidence/pairs/img-23__img-24.jpg](evidence/pairs/img-23__img-24.jpg) (`"Crossing of death" at night 1 & 2`, `aHash = 17`): ảnh panorama ban đêm lệch nhẹ phơi sáng và góc lia khiến `aHash` vượt ngưỡng 8 (trong khi `dHash = 10` bắt tốt hơn vì dựa trên chênh lệch gradient ngang).
  - [evidence/pairs/img-04__img-05.jpg](evidence/pairs/img-04__img-05.jpg) (`201Bonifacio Drive Manila 28 & 29`, `aHash = 9`): nằm ngay biên trên ngưỡng 8 chỉ cách 1 bit.
- **Hướng xử lý tiếp theo:**
  1. Không dùng `aHash` đơn lẻ để tự động gộp/xóa; bắt buộc ràng buộc cùng điều kiện (`cell_id`) hoặc kết hợp `dHash` + embedding ngữ nghĩa (CLIP/DINOv2) và giữ kiểm tra trực quan cặp vùng biên.
  2. Chặn trùng lặp ngay từ khâu nạp dữ liệu bằng mã phiên/tọa độ GPS + khoảng cách thời gian chụp (`group_id`) để chỉ tiêu thu thập luôn tính theo `scene`.

### Demo và đóng góp

- **Mã nhóm trong [submission.json](submission.json):** `K5-L23-2A202603220`
- **Đóng góp thành viên (3 thành viên):**
  - **Trịnh Vinh Khánh (`2A202603220`):** Thiết kế cấu hình thử nghiệm ([submission.json](submission.json), [config.json](config.json)), xác định trục độ phủ và chỉ tiêu ([evidence/quota.csv](evidence/quota.csv)), phát triển script phân tích & biểu đồ ([scripts/analyze_coverage.py](scripts/analyze_coverage.py)), viết bộ kiểm thử ([tests/test_submission.py](tests/test_submission.py)) và tổng hợp báo cáo.
  - **Nguyễn Thiên Phúc (`2A202603339`):** Thu thập 60 ảnh từ Wikimedia Commons, kiểm tra quyền sử dụng (`rights_status`, `share_allowed`), lập bảng [data_manifest.csv](data_manifest.csv) cùng [data/ATTRIBUTION.md](data/ATTRIBUTION.md), và gán nhãn điều kiện/mã cảnh xác minh trong [evidence/observations.csv](evidence/observations.csv).
  - **Trần Ngọc Quân (`2A202603250`):** Kiểm toán trực quan 38 cặp ảnh ứng viên trong [evidence/pairs.csv](evidence/pairs.csv) và `evidence/pairs/*.jpg`, dựng [evidence/pair_highlights.jpg](evidence/pair_highlights.jpg), phân tích 6 ca gộp sai / 3 ca bỏ sót và xây dựng kế hoạch thu bù 21 cảnh thiếu.
- **Bước đã demo và giải thích ca sai:**
  1. Chạy `python scripts/analyze_coverage.py --sync` và `pytest -v` xác nhận 60/60 checksum SHA-256 khớp, `58` ảnh trong 6 ô thu gọn còn `39` cảnh xác minh.
  2. Mở [evidence/figures/coverage_comparison.png](evidence/figures/coverage_comparison.png) và [evidence/figures/gap_heatmap.png](evidence/figures/gap_heatmap.png) để chỉ rõ 2 ô lỗ hổng ẩn (`dem_quang`, `dem_mua`) và ô trống `dem_suong`.
  3. Mở [evidence/pairs/img-03__img-38.jpg](evidence/pairs/img-03__img-38.jpg) giải thích vì sao `aHash` lưới 8×8 gộp nhầm cao tốc nắng Manila với đường sương mù New Zealand (`Hamming = 5`), chứng minh sự cần thiết của đối chiếu `scene_basis=verified`.
