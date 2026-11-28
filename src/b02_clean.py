"""B02 – Làm sạch & kiểm soát chất lượng dữ liệu (tầng STAGING).

Nguyên tắc: không xoá dòng; mỗi quy tắc để lại một cờ `is_*` để lần lại được.
Kết quả:
  data/processed/stg_sales.parquet
  reports/tables/T2_chat_luong_du_lieu.csv   (vấn đề – số dòng – cách xử lý)
  reports/tables/T2_doi_soat_thang.csv        (đối soát doanh thu với KiotViet)
  reports/tables/T2_kenh_ban.csv              (phân loại kênh)
"""
import numpy as np
import pandas as pd

import config as C


# ---------------- 1. Chuẩn hoá cây nhóm hàng ----------------
SUA_NHOM_CAP1 = {  # nhóm sai cấp / sai chỗ -> đường dẫn 3 cấp chuẩn
    "Gạo": "Gạo, bột và thực phẩm khô>>Gạo các loại>>Gạo",
    "Dung Dịch Vệ Sinh": "Chăm sóc cá nhân>>Chăm sóc cơ thể>>Dung dịch vệ sinh",
    "Dưỡng Thể": "Chăm sóc cá nhân>>Chăm sóc cơ thể>>Dưỡng thể",
    "Bánh{DEL}": "Bánh, kẹo, snack>>Bánh>>Bánh khác",
    "chưa khai báo": "Chưa phân loại>>Chưa phân loại>>Chưa phân loại",
}


def chuan_hoa_nhom(s: pd.Series) -> pd.DataFrame:
    goc = s.fillna("chưa khai báo").str.replace("{DEL}", "{DEL}", regex=False).str.strip()
    sua = goc.map(SUA_NHOM_CAP1).fillna(goc)
    p = sua.str.split(">>")
    c1 = p.str[0].str.strip()
    c2 = p.str[1].str.strip()
    c3 = p.str[2].str.strip()
    thieu_cap = c2.isna() | c3.isna()
    c2 = c2.fillna(c1 + " – khác")
    c3 = c3.fillna(c2 + " – khác")
    # Thuốc lá nằm nhầm trong "Chăm sóc cá nhân > Gây Hại Sức Khỏe" -> tách thành ngành riêng
    la_thuoc = (c1 == "Chăm sóc cá nhân") & (c2 == "Gây Hại Sức Khỏe")
    c1 = c1.where(~la_thuoc, "Thuốc lá")
    c2 = c2.where(~la_thuoc, "Thuốc lá")
    c1 = c1.replace({"Khuyến mại khai chương": "Hàng khuyến mại khai trương"})
    return pd.DataFrame({"nganh": c1, "nhom2": c2, "nhom3": c3,
                         "is_nhom_sai_cap": goc.isin(SUA_NHOM_CAP1.keys()),
                         "is_nhom_thieu_cap": thieu_cap & ~goc.isin(SUA_NHOM_CAP1.keys()),
                         "is_thuoc_la_sai_nganh": la_thuoc})


# ---------------- 2. Giá vốn ----------------
def sua_gia_von(df: pd.DataFrame) -> pd.DataFrame:
    gb, gv = df["gia_ban"], df["gia_von"]
    df["is_gv_bang_0"] = (gv <= 0) & (gb > 0)
    df["is_gv_sai_don_vi"] = (gv > C.NGUONG_GIA_VON_SAI_DON_VI * gb) & (gb > 0)
    hop_le = (gv > 0) & ~df["is_gv_sai_don_vi"] & (gb > 0)
    # (a) trung vị giá vốn hợp lệ của chính mã hàng
    tv_ma = df[hop_le].groupby("ma_hang")["gia_von"].median()
    # (b) tỷ lệ giá vốn / giá bán trung vị của nhóm cấp 3 (rồi ngành)
    ty_le = (df.loc[hop_le, "gia_von"] / df.loc[hop_le, "gia_ban"])
    tl_n3 = ty_le.groupby(df.loc[hop_le, "nhom3"]).median()
    tl_ng = ty_le.groupby(df.loc[hop_le, "nganh"]).median()
    can_sua = df["is_gv_bang_0"] | df["is_gv_sai_don_vi"]
    gv_a = df["ma_hang"].map(tv_ma)
    # giá vốn mượn từ mã hàng chỉ dùng khi không vượt 3 lần giá bán của dòng này
    gv_a = gv_a.where(gv_a <= C.NGUONG_GIA_VON_SAI_DON_VI * gb)
    gv_b = gb * df["nhom3"].map(tl_n3).fillna(df["nganh"].map(tl_ng)).fillna(ty_le.median())
    df["gia_von_sach"] = np.where(can_sua, gv_a.fillna(gv_b), gv)
    df["cach_sua_gv"] = np.select(
        [~can_sua, can_sua & gv_a.notna(), can_sua & gv_a.isna()],
        ["giu_nguyen", "trung_vi_ma_hang", "ty_le_nhom3"], default="giu_nguyen")
    return df


# ---------------- 3. Kênh giao dịch ----------------
def phan_kenh(df: pd.DataFrame) -> pd.DataFrame:
    df["is_tra_hang"] = df["ma_hd"].str.startswith("TH") | (df["sl"] < 0)
    df["is_khuyen_mai_0d"] = (df["gia_ban"] <= 0) | (df["nganh"] == "Hàng khuyến mại khai trương")

    ban0 = ~df["is_tra_hang"] & ~df["is_khuyen_mai_0d"]
    hd = df[ban0].groupby("ma_hd").agg(hd_sl=("sl", "sum"), hd_tien=("dt_thuc", "sum"))
    df = df.merge(hd, left_on="ma_hd", right_index=True, how="left")
    # mức mua điển hình của mã hàng = trung vị số lượng các lần bán TRƯỚC đó (không nhìn tương lai)
    df = df.sort_values(["ma_hang", "thoi_gian"]).reset_index(drop=True)
    ban = ~df["is_tra_hang"] & ~df["is_khuyen_mai_0d"]
    don_lon_hd = (df["hd_sl"] >= C.NGUONG_DON_LON_HD_SL) | (df["hd_tien"] >= C.NGUONG_DON_LON_HD_TIEN)
    df["sl_dien_hinh"] = (df["sl"].where(ban).groupby(df["ma_hang"])
                          .transform(lambda s: s.shift().expanding(min_periods=3).median()))
    don_lon_dong = (df["sl"] >= C.NGUONG_DON_LON_SL_DONG) & (
        df["sl_dien_hinh"].isna() | (df["sl"] >= C.HE_SO_DIEN_HINH * df["sl_dien_hinh"]))
    don_lon_dong_hd = don_lon_dong.groupby(df["ma_hd"]).transform("max")

    df["kenh"] = np.select(
        [df["is_tra_hang"], df["is_khuyen_mai_0d"], ban & (don_lon_hd | don_lon_dong_hd)],
        ["TRA_HANG", "KHUYEN_MAI_0D", "DON_LON"], default="BAN_LE")
    df["ly_do_don_lon"] = np.select(
        [df["kenh"].ne("DON_LON"), don_lon_hd & (df["hd_tien"] >= C.NGUONG_DON_LON_HD_TIEN),
         don_lon_hd], ["", "hoa_don_>=3tr", "hoa_don_>=100sp"], default="dong_bat_thuong")
    return df.sort_values(["thoi_gian", "ma_hd"]).reset_index(drop=True)


def main():
    raw = pd.read_parquet(C.DIR_RAW / "raw_sales.parquet")
    df = raw.copy()
    n = len(df)

    df = pd.concat([df, chuan_hoa_nhom(df["nhom_hang"])], axis=1)

    # Phân bổ giảm giá cấp hoá đơn xuống từng dòng (giá bán/SP là giá TRƯỚC giảm giá hoá đơn)
    ty_le_hd = np.where(df["hd_tong_tien_hang"] != 0, df["hd_doanh_thu"] / df["hd_tong_tien_hang"], 1.0)
    df["tien_hang"] = df["sl"] * df["gia_ban"]
    df["dt_thuc"] = df["tien_hang"] * ty_le_hd
    df["is_co_giam_gia_hd"] = df["hd_giam_gia"] != 0

    df = sua_gia_von(df)
    df["gia_von_dong"] = df["sl"] * df["gia_von_sach"]
    df["ln_thuc"] = df["dt_thuc"] - df["gia_von_dong"]
    df["is_sl_le"] = (df["sl"] % 1) != 0
    df["is_thieu_ma_vach"] = df["ma_vach"].isna()
    df["is_thieu_thuong_hieu"] = df["thuong_hieu"].isna()
    df["is_ban_lo_dong"] = (df["ln_thuc"] < 0) & (df["sl"] > 0) & (df["gia_ban"] > 0)

    df = phan_kenh(df)

    df["ngay"] = df["thoi_gian"].dt.normalize()
    df["gio"] = df["thoi_gian"].dt.hour
    df["thu"] = df["thoi_gian"].dt.day_of_week
    df["thang"] = df["thoi_gian"].dt.to_period("M").astype(str)
    df["tuan"] = df["thoi_gian"].dt.to_period("W-SUN").dt.start_time
    df.to_parquet(C.DIR_STG / "stg_sales.parquet", index=False)

    # ---------- Bảng chất lượng dữ liệu ----------
    ngay_du = pd.date_range(df["ngay"].min(), df["ngay"].max())
    ngay_dong = sorted(set(ngay_du) - set(df["ngay"].unique()))
    rows = [
        ("Dòng trùng (mã HĐ, mã hàng, thời gian, SL, giá)", int(raw.duplicated(["ma_hd", "ma_hang", "thoi_gian", "sl", "gia_ban"]).sum()), "Kiểm tra khoá; không phát hiện trùng"),
        ("Phiếu trả hàng (mã TH, SL âm)", int(df["is_tra_hang"].sum()), "Gắn cờ is_tra_hang; tách kênh TRA_HANG, không tính vào nhu cầu"),
        ("Hàng 0 đồng / khuyến mại khai trương", int(df["is_khuyen_mai_0d"].sum()), "Tách kênh KHUYEN_MAI_0D; loại khỏi biên lợi nhuận và dự báo"),
        ("Giá vốn bằng 0", int(df["is_gv_bang_0"].sum()), "Điền trung vị giá vốn của mã; nếu không có thì theo tỷ lệ giá vốn/giá bán nhóm cấp 3"),
        ("Giá vốn > 3 lần giá bán (nghi sai đơn vị)", int(df["is_gv_sai_don_vi"].sum()), "Thay giá vốn như trên; báo cáo riêng khoản 'lỗ giả'"),
        ("Giảm giá cấp hoá đơn chưa phân bổ xuống dòng", int(df["is_co_giam_gia_hd"].sum()), "Phân bổ theo tỷ lệ tiền hàng của dòng trong hoá đơn"),
        ("Nhóm hàng nằm sai cấp / nhóm đã xoá / chưa khai báo", int(df["is_nhom_sai_cap"].sum()), "Ánh xạ về đường dẫn 3 cấp chuẩn"),
        ("Nhóm hàng chỉ có 1–2 cấp", int(df["is_nhom_thieu_cap"].sum()), "Bổ sung cấp còn thiếu theo cấp trên ('… – khác')"),
        ("Thuốc lá xếp trong ngành Chăm sóc cá nhân", int(df["is_thuoc_la_sai_nganh"].sum()), "Tách thành ngành 'Thuốc lá' riêng"),
        ("Số lượng lẻ (hàng cân ký)", int(df["is_sl_le"].sum()), "Giữ nguyên; chú ý khi làm tròn đặt hàng"),
        ("Thiếu mã vạch", int(df["is_thieu_ma_vach"].sum()), "Không ảnh hưởng phân tích; dùng mã hàng làm khoá"),
        ("Thiếu thương hiệu", int(df["is_thieu_thuong_hieu"].sum()), "Không dùng thương hiệu làm biến bắt buộc"),
        ("Tên nhân viên (dữ liệu cá nhân)", n, "Ẩn danh thành NV01…NV11 ngay ở tầng raw"),
        ("Ngày không có giao dịch (đóng cửa)", len(ngay_dong), "Đánh dấu ngày đóng cửa; không coi là nhu cầu bằng 0"),
    ]
    qa = pd.DataFrame(rows, columns=["Vấn đề", "Số dòng / ngày", "Cách xử lý"])
    qa["Tỷ lệ"] = np.where(qa.index == 13, np.nan, qa["Số dòng / ngày"] / n)
    qa.to_csv(C.DIR_TAB / "T2_chat_luong_du_lieu.csv", index=False, encoding="utf-8-sig")
    pd.Series([d.date() for d in ngay_dong], name="ngay_dong_cua").to_csv(C.DIR_TAB / "T2_ngay_dong_cua.csv", index=False)

    # ---------- Đối soát với tổng tháng của KiotViet ----------
    ds = df.groupby("thang_kv").agg(dt_tinh_lai=("dt_thuc", "sum"), dt_kiotviet=("thang_doanh_thu", "first"),
                                     gv_kiotviet=("thang_gia_von", "first"), gv_goc=("gia_von", lambda s: (s * df.loc[s.index, "sl"]).sum()))
    ds["chenh_lech_dt"] = ds["dt_tinh_lai"] - ds["dt_kiotviet"]
    ds["chenh_lech_gv"] = ds["gv_goc"] - ds["gv_kiotviet"]
    ds.index = pd.to_datetime(ds.index, format="%m-%Y")
    ds = ds.sort_index()
    ds.index = ds.index.strftime("%m/%Y")
    ds.to_csv(C.DIR_TAB / "T2_doi_soat_thang.csv", encoding="utf-8-sig")
    hd = df.groupby("ma_hd").agg(a=("dt_thuc", "sum"), b=("hd_doanh_thu", "first"))
    ty_le_khop = float((abs(hd["a"] - hd["b"]) <= 1).mean())

    # ---------- Kênh ----------
    k = df.groupby("kenh").agg(so_dong=("sl", "size"), so_hd=("ma_hd", "nunique"), so_luong=("sl", "sum"),
                               doanh_thu=("dt_thuc", "sum"), loi_nhuan=("ln_thuc", "sum"))
    k["ty_trong_hd"] = k["so_hd"] / df["ma_hd"].nunique()
    k["ty_trong_dt"] = k["doanh_thu"] / df["dt_thuc"].sum()
    k["bien_ln"] = k["loi_nhuan"] / k["doanh_thu"]
    k.to_csv(C.DIR_TAB / "T2_kenh_ban.csv", encoding="utf-8-sig")
    print(qa.to_string())
    print(ds.to_string())
    print("Tỷ lệ hoá đơn khớp ±1đ:", round(ty_le_khop, 4))
    print(k.to_string())
    print(df.groupby("ly_do_don_lon").ma_hd.nunique())


if __name__ == "__main__":
    main()
