"""B03 – Bảng MART phục vụ phân tích và dự báo.

mart_hoa_don        : mỗi hoá đơn một dòng
mart_ngay_cua_hang  : mỗi ngày (kể cả ngày đóng cửa) × kênh
mart_ngay_ma_hang   : lưới đầy đủ ngày × mã hàng, chỉ kênh BÁN LẺ (ngày không bán = 0, ngày đóng cửa = NaN)
mart_ngay_nhom3     : lưới đầy đủ ngày × nhóm cấp 3, kênh BÁN LẺ
lich_le             : các dịp lễ Dương/Âm lịch đổi ra ngày cụ thể + cửa sổ ảnh hưởng
"""
from datetime import date

import numpy as np
import pandas as pd
from lunardate import LunarDate

import config as C


def lich_le(nam_bd, nam_kt):
    rows = []
    for ten, md, loai, (truoc, sau) in C.LE_CHUAN:
        m, d = map(int, md.split("-"))
        for nam in range(nam_bd, nam_kt + 1):
            try:
                ng = LunarDate(nam, m, d).toSolarDate() if loai == "am" else date(nam, m, d)
            except ValueError:
                continue
            rows.append((ten, pd.Timestamp(ng), loai, truoc, sau))
    lich = pd.DataFrame(rows, columns=["ten_dip", "ngay_le", "loai_lich", "truoc", "sau"]).sort_values("ngay_le")
    cs = [(r.ten_dip, r.ngay_le, r.ngay_le + pd.Timedelta(days=k), k)
          for r in lich.itertuples() for k in range(-r.truoc, r.sau + 1)]
    return lich.reset_index(drop=True), pd.DataFrame(cs, columns=["ten_dip", "ngay_le", "ngay", "lech"])


def luoi_day_du(ban, khoa, ngay_all, ngay_mo):
    g = ban.groupby(["ngay", khoa]).agg(sl=("sl", "sum"), dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"),
                                        so_hd=("ma_hd", "nunique"), gia_tb=("gia_ban", "median")).reset_index()
    idx = pd.MultiIndex.from_product([ngay_all, sorted(ban[khoa].unique())], names=["ngay", khoa])
    g = g.set_index(["ngay", khoa]).reindex(idx).reset_index()
    for c in ["sl", "dt", "ln", "so_hd"]:
        g[c] = g[c].fillna(0.0)
    g["mo_cua"] = g["ngay"].isin(ngay_mo)
    g.loc[~g["mo_cua"], ["sl", "dt", "ln", "so_hd"]] = np.nan
    return g


def main():
    df = pd.read_parquet(C.DIR_STG / "stg_sales.parquet")
    ngay_all = pd.date_range(df["ngay"].min(), df["ngay"].max())
    ngay_mo = set(df["ngay"].unique())

    # ---------- hoá đơn ----------
    hd = (df.groupby("ma_hd").agg(thoi_gian=("thoi_gian", "first"), ngay=("ngay", "first"), gio=("gio", "first"),
                                  thu=("thu", "first"), ma_nv=("ma_nv", "first"),
                                  kenh=("kenh", lambda s: s.mode().iat[0]), so_dong=("ma_hang", "size"),
                                  so_ma=("ma_hang", "nunique"), so_nhom3=("nhom3", "nunique"),
                                  sl=("sl", "sum"), dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"),
                                  giam_gia=("hd_giam_gia", "first")).reset_index())
    hd.to_parquet(C.DIR_STG / "mart_hoa_don.parquet", index=False)

    # ---------- ngày × kênh ----------
    nk = df.groupby(["ngay", "kenh"]).agg(dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"), sl=("sl", "sum"),
                                          so_hd=("ma_hd", "nunique")).reset_index()
    nk = nk.pivot(index="ngay", columns="kenh").reindex(ngay_all)
    nk.columns = [f"{a}_{b}" for a, b in nk.columns]
    nk = nk.fillna(0.0)
    nk["mo_cua"] = nk.index.isin(ngay_mo)
    nk.index.name = "ngay"
    nk.reset_index().to_parquet(C.DIR_STG / "mart_ngay_cua_hang.parquet", index=False)

    ban = df[df["kenh"] == "BAN_LE"]
    sku = luoi_day_du(ban, "ma_hang", ngay_all, ngay_mo)
    info = (ban.sort_values("thoi_gian").groupby("ma_hang")
            .agg(ten_hang=("ten_hang", "last"), nganh=("nganh", "last"), nhom2=("nhom2", "last"),
                 nhom3=("nhom3", "last"), gia_ban=("gia_ban", "median"), gia_von=("gia_von_sach", "median")))
    sku.to_parquet(C.DIR_STG / "mart_ngay_ma_hang.parquet", index=False)
    info.reset_index().to_parquet(C.DIR_STG / "dim_ma_hang.parquet", index=False)

    n3 = luoi_day_du(ban, "nhom3", ngay_all, ngay_mo)
    n3 = n3.merge(ban.groupby("nhom3")[["nganh", "nhom2"]].agg(lambda s: s.mode().iat[0]).reset_index(), on="nhom3")
    n3.to_parquet(C.DIR_STG / "mart_ngay_nhom3.parquet", index=False)

    lich, cs = lich_le(ngay_all.min().year, ngay_all.max().year + 1)
    lich.to_parquet(C.DIR_STG / "lich_le.parquet", index=False)
    cs.to_parquet(C.DIR_STG / "lich_le_cua_so.parquet", index=False)
    print("hoá đơn", hd.shape, "| ngày×mã", sku.shape, "| ngày×nhóm3", n3.shape, "| lễ", lich.shape)
    print(lich[(lich.ngay_le >= ngay_all.min()) & (lich.ngay_le <= ngay_all.max() + pd.Timedelta(days=60))].to_string())


if __name__ == "__main__":
    main()
