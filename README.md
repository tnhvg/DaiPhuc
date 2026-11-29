# DaiPhuc – Phân tích bán hàng, dự báo nhu cầu và tối ưu tồn kho cho cửa hàng BHS Đại Phúc

Dự án thực tập tốt nghiệp (KHDL & PTKD – DUE). Dữ liệu: báo cáo "Bán hàng theo lợi nhuận" xuất từ KiotViet,
**15/07/2025 – 02/08/2026** (~202 nghìn dòng hàng).

## Luồng xử lý (mỗi bước một file, chạy theo thứ tự)

| Bước | File | Việc làm | Kết quả |
|---|---|---|---|
| B01 | `src/b01_ingest.py` | Nạp Excel, đổi tên cột, ẩn danh người bán, băm file | `data/raw/raw_sales.parquet` |
| B02 | `src/b02_clean.py` | 14 quy tắc chất lượng dữ liệu, cờ đánh dấu, chuẩn hoá nhóm hàng, tách 4 kênh, đối soát | `data/processed/stg_sales.parquet`, bảng chất lượng |
| B03 | `src/b03_marts.py` | Bảng mart: hoá đơn, ngày × mã hàng, ngày × nhóm cấp 3, lịch lễ Âm/Dương | `data/processed/mart_*.parquet` |
| B04 | `src/b04_eda.py` | Phân tích kinh doanh: xu hướng, cùng kỳ, giờ × thứ, ABC-XYZ, biên lợi nhuận, lễ Tết, giỏ hàng, hết hàng, mua sỉ, nhân viên | `reports/figures`, `reports/tables` |
| B05 | `src/b05_forecast.py`, `b05b_shap.py` | Kiểm định trượt 12 tuần: 12 mô hình (Naive, MA, SES, Croston, SBA, TSB, LightGBM Poisson/Tweedie, tổ hợp) | bảng điểm, dự báo |
| B06 | `src/b06_inventory.py` | SS, ROP, EOQ, Min, Max theo ABC; phân vị newsvendor; mô phỏng chính sách; cảnh báo tồn kho | `outputs/chinh_sach_ton_kho.csv`, `outputs/canh_bao.csv` |
| B07 | `src/b07_report.py` | Sinh báo cáo Word tự động từ các bảng/hình | `reports/Bao_cao_DaiPhuc.docx` |

## Bảo mật
- File Excel gốc và parquet **không** đưa lên git (`.gitignore`).
- Tên nhân viên được thay bằng mã `NV01…` ngay ở tầng raw; ghi chú hoá đơn không xuất ra báo cáo.

## Kết quả chính (tự sinh từ `outputs/facts_*.json`)
- Doanh thu thuần 7,74 tỷ đồng, biên gộp 10,8%; đơn lớn 1,2% số hoá đơn nhưng 15,3% doanh thu.
- 5.938 dòng có giá vốn 1,5–3 lần giá bán gây lỗ 143 triệu đồng → biên thực có thể là 12,9%.
- Cùng kỳ 15/07–02/08: hoá đơn bán lẻ/ngày -10,1%, giá trị hoá đơn 7,3%.
- Dự báo cấp nhóm cấp 3 (LGBM_Tweedie): WAPE tuần 38,0% so với 42,6% của cách nhẩm MA28 (chưa có ý nghĩa thống kê, kiểm định hai phía: Wilcoxon p = 0,54, Diebold–Mariano p = 0,61).
- Mô phỏng 8 tuần, mã A+B (σ chỉ ước lượng từ giai đoạn chọn): chính sách kết hợp fill rate 66,3% → 81,9%, tổng chi phí 62,8 → 40,2 triệu đồng; tồn kho TB 106 → 263 triệu đồng. Nhập theo phân vị cho fill rate 89,0% nhưng tồn kho TB 515 triệu đồng.

## Chạy
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt   # requirements.txt + shap, python-docx, pytest
$env:DAIPHUC_XLSX = "D:\duong\dan\file_KiotViet.xlsx"   # file gốc, không có trong repo; B07 cần thêm file mẫu Word
.venv\Scripts\python src\run_all.py           # B01 -> B07, ~15 phút
.venv\Scripts\python -m pytest -q tests        # 12 kiểm thử
.venv\Scripts\streamlit run app\app.py         # ứng dụng
```
Báo cáo: `reports/Bao_cao_DaiPhuc.docx` (mở Word → chuột phải mục lục → Update Field nếu cần).

## Ứng dụng web
Bản công khai: https://daiphuc.streamlit.app/ (trang **Nạp dữ liệu & học lại** chạy `src/hoc_lai.py`: làm sạch file mới, tự đánh giá dự báo cũ bằng `src/vong_lap.py`, học lại khi cần).

```
pipeline B04–B06 ──► app/build_payload.py ──► app/data/payload.json (chỉ số liệu tổng hợp)
                                         └──► app/DaiPhuc_web.html (bản độc lập, mở thẳng bằng trình duyệt)
Streamlit app/app.py: đọc payload.json ──► chèn vào app/daiphuc.html (HTML/CSS/JS + Chart.js) ──► nhúng toàn màn hình
```
Thanh điều hướng một hàng: Tổng quan · Danh mục sản phẩm · Phân tích kinh doanh ⌄ · Dự báo AI ⌄ (Tổng quan dự báo / Theo sản phẩm / Lịch sử dự báo)
· Cảnh báo & nhập hàng ⌄ (Cảnh báo tồn kho / Đề xuất nhập hàng / Lịch sử xử lý đề xuất) · Báo cáo cuối ngày · Phương pháp.
Dữ liệu không có số tồn kho nên **Đề xuất nhập hàng** tính lượng cần có cho 7 ngày = dự báo 7 ngày + SS, xếp theo ưu tiên
(nghi hết hàng → dự phòng sỉ (cộng thêm lượng dự phòng) → hàng tươi → theo dự báo); duyệt/bỏ qua kèm ghi chú (lưu trong trình duyệt), xuất CSV.
Ảnh trên trang Tổng quan lấy từ Unsplash (giấy phép Unsplash, dùng miễn phí), có hình SVG dự phòng khi không tải được; muốn dùng ảnh của chính cửa hàng, đặt `hero/welcome/f1/f2/f3.jpg` vào `app/assets/` rồi chạy lại `build_payload.py`.

## Báo cáo Word
`src/b07_report.py` dựng báo cáo trên **file mẫu trình bày** (bìa, cam đoan, cảm ơn, mục lục, xác nhận đơn vị thực tập, nhận xét),
rồi `src/update_word.ps1` mở bằng Word để cập nhật mục lục, số trang danh mục bảng/hình và xuất PDF.
