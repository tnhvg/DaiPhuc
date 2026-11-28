"""Ứng dụng Streamlit cho chủ cửa hàng BHS Đại Phúc.

Chạy:  .venv\\Scripts\\streamlit run app\\app.py
Chỉ đọc các bảng ĐÃ TỔNG HỢP trong reports/ và outputs/ (không đọc dữ liệu giao dịch gốc).
"""
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
TAB, OUT, FIG = ROOT / "reports" / "tables", ROOT / "outputs", ROOT / "reports" / "figures"

st.set_page_config(page_title="BHS Đại Phúc – Phân tích & nhập hàng", layout="wide")
st.title("BHS Đại Phúc – Phân tích bán hàng, dự báo và nhập hàng")


@st.cache_data
def doc(p, **kw):
    return pd.read_csv(p, **kw)


tabs = st.tabs(["Tổng quan", "Ngành hàng & biên", "ABC–XYZ", "Dự báo & chính sách", "Cảnh báo", "Kiểm tra tồn kho"])

with tabs[0]:
    st.dataframe(doc(TAB / "T2_tong_quan.csv"), hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    c1.image(str(FIG / "H3_1_doanh_thu_thang.png")); c2.image(str(FIG / "H3_4_gio_thu.png"))
    st.image(str(FIG / "H3_2_khach_aov_tuan.png"))

with tabs[1]:
    st.image(str(FIG / "H3_5_ma_tran_bien.png"))
    st.dataframe(doc(TAB / "T3_ma_tran_nhom2.csv"), hide_index=True, width="stretch")
    st.subheader("Mã hàng lỗ nhiều nhất")
    st.dataframe(doc(TAB / "T3_ma_hang_lo_nhieu_nhat.csv"), hide_index=True, width="stretch")

with tabs[2]:
    st.image(str(FIG / "H3_6_abc_xyz.png"))
    st.dataframe(doc(TAB / "T3_abc_xyz_so_ma.csv"), width="stretch")

with tabs[3]:
    st.image(str(FIG / "H4_2_so_sanh_mo_hinh.png"))
    cs = doc(OUT / "chinh_sach_ton_kho.csv", dtype={"ma_hang": str})
    q = st.text_input("Tìm mã / tên hàng")
    if q:
        cs = cs[cs["ma_hang"].str.contains(q, case=False) | cs["ten"].str.contains(q, case=False, na=False)]
    st.dataframe(cs, hide_index=True, width="stretch")
    st.download_button("Tải bảng chính sách (CSV)", cs.to_csv(index=False).encode("utf-8-sig"), "chinh_sach_ton_kho.csv")

with tabs[4]:
    cb = doc(OUT / "canh_bao.csv", dtype={"ma_hang": str})
    loai = st.multiselect("Loại cảnh báo", sorted(cb["loai"].unique()), default=sorted(cb["loai"].unique()))
    st.dataframe(cb[cb["loai"].isin(loai)], hide_index=True, width="stretch")

with tabs[5]:
    st.write("Tải file CSV gồm 2 cột `ma_hang`, `ton_hien_tai` (và tuỳ chọn `hang_dang_ve`) để xếp mức cảnh báo theo chính sách Min/Max.")
    f = st.file_uploader("File tồn kho", type="csv")
    if f is not None:
        ton = pd.read_csv(f, dtype={"ma_hang": str})
        cs = doc(OUT / "chinh_sach_ton_kho.csv", dtype={"ma_hang": str})
        m = cs.merge(ton, on="ma_hang", how="inner")
        m["hang_dang_ve"] = m.get("hang_dang_ve", 0)
        m["ton_kha_dung"] = m["ton_hien_tai"] + m["hang_dang_ve"].fillna(0)
        nhu_cau_ngay = m["d"].where(m["d"] > 0)
        m["so_ngay_du_ban"] = m["ton_hien_tai"] / nhu_cau_ngay

        def muc(r):
            if r.ton_hien_tai <= 0 and r.d > 0:
                return "1-DA_HET_HANG"
            if r.ton_kha_dung < r.du_bao_7_ngay:
                return "2-SAP_HET_7_NGAY"
            if r.ton_kha_dung <= r.Min:
                return "3-CHAM_MUC_TOI_THIEU"
            if pd.notna(r.so_ngay_du_ban) and r.so_ngay_du_ban > 60:
                return "5-TON_QUA_NHIEU"
            return "6-BINH_THUONG"
        m["muc_canh_bao"] = m.apply(muc, axis=1)
        m["nen_nhap"] = (m["Max"] - m["ton_kha_dung"]).clip(lower=0).where(m["muc_canh_bao"] < "4")
        m["tien_dong_von"] = ((m["ton_hien_tai"] - 60 * m["d"]).clip(lower=0) * m["gia_von"]).where(m["muc_canh_bao"].str.startswith("5"))
        st.dataframe(m.sort_values("muc_canh_bao")[["ma_hang", "ten", "abc", "ton_hien_tai", "hang_dang_ve", "Min", "Max", "du_bao_7_ngay",
                                                   "so_ngay_du_ban", "muc_canh_bao", "nen_nhap", "tien_dong_von"]], hide_index=True, width="stretch")
