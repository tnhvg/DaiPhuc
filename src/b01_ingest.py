"""B01 – Nạp dữ liệu thô (tầng RAW).

- Đọc file Excel KiotViet "Bán hàng theo lợi nhuận".
- Đổi tên cột về tên chuẩn, ép kiểu; KHÔNG sửa giá trị.
- Ẩn danh người bán ngay từ tầng raw (NV01, NV02...), bỏ hậu tố {DEL}.
- Gắn mã băm nội dung file để nạp lại không nhân đôi.
Kết quả: data/raw/raw_sales.parquet, data/raw/raw_meta.json
"""
import hashlib
import json

import pandas as pd

from config import COLUMN_MAP, DATA_RAW_XLSX, DIR_RAW


def file_hash(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def main():
    print("Đọc", DATA_RAW_XLSX.name)
    df = pd.read_excel(DATA_RAW_XLSX, dtype={"Mã hàng": str, "Mã vạch": str, "Mã giao dịch": str})
    df = df.rename(columns=COLUMN_MAP)
    n0 = len(df)

    df["thoi_gian"] = pd.to_datetime(df["thoi_gian"])
    for c in ["sl", "gia_ban", "gia_von", "ln_sp", "ln_dong", "hd_tong_tien_hang", "hd_giam_gia",
              "hd_doanh_thu", "hd_gia_von", "hd_loi_nhuan", "thang_tong_tien_hang", "thang_giam_gia",
              "thang_doanh_thu", "thang_gia_von", "thang_loi_nhuan"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ["ma_hd", "ma_hang", "ma_vach", "ten_hang", "thuong_hieu", "nhom_hang", "ghi_chu", "nguoi_ban", "chi_nhanh"]:
        df[c] = df[c].astype("string").str.strip()

    # Ẩn danh người bán: sắp theo lần xuất hiện đầu tiên để mã ổn định giữa các lần chạy
    ten_ban = df["nguoi_ban"].fillna("(trống)").str.replace("{DEL}", "", regex=False).str.strip()
    df["nv_da_nghi"] = df["nguoi_ban"].fillna("").str.contains("{DEL}", regex=False)
    thu_tu = (pd.DataFrame({"ten": ten_ban, "t": df["thoi_gian"]}).groupby("ten")["t"].min().sort_values())
    ma_nv = {ten: f"NV{i+1:02d}" for i, ten in enumerate(thu_tu.index)}
    df["ma_nv"] = ten_ban.map(ma_nv)
    df = df.drop(columns=["nguoi_ban"])

    df["nguon_file"] = DATA_RAW_XLSX.name
    df["dong_goc"] = range(n0)
    df.to_parquet(DIR_RAW / "raw_sales.parquet", index=False)
    meta = {"file": DATA_RAW_XLSX.name, "sha256": file_hash(DATA_RAW_XLSX), "so_dong": n0,
            "so_cot": len(COLUMN_MAP), "tu": str(df["thoi_gian"].min()), "den": str(df["thoi_gian"].max()),
            "so_nhan_vien": len(ma_nv)}
    (DIR_RAW / "raw_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
