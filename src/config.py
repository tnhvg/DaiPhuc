"""Cấu hình chung cho toàn bộ pipeline phân tích BHS Đại Phúc.

Mọi tham số nghiệp vụ (ngưỡng, mức phục vụ, chi phí...) đặt tại đây để dễ
giải thích trong báo cáo và dễ chỉnh khi chạy lại.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Có thể chạy pipeline trên file khác / thư mục làm việc khác (dùng khi nạp dữ liệu mới trên web):
#   DAIPHUC_XLSX = đường dẫn file KiotViet ; DAIPHUC_WORK = thư mục ghi toàn bộ kết quả trung gian
DATA_RAW_XLSX = Path(os.environ.get("DAIPHUC_XLSX", ROOT.parent / "Data anh Đức" / "DaiPhuc2025-07-15_2026-08-02.xlsx"))
_WORK = Path(os.environ["DAIPHUC_WORK"]) if os.environ.get("DAIPHUC_WORK") else None
DIR_RAW = (_WORK or ROOT / "data") / "raw"
DIR_STG = (_WORK or ROOT / "data") / "processed"
DIR_FIG = (_WORK or ROOT / "reports") / "figures"
DIR_TAB = (_WORK or ROOT / "reports") / "tables"
DIR_OUT = _WORK / "outputs" if _WORK else ROOT / "outputs"
# Chế độ nhanh (máy chủ web miễn phí): ít mốc huấn luyện hơn, ít cây hơn
NHANH = os.environ.get("DAIPHUC_NHANH") == "1"
for _d in (DIR_RAW, DIR_STG, DIR_FIG, DIR_TAB, DIR_OUT):
    _d.mkdir(parents=True, exist_ok=True)

SEED = 42

# ---------- Ánh xạ cột KiotViet -> tên chuẩn ----------
COLUMN_MAP = {
    "Thời gian": "thang_kv",
    "Tổng tiền hàng (theo thời gian)": "thang_tong_tien_hang",
    "Giảm giá (theo thời gian)": "thang_giam_gia",
    "Doanh thu (theo thời gian)": "thang_doanh_thu",
    "Tổng giá vốn (theo thời gian)": "thang_gia_von",
    "Lợi nhuận gộp (theo thời gian)": "thang_loi_nhuan",
    "Mã giao dịch": "ma_hd",
    "Chi nhánh": "chi_nhanh",
    "Người bán": "nguoi_ban",
    "Ghi chú": "ghi_chu",
    "Thời gian (theo giao dịch)": "thoi_gian",
    "Tổng tiền hàng (theo giao dịch)": "hd_tong_tien_hang",
    "Giảm giá (theo giao dịch)": "hd_giam_gia",
    "Doanh thu (theo giao dịch)": "hd_doanh_thu",
    "Tổng giá vốn (theo giao dịch)": "hd_gia_von",
    "Lợi nhuận gộp (theo giao dịch)": "hd_loi_nhuan",
    "Mã hàng": "ma_hang",
    "Mã vạch": "ma_vach",
    "Tên hàng": "ten_hang",
    "Thương hiệu": "thuong_hieu",
    "Nhóm hàng(3 Cấp)": "nhom_hang",
    "SL": "sl",
    "Giá bán/SP": "gia_ban",
    "Giá vốn/SP": "gia_von",
    "Lợi nhuận/SP": "ln_sp",
    "Tổng lợi nhuận hàng hóa": "ln_dong",
}

# ---------- Quy tắc làm sạch & kênh bán ----------
NGUONG_GIA_VON_SAI_DON_VI = 3.0      # giá vốn > 3 × giá bán -> nghi nhập sai đơn vị
NGUONG_DON_LON_SL_DONG = 48          # 1 dòng >= 48 sản phẩm và >= 6 lần mức mua điển hình
HE_SO_DIEN_HINH = 6.0
NGUONG_DON_LON_HD_SL = 100           # cả hoá đơn >= 100 sản phẩm
NGUONG_DON_LON_HD_TIEN = 3_000_000   # hoặc >= 3 triệu đồng
TU_KHOA_TO_CHUC = ["công ty", "cty", "trường", "ubnd", "cơ quan", "văn phòng", "vp ", "hội", "đoàn", "xuất hoá đơn", "xuất hóa đơn", "vat"]
TU_KHOA_NOI_BO = ["nội bộ", "noi bo", "xuất dùng", "dùng nội bộ", "test", "hủy", "huỷ", "hỏng", "tặng", "khuyến mãi khai trương", "km khai trương"]

# ---------- Dự báo ----------
HORIZON = 7                    # nhập hàng theo tuần
SO_MOC_KIEM_DINH = 12          # rolling-origin 12 tuần
SO_MOC_CHON = 4                # 4 mốc đầu để chọn mô hình, 8 mốc sau để chấm điểm
MIN_NGAY_CO_BAN = 20           # nhóm có < 20 ngày có bán: "chưa đủ dữ liệu"
TIEU_CHI_CHON = {"nhom3": "WAPE_tuan", "ma_hang": "RMSE"}  # nhóm 3: lập kế hoạch tuần; mã hàng: ước lượng σ cho SS
NGUONG_BIAS_CHON = 0.10        # chỉ chọn mô hình có |Bias| <= 10% ở giai đoạn chọn

# ---------- ABC-XYZ & tồn kho (theo cách làm P16-P22) ----------
NGUONG_A, NGUONG_B = 0.80, 0.95
NGUONG_X, NGUONG_Y = 0.5, 1.0
MUC_PHUC_VU = {"A": 0.98, "B": 0.95, "C": 0.90}
CHI_PHI_DAT_HANG = 30_000      # S: chi phí mỗi lần đặt hàng (đồng) - giả định, có phân tích độ nhạy
TY_LE_CHI_PHI_LUU = 0.20       # H = 20% giá vốn / năm
LEAD_TIME_MAC_DINH = 3         # ngày chờ hàng (không có dữ liệu nhà cung cấp -> giả định)
NGUONG_TON_NHIEU_NGAY = 60

# ---------- Lễ (Dương lịch / Âm lịch) ----------
LE_CHUAN = [
    ("Tết Dương lịch", "01-01", "duong", (2, 1)),
    ("Valentine", "02-14", "duong", (3, 0)),
    ("Quốc tế Phụ nữ 8/3", "03-08", "duong", (3, 0)),
    ("Giải phóng miền Nam 30/4", "04-30", "duong", (2, 2)),
    ("Quốc tế Thiếu nhi 1/6", "06-01", "duong", (2, 0)),
    ("Quốc khánh 2/9", "09-02", "duong", (2, 1)),
    ("Phụ nữ Việt Nam 20/10", "10-20", "duong", (3, 0)),
    ("Halloween", "10-31", "duong", (2, 0)),
    ("Nhà giáo Việt Nam 20/11", "11-20", "duong", (2, 0)),
    ("Giáng sinh", "12-24", "duong", (3, 1)),
    ("Tết Nguyên đán", "01-01", "am", (14, 5)),
    ("Rằm tháng Giêng", "01-15", "am", (2, 0)),
    ("Giỗ Tổ Hùng Vương", "03-10", "am", (1, 0)),
    ("Tết Đoan Ngọ", "05-05", "am", (2, 0)),
    ("Vu Lan / Rằm tháng 7", "07-15", "am", (3, 0)),
    ("Trung thu", "08-15", "am", (7, 0)),
    ("Ông Công Ông Táo", "12-23", "am", (2, 0)),
]
K_LAN_QUAN_SAT = 1.0           # co hệ số lễ về 1: thấy n lần thì giữ n/(n+k) mức tăng/giảm
K_ON_DINH = 30.0               # co hệ số của nhóm hàng bán ít về hệ số ngành

# Màu sắc thống nhất cho biểu đồ
MAU = {
    "chinh": "#1f4e79", "phu": "#2e86c1", "nhan": "#c0392b", "xam": "#7f8c8d",
    "xanh": "#27ae60", "cam": "#e67e22", "tim": "#8e44ad",
}
