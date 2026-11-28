"""Kiểm thử tự động: chạy  .venv\\Scripts\\python -m pytest -q  (cần chạy B01–B06 trước)."""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config as C  # noqa: E402
from b02_clean import chuan_hoa_nhom  # noqa: E402
from b03_marts import lich_le  # noqa: E402
from b05_forecast import croston_family, diem  # noqa: E402

STG = C.DIR_STG / "stg_sales.parquet"
can_du_lieu = pytest.mark.skipif(not STG.exists(), reason="chưa chạy B02")


# ---------- quy tắc thuần (không cần dữ liệu) ----------
def test_chuan_hoa_nhom_tach_thuoc_la_va_bo_sung_cap():
    s = pd.Series(["Chăm sóc cá nhân>>Gây Hại Sức Khỏe>>Thuốc Lá", "Gạo", "Đồ uống", "Bánh{DEL}"])
    r = chuan_hoa_nhom(s)
    assert r.loc[0, "nganh"] == "Thuốc lá"
    assert r.loc[1, "nhom3"] == "Gạo" and r.loc[1, "nganh"].startswith("Gạo, bột")
    assert r.loc[2, "nhom2"] == "Đồ uống – khác" and r.loc[2, "nhom3"] == "Đồ uống – khác – khác"
    assert r.loc[3, "nhom2"] == "Bánh"


def test_lich_am_doi_dung_ngay_tet_2026():
    lich, cs = lich_le(2026, 2026)
    tet = lich.loc[lich.ten_dip == "Tết Nguyên đán", "ngay_le"].iloc[0]
    assert tet.date() == date(2026, 2, 17)
    trung_thu = lich.loc[lich.ten_dip == "Trung thu", "ngay_le"].iloc[0]
    assert trung_thu.date() == date(2026, 9, 25)


def test_croston_sba_tsb_tren_chuoi_deu():
    V = np.tile([[2.0], [0.0]], (50, 1))  # bán 2 cách ngày -> nhu cầu TB 1/ngày
    cro, sba, tsb = croston_family(V)
    assert abs(cro[0] - 1.0) < 0.05
    assert sba[0] < cro[0]                   # SBA hiệu chỉnh lệch dương
    assert abs(tsb[0] - 1.0) < 0.1


def test_croston_khong_lech_khi_chuoi_rat_thua():
    V = np.zeros((180, 1)); V[::30] = 6.0     # 6 sản phẩm mỗi 30 ngày -> 0,2/ngày
    cro, sba, _ = croston_family(V)
    assert 0.1 < sba[0] < 0.3


def test_diem_wape_bias():
    df = pd.DataFrame({"id": ["a"] * 4, "goc": [1] * 4, "y": [1, 0, 3, 0], "m": [1, 1, 1, 1]})
    r = diem(df, "m")
    assert r["WAPE"] == pytest.approx(4 / 4)
    assert r["Bias"] == pytest.approx(0.0)


# ---------- bất biến trên dữ liệu thật ----------
@can_du_lieu
def test_doi_soat_hoa_don_khop_1_dong():
    df = pd.read_parquet(STG)
    hd = df.groupby("ma_hd").agg(a=("dt_thuc", "sum"), b=("hd_doanh_thu", "first"))
    assert (abs(hd.a - hd.b) <= 1).mean() == 1.0


@can_du_lieu
def test_khong_xoa_dong_va_khong_trung():
    raw = pd.read_parquet(C.DIR_RAW / "raw_sales.parquet")
    df = pd.read_parquet(STG)
    assert len(raw) == len(df)
    assert not df.duplicated(["ma_hd", "ma_hang", "thoi_gian", "sl", "gia_ban"]).any()


@can_du_lieu
def test_moi_dong_dung_mot_kenh_va_tra_hang_am():
    df = pd.read_parquet(STG)
    assert set(df.kenh.unique()) <= {"BAN_LE", "DON_LON", "TRA_HANG", "KHUYEN_MAI_0D"}
    assert (df.loc[df.kenh == "TRA_HANG", "sl"] < 0).all()
    assert (df.loc[df.kenh == "BAN_LE", "sl"] > 0).all()


@can_du_lieu
def test_an_danh_nhan_vien():
    df = pd.read_parquet(STG)
    assert "nguoi_ban" not in df.columns
    assert df.ma_nv.str.fullmatch(r"NV\d{2}").all()


@can_du_lieu
def test_gia_von_sach_hop_le():
    df = pd.read_parquet(STG)
    b = df[(df.gia_ban > 0) & (df.sl > 0)]
    assert (b.gia_von_sach > 0).all()
    assert (b.gia_von_sach <= C.NGUONG_GIA_VON_SAI_DON_VI * b.gia_ban + 1e-6).all()


@can_du_lieu
def test_luoi_ngay_ma_hang_day_du():
    sku = pd.read_parquet(C.DIR_STG / "mart_ngay_ma_hang.parquet")
    n_ngay, n_ma = sku.ngay.nunique(), sku.ma_hang.nunique()
    assert len(sku) == n_ngay * n_ma
    assert sku.loc[~sku.mo_cua, "sl"].isna().all()


@pytest.mark.skipif(not (C.DIR_OUT / "chinh_sach_ton_kho.csv").exists(), reason="chưa chạy B06")
def test_chinh_sach_min_max_nhat_quan():
    cs = pd.read_csv(C.DIR_OUT / "chinh_sach_ton_kho.csv")
    assert (cs["Min"] == cs["ROP"]).all()
    assert (cs["Max"] >= cs["Min"]).all()
    assert (cs["SS"] >= 0).all()
