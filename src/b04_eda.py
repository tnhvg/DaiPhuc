"""B04 – Phân tích kinh doanh (Chương 3 của báo cáo).

Mỗi hàm = một mục phân tích, xuất hình (reports/figures/H3_*.png), bảng (reports/tables/T3_*.csv)
và các con số chính vào outputs/facts_eda.json để báo cáo trích dẫn đúng số liệu.
"""
import json

import numpy as np
import pandas as pd

import config as C
from plot_style import fmt_int, fmt_pct, fmt_trieu, plt, save, vn_number

FACTS = {}
THU_VN = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def load():
    df = pd.read_parquet(C.DIR_STG / "stg_sales.parquet")
    hd = pd.read_parquet(C.DIR_STG / "mart_hoa_don.parquet")
    nk = pd.read_parquet(C.DIR_STG / "mart_ngay_cua_hang.parquet")
    return df, hd, nk


# ---------------- 3.1 Tổng quan ----------------
def tong_quan(df, hd, nk):
    ban = df[df["kenh"].isin(["BAN_LE", "DON_LON"])]
    so_ngay_mo = int(nk["mo_cua"].sum())
    t = {
        "tu_ngay": str(df["ngay"].min().date()), "den_ngay": str(df["ngay"].max().date()),
        "so_dong": len(df), "so_hoa_don": int(df["ma_hd"].nunique()), "so_ma_hang": int(df["ma_hang"].nunique()),
        "so_nganh": int(df["nganh"].nunique()), "so_nhom2": int(df["nhom2"].nunique()), "so_nhom3": int(df["nhom3"].nunique()),
        "so_ngay_lich": len(nk), "so_ngay_mo": so_ngay_mo, "so_nhan_vien": int(df["ma_nv"].nunique()),
        "doanh_thu": float(df["dt_thuc"].sum()), "loi_nhuan": float(df.loc[df.kenh.isin(["BAN_LE", "DON_LON"]), "ln_thuc"].sum()),
        "dt_ngay_mo": float(df["dt_thuc"].sum() / so_ngay_mo),
        "hd_ngay_mo": float(hd.loc[hd.kenh == "BAN_LE", "ma_hd"].count() / so_ngay_mo),
        "aov_ban_le": float(hd.loc[hd.kenh == "BAN_LE", "dt"].mean()),
        "aov_ban_le_tv": float(hd.loc[hd.kenh == "BAN_LE", "dt"].median()),
        "so_dong_tb_hd": float(hd.loc[hd.kenh == "BAN_LE", "so_dong"].mean()),
    }
    t["bien_ln"] = t["loi_nhuan"] / ban["dt_thuc"].sum()
    FACTS["tong_quan"] = t
    rows = [("Thời gian dữ liệu", f"{pd.Timestamp(t['tu_ngay']):%d/%m/%Y} – {pd.Timestamp(t['den_ngay']):%d/%m/%Y}"),
            ("Số ngày theo lịch / số ngày mở cửa", f"{t['so_ngay_lich']} / {t['so_ngay_mo']}"),
            ("Số dòng hàng (sau làm sạch, không xoá dòng)", vn_number(t["so_dong"])),
            ("Số hoá đơn", vn_number(t["so_hoa_don"])),
            ("Số mã hàng", vn_number(t["so_ma_hang"])),
            ("Số ngành / nhóm cấp 2 / nhóm cấp 3", f"{t['so_nganh']} / {t['so_nhom2']} / {t['so_nhom3']}"),
            ("Số nhân viên bán hàng (đã ẩn danh)", str(t["so_nhan_vien"])),
            ("Tổng doanh thu thuần (triệu đồng)", vn_number(t["doanh_thu"] / 1e6, 1)),
            ("Tổng lợi nhuận gộp (triệu đồng)", vn_number(t["loi_nhuan"] / 1e6, 1)),
            ("Biên lợi nhuận gộp", vn_number(t["bien_ln"] * 100, 1) + "%"),
            ("Doanh thu trung bình mỗi ngày mở cửa (triệu đồng)", vn_number(t["dt_ngay_mo"] / 1e6, 2)),
            ("Hoá đơn bán lẻ trung bình mỗi ngày", vn_number(t["hd_ngay_mo"], 1)),
            ("Giá trị hoá đơn bán lẻ trung bình / trung vị (đồng)", f"{vn_number(t['aov_ban_le'])} / {vn_number(t['aov_ban_le_tv'])}"),
            ("Số dòng hàng trung bình mỗi hoá đơn bán lẻ", vn_number(t["so_dong_tb_hd"], 2))]
    pd.DataFrame(rows, columns=["Chỉ tiêu", "Giá trị"]).to_csv(C.DIR_TAB / "T2_tong_quan.csv", index=False, encoding="utf-8-sig")


# ---------------- 3.2 Xu hướng & cùng kỳ ----------------
def xu_huong(df, hd, nk):
    nk = nk.copy()
    nk["thang"] = nk["ngay"].dt.to_period("M")
    m = nk[nk.mo_cua].groupby("thang").agg(ngay_mo=("ngay", "size"), dt_le=("dt_BAN_LE", "sum"), dt_si=("dt_DON_LON", "sum"),
                                           ln_le=("ln_BAN_LE", "sum"), ln_si=("ln_DON_LON", "sum"),
                                           hd_le=("so_hd_BAN_LE", "sum"), hd_si=("so_hd_DON_LON", "sum"))
    m["dt_le_ngay"] = m["dt_le"] / m["ngay_mo"]
    m["dt_si_ngay"] = m["dt_si"] / m["ngay_mo"]
    m["hd_le_ngay"] = m["hd_le"] / m["ngay_mo"]
    m["aov_le"] = m["dt_le"] / m["hd_le"]
    m["bien_le"] = m["ln_le"] / m["dt_le"]
    m["bien_si"] = m["ln_si"] / m["dt_si"].replace(0, np.nan)
    m.index = m.index.astype(str)
    m.to_csv(C.DIR_TAB / "T3_chi_so_thang.csv", encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(10, 4))
    x = np.arange(len(m))
    ax.bar(x, m["dt_le_ngay"], color=C.MAU["chinh"], label="Bán lẻ")
    ax.bar(x, m["dt_si_ngay"], bottom=m["dt_le_ngay"], color=C.MAU["cam"], label="Đơn lớn")
    ax.set_xticks(x, [pd.Period(p).strftime("%m/%y") for p in m.index])
    fmt_trieu(ax, nd=0)
    ax.set_ylabel("Triệu đồng / ngày mở cửa")
    ax2 = ax.twinx(); ax2.plot(x, m["bien_le"], "o-", color=C.MAU["nhan"], label="Biên LN bán lẻ"); fmt_pct(ax2)
    ax2.set_ylim(0, max(0.2, m["bien_le"].max() * 1.3)); ax2.grid(False); ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=3)
    ax.set_title("Doanh thu trung bình mỗi ngày mở cửa theo tháng và kênh bán")
    save(fig, "H3_1_doanh_thu_thang")

    # Theo tuần: số hoá đơn bán lẻ / ngày & AOV, MA4
    w = nk[nk.mo_cua].set_index("ngay").resample("W-SUN").agg({"so_hd_BAN_LE": "sum", "dt_BAN_LE": "sum", "mo_cua": "sum"})
    w = w[w["mo_cua"] >= 4]
    w["hd_ngay"] = w["so_hd_BAN_LE"] / w["mo_cua"]; w["aov"] = w["dt_BAN_LE"] / w["so_hd_BAN_LE"]
    fig, ax = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True)
    ax[0].plot(w.index, w["hd_ngay"], color=C.MAU["phu"], alpha=.5, label="Theo tuần")
    ax[0].plot(w.index, w["hd_ngay"].rolling(4, center=True).mean(), color=C.MAU["chinh"], lw=2, label="Trung bình 4 tuần")
    ax[0].set_ylabel("Hoá đơn / ngày"); ax[0].legend(); ax[0].set_title("Lượng khách bán lẻ và giá trị mỗi hoá đơn theo tuần")
    ax[1].plot(w.index, w["aov"], color=C.MAU["cam"], alpha=.5)
    ax[1].plot(w.index, w["aov"].rolling(4, center=True).mean(), color=C.MAU["nhan"], lw=2)
    ax[1].set_ylabel("Đồng / hoá đơn"); fmt_int(ax[1])
    save(fig, "H3_2_khach_aov_tuan")

    # Cùng kỳ: 15/07–02/08 năm 2025 vs 2026; và 6 tháng đầu vs 6 tháng sau
    def ky(a, b):
        s = nk[(nk.ngay >= a) & (nk.ngay <= b) & nk.mo_cua]
        return {"ngay_mo": len(s), "dt_le": s["dt_BAN_LE"].sum(), "hd_le": s["so_hd_BAN_LE"].sum(),
                "dt_si": s["dt_DON_LON"].sum(), "ln_le": s["ln_BAN_LE"].sum()}
    d_cuoi = nk.ngay.max(); d_dau = max(nk.ngay.min() + pd.DateOffset(years=1), d_cuoi - pd.Timedelta(days=30))
    a = ky(d_dau - pd.DateOffset(years=1), d_cuoi - pd.DateOffset(years=1))
    b = ky(d_dau, d_cuoi)
    nhan_a = f"{(d_dau - pd.DateOffset(years=1)):%d/%m}–{(d_cuoi - pd.DateOffset(years=1)):%d/%m/%Y}"; nhan_b = f"{d_dau:%d/%m}–{d_cuoi:%d/%m/%Y}"
    rows = []
    for ten, f in [("Doanh thu bán lẻ / ngày (triệu đ)", lambda k: k["dt_le"] / k["ngay_mo"] / 1e6),
                   ("Hoá đơn bán lẻ / ngày", lambda k: k["hd_le"] / k["ngay_mo"]),
                   ("Giá trị mỗi hoá đơn bán lẻ (nghìn đ)", lambda k: k["dt_le"] / k["hd_le"] / 1e3),
                   ("Biên lợi nhuận bán lẻ (%)", lambda k: k["ln_le"] / k["dt_le"] * 100),
                   ("Doanh thu đơn lớn / ngày (triệu đ)", lambda k: k["dt_si"] / k["ngay_mo"] / 1e6)]:
        va, vb = f(a), f(b)
        rows.append((ten, va, vb, (vb - va) / va if va else np.nan))
    ck = pd.DataFrame(rows, columns=["Chỉ tiêu", nhan_a, nhan_b, "Thay đổi"])
    ck.to_csv(C.DIR_TAB / "T3_cung_ky.csv", index=False, encoding="utf-8-sig")
    FACTS["cung_ky"] = ck.set_index("Chỉ tiêu")["Thay đổi"].to_dict()
    FACTS["thang"] = {"dt_le_ngay_max_thang": m["dt_le_ngay"].idxmax(), "dt_le_ngay_max": m["dt_le_ngay"].max(),
                      "dt_le_ngay_min_thang": m["dt_le_ngay"].idxmin(), "dt_le_ngay_min": m["dt_le_ngay"].min(),
                      "bien_le_min_thang": m["bien_le"].idxmin(), "bien_le_min": m["bien_le"].min(),
                      "bien_le_max_thang": m["bien_le"].idxmax(), "bien_le_max": m["bien_le"].max(),
                      "hd_le_ngay_max_thang": m["hd_le_ngay"].idxmax(), "hd_le_ngay_max": m["hd_le_ngay"].max(),
                      "hd_le_ngay_min_thang": m["hd_le_ngay"].idxmin(), "hd_le_ngay_min": m["hd_le_ngay"].min()}

    # Phân rã thay đổi doanh thu bán lẻ (log): ΔlnDT = ΔlnHĐ + ΔlnAOV  – nửa đầu (07–12/2025) vs nửa sau (01–07/2026, bỏ Tết)
    h1 = m.loc[[i for i in m.index if "2025-08" <= i <= "2025-12"]]
    h2 = m.loc[[i for i in m.index if "2026-03" <= i <= "2026-07"]]
    d_hd = np.log(h2["hd_le_ngay"].mean() / h1["hd_le_ngay"].mean())
    d_aov = np.log(h2["aov_le"].mean() / h1["aov_le"].mean())
    FACTS["phan_ra"] = {"hd_h1": h1["hd_le_ngay"].mean(), "hd_h2": h2["hd_le_ngay"].mean(),
                        "aov_h1": h1["aov_le"].mean(), "aov_h2": h2["aov_le"].mean(),
                        "dt_h1": h1["dt_le_ngay"].mean(), "dt_h2": h2["dt_le_ngay"].mean(),
                        "ty_trong_do_khach": d_hd / (d_hd + d_aov) if (d_hd + d_aov) else np.nan}

    # Khung giờ: thay đổi số hoá đơn theo khung giờ giữa 2 nửa
    hl = hd[hd.kenh == "BAN_LE"].copy()
    hl["khung"] = pd.cut(hl["gio"], [0, 11, 14, 17, 24], right=False, labels=["Sáng 6–11h", "Trưa 11–14h", "Chiều 14–17h", "Tối 17–23h"])
    hl["nua"] = np.where(hl["ngay"] < "2026-01-01", "H1", "H2")
    hl.loc[(hl.ngay >= "2026-01-01") & (hl.ngay < "2026-03-01"), "nua"] = "Tet"
    nm = nk[nk.mo_cua].assign(nua=lambda x: np.where(x.ngay < "2026-01-01", "H1", "H2"))
    nm.loc[(nm.ngay >= "2026-01-01") & (nm.ngay < "2026-03-01"), "nua"] = "Tet"
    sn = nm.groupby("nua").size()
    kh = hl[hl.nua != "Tet"].groupby(["khung", "nua"], observed=True).size().unstack()
    kh = kh.div(sn[kh.columns], axis=1)
    kh["thay_doi"] = kh["H2"] / kh["H1"] - 1
    kh.to_csv(C.DIR_TAB / "T3_khung_gio_hai_nua.csv", encoding="utf-8-sig")
    FACTS["khung_gio_thay_doi"] = kh["thay_doi"].to_dict()


# ---------------- 3.3 Kênh ----------------
def kenh(df, hd):
    k = pd.read_csv(C.DIR_TAB / "T2_kenh_ban.csv", index_col=0)
    FACTS["kenh"] = k.to_dict(orient="index")
    si = hd[hd.kenh == "DON_LON"].copy()
    si["thang"] = si["ngay"].dt.to_period("M").astype(str)
    s = si.groupby("thang").agg(so_don=("ma_hd", "size"), dt=("dt", "sum"))
    s.to_csv(C.DIR_TAB / "T3_don_lon_thang.csv", encoding="utf-8-sig")
    FACTS["don_lon"] = {"so_don": int(len(si)), "dt_tv": float(si["dt"].median()), "dt_max": float(si["dt"].max()),
                        "sl_tv": float(si["sl"].median()), "don_thang_tb": float(s["so_don"].mean())}
    # Đồ thị phân phối giá trị hoá đơn (log)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    bins = np.logspace(3, 8, 60)
    ax.hist(hd.loc[hd.kenh == "BAN_LE", "dt"].clip(lower=1e3), bins=bins, color=C.MAU["chinh"], alpha=.75, label="Bán lẻ")
    ax.hist(hd.loc[hd.kenh == "DON_LON", "dt"].clip(lower=1e3), bins=bins, color=C.MAU["cam"], alpha=.9, label="Đơn lớn")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Giá trị hoá đơn (đồng, thang log)"); ax.set_ylabel("Số hoá đơn (log)")
    ax.axvline(C.NGUONG_DON_LON_HD_TIEN, color=C.MAU["nhan"], ls="--"); ax.text(C.NGUONG_DON_LON_HD_TIEN * 1.1, ax.get_ylim()[1] * 0.3, "3 triệu đ", color=C.MAU["nhan"])
    ax.legend(); ax.set_title("Phân phối giá trị hoá đơn theo kênh")
    save(fig, "H3_3_phan_phoi_hoa_don")


# ---------------- 3.4 Giờ × thứ ----------------
def gio_thu(hd, nk):
    hl = hd[hd.kenh == "BAN_LE"]
    so_ngay_thu = nk[nk.mo_cua].groupby(nk["ngay"].dt.day_of_week).size()
    p = hl.groupby(["thu", "gio"]).size().unstack(fill_value=0).div(so_ngay_thu, axis=0)
    p = p.loc[:, 6:22]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    im = ax.imshow(p.values, aspect="auto", cmap="Blues")
    ax.set_yticks(range(7), THU_VN); ax.set_xticks(range(p.shape[1]), [f"{h}h" for h in p.columns])
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            v = p.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7, color="white" if v > p.values.max() * .6 else "black")
    ax.grid(False); fig.colorbar(im, ax=ax, label="Hoá đơn / giờ")
    ax.set_title("Số hoá đơn bán lẻ trung bình theo giờ và thứ trong tuần")
    save(fig, "H3_4_gio_thu")
    theo_gio = p.mean(axis=0); theo_thu = hl.groupby("thu").size() / so_ngay_thu
    # tải mỗi nhân viên theo giờ
    hl2 = hl.assign(ngaygio=hl["ngay"] + pd.to_timedelta(hl["gio"], unit="h"))
    nv = hl2.groupby("ngaygio").agg(hd=("ma_hd", "size"), nv=("ma_nv", "nunique"))
    nv["gio"] = nv.index.hour
    tai = nv.groupby("gio").agg(hd_gio=("hd", "mean"), nv_gio=("nv", "mean"))
    tai["hd_moi_nv"] = tai["hd_gio"] / tai["nv_gio"]
    tai.to_csv(C.DIR_TAB / "T3_tai_nhan_vien_theo_gio.csv", encoding="utf-8-sig")
    FACTS["gio_thu"] = {"gio_dinh": int(theo_gio.idxmax()), "hd_gio_dinh": float(theo_gio.max()),
                        "gio_thap": int(theo_gio.loc[8:21].idxmin()), "hd_gio_thap": float(theo_gio.loc[8:21].min()),
                        "thu_cao": THU_VN[int(theo_thu.idxmax())], "hd_thu_cao": float(theo_thu.max()),
                        "thu_thap": THU_VN[int(theo_thu.idxmin())], "hd_thu_thap": float(theo_thu.min()),
                        "ty_trong_17_21": float(hl["gio"].between(17, 20).mean()),
                        "hd_moi_nv_max_gio": int(tai["hd_moi_nv"].loc[7:22].idxmax()), "hd_moi_nv_max": float(tai["hd_moi_nv"].loc[7:22].max())}


# ---------------- 3.5 Ngành hàng & biên lợi nhuận ----------------
def bien_loi_nhuan(df):
    b = df[df.kenh.isin(["BAN_LE", "DON_LON"])]
    ng = b.groupby("nganh").agg(dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"), so_ma=("ma_hang", "nunique"))
    ng["ty_trong_dt"] = ng["dt"] / ng["dt"].sum(); ng["bien"] = ng["ln"] / ng["dt"]
    ng = ng.sort_values("dt", ascending=False)
    ng.to_csv(C.DIR_TAB / "T3_nganh.csv", encoding="utf-8-sig")
    # Ma trận nhóm cấp 2
    n2 = b.groupby(["nganh", "nhom2"]).agg(dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"),
                                           dt_le=("dt_thuc", lambda s: s[b.loc[s.index, "kenh"] == "BAN_LE"].sum())).reset_index()
    n2 = n2[n2["dt"] > 0]
    n2["bien"] = n2["ln"] / n2["dt"]
    bien_chung = b["ln_thuc"].sum() / b["dt_thuc"].sum(); dt_tv = n2["dt"].median()
    n2["o"] = np.select([n2.bien < 0, (n2.dt >= dt_tv) & (n2.bien >= bien_chung), (n2.dt >= dt_tv), (n2.bien >= bien_chung)],
                        ["Thua lỗ", "Ngôi sao", "Lời mỏng – bán nhiều", "Tiềm năng – biên cao"], default="Cân nhắc")
    n2.sort_values("dt", ascending=False).to_csv(C.DIR_TAB / "T3_ma_tran_nhom2.csv", index=False, encoding="utf-8-sig")
    o = n2.groupby("o").agg(so_nhom=("nhom2", "size"), dt=("dt", "sum"), ln=("ln", "sum"))
    o["ty_trong_dt"] = o["dt"] / n2["dt"].sum(); o["bien"] = o["ln"] / o["dt"]
    o.to_csv(C.DIR_TAB / "T3_o_ma_tran.csv", encoding="utf-8-sig")
    fig, ax = plt.subplots(figsize=(9.5, 6))
    mau = {"Ngôi sao": C.MAU["xanh"], "Lời mỏng – bán nhiều": C.MAU["cam"], "Tiềm năng – biên cao": C.MAU["phu"], "Cân nhắc": C.MAU["xam"], "Thua lỗ": C.MAU["nhan"]}
    for k, g in n2.groupby("o"):
        ax.scatter(g["dt"], g["bien"], s=np.sqrt(g["dt"] / 1e4) * 6 + 10, color=mau[k], alpha=.75, label=f"{k} ({len(g)})", edgecolor="white")
    for r in n2.nlargest(12, "dt").itertuples():
        ax.annotate(r.nhom2[:26], (r.dt, r.bien), fontsize=7, xytext=(4, 3), textcoords="offset points")
    for r in n2[(n2.bien < 0) & ~n2.index.isin(n2.nlargest(12, "dt").index)].itertuples():
        ax.annotate(r.nhom2[:26], (r.dt, r.bien), fontsize=7, xytext=(4, -9), textcoords="offset points", color=C.MAU["nhan"])
    ax.set_xscale("log"); ax.axhline(bien_chung, color="k", ls="--", lw=.8); ax.axvline(dt_tv, color="k", ls="--", lw=.8)
    ax.axhline(0, color=C.MAU["nhan"], lw=.8)
    ax.set_xlabel("Doanh thu (đồng, thang log)"); ax.set_ylabel("Biên lợi nhuận gộp"); fmt_pct(ax)
    ax.set_ylim(max(-0.4, n2.bien.min() - .03), min(0.6, n2.bien.max() + .03))
    ax.legend(loc="upper left", fontsize=8, markerscale=0.35); ax.set_title("Ma trận doanh thu × biên lợi nhuận của nhóm hàng cấp 2")
    save(fig, "H3_5_ma_tran_bien")
    # lỗ theo mã hàng
    ma = b.groupby(["ma_hang", "ten_hang", "nhom2"]).agg(dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"), sl=("sl", "sum")).reset_index()
    lo = ma[ma.ln < 0].sort_values("ln").head(15)
    lo["bien"] = lo["ln"] / lo["dt"]
    lo.to_csv(C.DIR_TAB / "T3_ma_hang_lo_nhieu_nhat.csv", index=False, encoding="utf-8-sig")
    # lỗ giả do sai đơn vị giá vốn
    sai = df[df.is_gv_sai_don_vi & df.kenh.isin(["BAN_LE", "DON_LON"])]
    lo_gia = float((sai["dt_thuc"] - sai["sl"] * sai["gia_von"]).sum())
    gv0 = df[df.is_gv_bang_0 & df.kenh.isin(["BAN_LE", "DON_LON"])]
    lai_gia = float(gv0["dt_thuc"].sum())
    ln_goc = float((b["dt_thuc"] - b["sl"] * b["gia_von"]).sum())
    # phân tầng dòng bán theo tỷ lệ giá vốn / giá bán thực (sau giảm giá hoá đơn)
    gb_thuc = b["dt_thuc"] / b["sl"].where(b["sl"] > 0)
    r = b["gia_von_sach"] / gb_thuc
    tang = pd.cut(r, [-np.inf, 0.7, 1.0, 1.5, 3.0, np.inf], labels=["< 0,7 (lãi > 30%)", "0,7–1,0 (lãi bình thường)", "1,0–1,5 (lỗ nhẹ – có thể xả hàng)", "1,5–3,0 (nghi sai giá vốn)", "> 3,0 (sai đơn vị – đã sửa)"])
    tg = b.assign(tang=tang).groupby("tang", observed=True).agg(so_dong=("sl", "size"), dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"))
    tg["ty_trong_dt"] = tg["dt"] / tg["dt"].sum()
    tg.to_csv(C.DIR_TAB / "T3_tang_gia_von.csv", encoding="utf-8-sig")
    lo_nghi = float(tg.loc["1,5–3,0 (nghi sai giá vốn)", "ln"]) if "1,5–3,0 (nghi sai giá vốn)" in tg.index else 0.0
    bien_neu_bo_nghi = (b["ln_thuc"].sum() - lo_nghi) / (b["dt_thuc"].sum() - float(tg.loc["1,5–3,0 (nghi sai giá vốn)", "dt"]))
    nghi = b[(tang == "1,5–3,0 (nghi sai giá vốn)").values]
    lo_ma = nghi.groupby("ma_hang")["ln_thuc"].sum().sort_values()
    lo_ma = lo_ma[lo_ma < 0]
    so_ma_80 = int((lo_ma.cumsum() / lo_ma.sum() < 0.8).sum() + 1) if len(lo_ma) else 0
    FACTS["tang_gia_von"] = {"bang": tg.to_dict(orient="index"), "lo_nghi_sai": lo_nghi, "bien_neu_bo_nghi": bien_neu_bo_nghi,
                             "so_ma_nghi": int(nghi["ma_hang"].nunique()), "so_ma_80_lo": so_ma_80}
    FACTS["bien"] = {"bien_chung": bien_chung, "dt_tv_nhom2": dt_tv, "so_nhom2": len(n2),
                     "o": o.to_dict(orient="index"), "so_nhom_lo": int((n2.bien < 0).sum()),
                     "nhom_lo": n2[n2.bien < 0].sort_values("ln")[["nhom2", "dt", "ln", "bien"]].to_dict(orient="records"),
                     "lo_gia_sai_don_vi": lo_gia, "dt_dong_sai_don_vi": float(sai["dt_thuc"].sum()), "so_dong_sai": len(sai),
                     "dt_dong_gv0": lai_gia, "bien_goc_chua_sua": ln_goc / b["dt_thuc"].sum(),
                     "nganh_top": ng.head(5)[["ty_trong_dt", "bien"]].to_dict(orient="index"),
                     "nganh_bien_cao": ng[ng.dt > ng.dt.sum() * 0.01].sort_values("bien", ascending=False).head(3)["bien"].to_dict(),
                     "nganh_bien_thap": ng[ng.dt > ng.dt.sum() * 0.01].sort_values("bien").head(3)["bien"].to_dict()}


# ---------------- 3.6 ABC – XYZ (theo mã hàng) ----------------
def abc_xyz(df):
    ban = df[df.kenh == "BAN_LE"]
    dt = ban.groupby("ma_hang").agg(dt=("dt_thuc", "sum"), sl=("sl", "sum"), ten=("ten_hang", "last"), nhom3=("nhom3", "last"))
    dt = dt[dt.dt > 0].sort_values("dt", ascending=False)
    tong = dt["dt"].sum()
    truoc = dt["dt"].cumsum() / tong - dt["dt"] / tong
    dt["abc"] = np.where(truoc < C.NGUONG_A, "A", np.where(truoc < C.NGUONG_B, "B", "C"))
    # XYZ: CV số lượng theo tuần, từ tuần bán đầu tiên, bỏ tuần đầu/cuối chưa đủ 7 ngày
    w = ban.groupby(["ma_hang", "tuan"])["sl"].sum()
    tuan_all = pd.date_range(ban["tuan"].min(), ban["tuan"].max(), freq="7D")[1:-1]
    w = w.unstack(fill_value=0).reindex(columns=tuan_all, fill_value=0)
    dau = ban.groupby("ma_hang")["tuan"].min()
    mask = pd.DataFrame(w.columns.values[None, :] >= dau.reindex(w.index).values[:, None], index=w.index, columns=w.columns)
    ww = w.where(mask)
    cv = ww.std(axis=1, ddof=0) / ww.mean(axis=1)
    so_tuan = ww.notna().sum(axis=1)
    dt["cv_tuan"] = cv.reindex(dt.index)
    dt["so_tuan"] = so_tuan.reindex(dt.index)
    dt["xyz"] = np.where(dt["cv_tuan"] < C.NGUONG_X, "X", np.where(dt["cv_tuan"] <= C.NGUONG_Y, "Y", "Z"))
    dt.loc[dt["so_tuan"].fillna(0) < 8, "xyz"] = "Z"
    dt["nhom"] = dt["abc"] + dt["xyz"]
    so_ngay_mo = ban["ngay"].nunique()
    dt["ty_le_ngay_co_ban"] = ban.groupby("ma_hang")["ngay"].nunique().reindex(dt.index) / so_ngay_mo
    dt.reset_index().to_parquet(C.DIR_STG / "abc_xyz.parquet", index=False)
    ct = pd.crosstab(dt["abc"], dt["xyz"], margins=True, margins_name="Tổng")
    ct_dt = pd.crosstab(dt["abc"], dt["xyz"], values=dt["dt"], aggfunc="sum", normalize=True)
    ct.to_csv(C.DIR_TAB / "T3_abc_xyz_so_ma.csv", encoding="utf-8-sig")
    ct_dt.to_csv(C.DIR_TAB / "T3_abc_xyz_ty_trong_dt.csv", encoding="utf-8-sig")
    a = dt.groupby("abc").agg(so_ma=("dt", "size"), dt=("dt", "sum"), ngay_tv=("ty_le_ngay_co_ban", "median"))
    a["ty_trong_ma"] = a["so_ma"] / len(dt); a["ty_trong_dt"] = a["dt"] / tong
    a.to_csv(C.DIR_TAB / "T3_abc.csv", encoding="utf-8-sig")
    # Hình Pareto + heatmap
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.4, 1]})
    y = dt["dt"].cumsum().values / tong; x = np.arange(1, len(y) + 1) / len(y)
    ax[0].plot(x, y, color=C.MAU["chinh"], lw=2)
    for ng, cl in [(C.NGUONG_A, C.MAU["xanh"]), (C.NGUONG_B, C.MAU["cam"])]:
        k = np.searchsorted(y, ng); ax[0].axhline(ng, ls="--", color=cl, lw=.8); ax[0].axvline(x[k], ls="--", color=cl, lw=.8)
        ax[0].text(x[k] + .01, ng - .07, f"{vn_number(x[k]*100,1)}% số mã", color=cl, fontsize=8)
    fmt_pct(ax[0]); fmt_pct(ax[0], "x"); ax[0].set_xlabel("Tỷ lệ số mã hàng (xếp theo doanh thu giảm dần)"); ax[0].set_ylabel("Tỷ lệ doanh thu cộng dồn")
    ax[0].set_title("Đường cong Pareto doanh thu bán lẻ")
    m = ct_dt.reindex(index=list("ABC"), columns=list("XYZ")).fillna(0)
    n = ct.reindex(index=list("ABC"), columns=list("XYZ")).fillna(0)
    ax[1].imshow(m.values, cmap="Oranges"); ax[1].grid(False)
    for i in range(3):
        for j in range(3):
            ax[1].text(j, i, f"{int(n.values[i,j])} mã\n{vn_number(m.values[i,j]*100,1)}% DT", ha="center", va="center", fontsize=8)
    ax[1].set_xticks(range(3), ["X (đều)", "Y (dao động)", "Z (thất thường)"]); ax[1].set_yticks(range(3), ["A", "B", "C"])
    ax[1].set_title("Ma trận ABC – XYZ")
    save(fig, "H3_6_abc_xyz")
    FACTS["abc"] = {"so_ma": len(dt), "a": a.to_dict(orient="index"), "ax_so_ma": int(n.loc["A", "X"]), "ax_dt": float(m.loc["A", "X"]),
                    "az_so_ma": int(n.loc["A", "Z"]), "az_dt": float(m.loc["A", "Z"]), "cz_so_ma": int(n.loc["C", "Z"]),
                    "top_ma": dt.head(10)["ten"].tolist(),
                    "ty_le_ma_duoi_10pct_ngay": float((dt["ty_le_ngay_co_ban"] < 0.10).mean()),
                    "so_ma_tren_50pct_ngay": int((dt["ty_le_ngay_co_ban"] >= 0.5).sum())}
    return dt


# ---------------- 3.7 Lễ, Tết ----------------
def le_tet(df, nk):
    lich = pd.read_parquet(C.DIR_STG / "lich_le.parquet")
    cs = pd.read_parquet(C.DIR_STG / "lich_le_cua_so.parquet")
    ban = df[df.kenh == "BAN_LE"]
    ngay_mo = nk.loc[nk.mo_cua, "ngay"]
    ng_sl = ban.groupby(["ngay", "nganh"])["sl"].sum().unstack(fill_value=0).reindex(ngay_mo, fill_value=0)
    ng_dt = ban.groupby(["ngay", "nganh"])["dt_thuc"].sum().unstack(fill_value=0).reindex(ngay_mo, fill_value=0)
    tong_sl, tong_dt = ng_sl.sum(axis=1), ng_dt.sum(axis=1)
    hd_ngay = nk.set_index("ngay").loc[ngay_mo, "so_hd_BAN_LE"]
    trong_le = ngay_mo.isin(set(cs["ngay"])).values
    d0, d1 = ngay_mo.min(), ngay_mo.max()
    rows = []
    for r in lich.itertuples():
        tu, den = r.ngay_le - pd.Timedelta(days=r.truoc), r.ngay_le + pd.Timedelta(days=r.sau)
        if tu < d0 or den > d1:
            continue
        m_le = ngay_mo.between(tu, den).values
        m_nen = ((ngay_mo.between(tu - pd.Timedelta(days=28), tu - pd.Timedelta(days=1))) |
                 (ngay_mo.between(den + pd.Timedelta(days=1), den + pd.Timedelta(days=14)))).values & ~trong_le
        if m_le.sum() == 0 or m_nen.sum() < 7:
            continue
        rows.append({"ten_dip": r.ten_dip, "ngay_le": r.ngay_le.date(), "so_ngay_mo_trong_cua_so": int(m_le.sum()),
                     "he_so_sl": tong_sl[m_le].mean() / tong_sl[m_nen].mean(),
                     "he_so_dt": tong_dt[m_le].mean() / tong_dt[m_nen].mean(),
                     "he_so_hd": hd_ngay[m_le].mean() / hd_ngay[m_nen].mean()})
    hs = pd.DataFrame(rows)
    hs["he_so_sl_co"] = 1 + (hs["he_so_sl"] - 1) * (1 / (1 + C.K_LAN_QUAN_SAT))
    hs.to_csv(C.DIR_TAB / "T3_he_so_le.csv", index=False, encoding="utf-8-sig")
    # Tết theo ngành: 14 ngày trước Tết & 10 ngày sau mùng 1
    tet = lich.loc[lich.ten_dip == "Tết Nguyên đán", "ngay_le"]
    tet = tet[(tet > d0) & (tet < d1)].iloc[0]
    truoc = ngay_mo.between(tet - pd.Timedelta(days=14), tet - pd.Timedelta(days=1)).values
    sau = ngay_mo.between(tet, tet + pd.Timedelta(days=10)).values
    nen = ~ngay_mo.between(tet - pd.Timedelta(days=30), tet + pd.Timedelta(days=20)).values & ~trong_le
    t = pd.DataFrame({"hs_sl_truoc": ng_sl[truoc].mean() / ng_sl[nen].mean(), "hs_dt_truoc": ng_dt[truoc].mean() / ng_dt[nen].mean(),
                      "hs_sl_sau": ng_sl[sau].mean() / ng_sl[nen].mean(), "ty_trong_dt": ng_dt.sum() / ng_dt.values.sum()})
    t.loc["Toàn cửa hàng"] = [tong_sl[truoc].mean() / tong_sl[nen].mean(), tong_dt[truoc].mean() / tong_dt[nen].mean(),
                               tong_sl[sau].mean() / tong_sl[nen].mean(), 1.0]
    t = t[t["ty_trong_dt"] >= 0.005].sort_values("hs_dt_truoc", ascending=False)
    t.to_csv(C.DIR_TAB / "T3_he_so_tet_nganh.csv", encoding="utf-8-sig")
    # Hình doanh thu ngày quanh Tết
    s = nk.set_index("ngay").loc[tet - pd.Timedelta(days=35): tet + pd.Timedelta(days=25)]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.bar(s.index, s["dt_BAN_LE"], color=np.where(s.mo_cua, C.MAU["chinh"], C.MAU["xam"]), width=.85)
    ax.axvline(tet, color=C.MAU["nhan"], ls="--"); ax.text(tet, ax.get_ylim()[1] * .92, " Mùng 1 Tết", color=C.MAU["nhan"])
    ax.axvspan(tet - pd.Timedelta(days=14), tet - pd.Timedelta(days=1), color=C.MAU["cam"], alpha=.12, label="14 ngày trước Tết")
    ax.axhline(tong_dt[nen].mean(), color=C.MAU["xanh"], ls=":", label="Mức ngày thường")
    fmt_trieu(ax); ax.set_ylabel("Triệu đồng"); ax.legend(loc="upper left")
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.set_title("Doanh thu bán lẻ theo ngày quanh Tết Bính Ngọ 2026")
    save(fig, "H3_7_tet")
    # Hình hệ số các dịp
    hs2 = hs.sort_values("he_so_sl")
    fig, ax = plt.subplots(figsize=(9, 5))
    yy = np.arange(len(hs2))
    ax.barh(yy - .2, hs2["he_so_sl"] - 1, height=.4, left=1, color=C.MAU["chinh"], label="Hệ số số lượng")
    ax.barh(yy + .2, hs2["he_so_dt"] - 1, height=.4, left=1, color=C.MAU["cam"], label="Hệ số doanh thu")
    ax.axvline(1, color="k", lw=.8); ax.set_yticks(yy, [f"{a} ({b:%d/%m/%y})" for a, b in zip(hs2.ten_dip, pd.to_datetime(hs2.ngay_le))], fontsize=8)
    ax.legend(); ax.set_title("Hệ số bán lẻ trong cửa sổ các dịp lễ so với ngày thường"); ax.set_xlabel("Hệ số (1 = như ngày thường)")
    save(fig, "H3_8_he_so_le")
    FACTS["tet"] = {"ngay_tet": str(tet.date()), "hs_sl_truoc": float(t.loc["Toàn cửa hàng", "hs_sl_truoc"]),
                    "hs_dt_truoc": float(t.loc["Toàn cửa hàng", "hs_dt_truoc"]), "hs_sl_sau": float(t.loc["Toàn cửa hàng", "hs_sl_sau"]),
                    "nganh_tang_manh": t.drop("Toàn cửa hàng").head(3)["hs_dt_truoc"].to_dict(),
                    "dip_tang": hs.nlargest(3, "he_so_sl")[["ten_dip", "he_so_sl"]].to_dict(orient="records"),
                    "dip_giam": hs.nsmallest(3, "he_so_sl")[["ten_dip", "he_so_sl"]].to_dict(orient="records"),
                    "so_dip": len(hs)}


# ---------------- 3.8 Giỏ hàng ----------------
def gio_hang(df):
    from mlxtend.frequent_patterns import association_rules, fpgrowth
    ban = df[(df.kenh == "BAN_LE") & ~df.nhom3.str.contains("khác|Chưa phân loại", regex=True)]
    gia_pb = ban.groupby("ma_hang")["gia_ban"].agg(lambda s: s.mode().iat[0])
    ban = ban[ban["gia_ban"] >= 0.95 * ban["ma_hang"].map(gia_pb)]
    sets = ban.groupby("ma_hd")["nhom3"].apply(lambda s: sorted(set(s)))
    sets = sets[sets.str.len() >= 2]
    items = sorted({i for s in sets for i in s})
    idx = {it: k for k, it in enumerate(items)}
    mat = np.zeros((len(sets), len(items)), dtype=bool)
    for r, s in enumerate(sets):
        mat[r, [idx[i] for i in s]] = True
    X = pd.DataFrame(mat, columns=items)
    fi = fpgrowth(X, min_support=0.01, use_colnames=True, max_len=2)
    ru = association_rules(fi, metric="lift", min_threshold=1.2)
    ru = ru[(ru["antecedents"].apply(len) == 1) & (ru["consequents"].apply(len) == 1)].copy()
    ru["A"] = ru["antecedents"].apply(lambda s: next(iter(s))); ru["B"] = ru["consequents"].apply(lambda s: next(iter(s)))
    ru["so_hd"] = (ru["support"] * len(sets)).round().astype(int)
    ru = ru[["A", "B", "support", "confidence", "lift", "so_hd"]].sort_values("lift", ascending=False)
    # giữ 1 chiều có confidence cao hơn cho mỗi cặp
    ru["cap"] = ru.apply(lambda r: tuple(sorted([r.A, r.B])), axis=1)
    ru = ru.sort_values("confidence", ascending=False).drop_duplicates("cap").sort_values("lift", ascending=False).drop(columns="cap")
    ru.to_csv(C.DIR_TAB / "T3_luat_ket_hop.csv", index=False, encoding="utf-8-sig")
    FACTS["gio_hang"] = {"so_hd": len(sets), "ty_le_hd_nhieu_nhom": len(sets) / df.loc[df.kenh == "BAN_LE", "ma_hd"].nunique(),
                         "so_luat": len(ru)}


# ---------------- 3.9 Nghi hết hàng ----------------
def het_hang(abc):
    sku = pd.read_parquet(C.DIR_STG / "mart_ngay_ma_hang.parquet")
    sku = sku[sku.mo_cua].sort_values(["ma_hang", "ngay"])
    rows, ket = [], []
    for ma, g in sku.groupby("ma_hang"):
        y = g["sl"].values > 0
        if y.sum() < 20:
            continue
        dau, cuoi = np.argmax(y), len(y) - 1
        yy = y[dau:]
        p = yy.mean()
        if p < 0.15:
            continue
        ngay = g["ngay"].values[dau:]
        # chuỗi 0 liên tiếp
        i = 0
        while i < len(yy):
            if not yy[i]:
                j = i
                while j < len(yy) and not yy[j]:
                    j += 1
                L = j - i
                prob = (1 - p) ** L
                if L >= 7 and prob < 0.001:
                    rows.append({"ma_hang": ma, "tu": pd.Timestamp(ngay[i]).date(), "den": pd.Timestamp(ngay[j - 1]).date(),
                                 "so_ngay": L, "p_ngay_co_ban": p, "xac_suat_ngau_nhien": prob, "den_cuoi_ky": j == len(yy)})
                i = j
            else:
                i += 1
        ket.append(ma)
    hh = pd.DataFrame(rows)
    info = abc[["ten", "abc", "dt"]]
    hh = hh.merge(info, left_on="ma_hang", right_index=True, how="left")
    # doanh thu mất ước tính = số ngày × p × sl tb/ngày có bán × giá
    s2 = sku[sku.sl > 0].groupby("ma_hang").agg(sl_tb=("sl", "mean"), dt_tb=("dt", "mean"))
    hh = hh.merge(s2, left_on="ma_hang", right_index=True, how="left")
    hh["dt_mat_uoc_tinh"] = hh["so_ngay"] * hh["p_ngay_co_ban"] * hh["dt_tb"]
    hh.sort_values("dt_mat_uoc_tinh", ascending=False).to_csv(C.DIR_TAB / "T3_nghi_het_hang.csv", index=False, encoding="utf-8-sig")
    FACTS["het_hang"] = {"so_ma_ban_deu": len(ket), "so_ma_co_giai_doan": int(hh["ma_hang"].nunique()), "so_giai_doan": len(hh),
                         "so_ma_ngung_cuoi_ky": int(hh.loc[hh.den_cuoi_ky, "ma_hang"].nunique()),
                         "dt_mat_uoc_tinh": float(hh.loc[~hh.den_cuoi_ky, "dt_mat_uoc_tinh"].sum()),
                         "so_ma_A_co_giai_doan": int(hh.loc[hh.abc == "A", "ma_hang"].nunique())}


# ---------------- 3.10 Kiểu nhu cầu (Syntetos–Boylan) ----------------
def kieu_nhu_cau():
    out = {}
    for ten, file, khoa in [("nhom3", "mart_ngay_nhom3.parquet", "nhom3"), ("ma_hang", "mart_ngay_ma_hang.parquet", "ma_hang")]:
        d = pd.read_parquet(C.DIR_STG / file)
        d = d[d.mo_cua]
        g = d.groupby(khoa)
        so_ngay = g["sl"].size(); co_ban = g["sl"].apply(lambda s: (s > 0).sum())
        cv2 = g["sl"].apply(lambda s: (s[s > 0].std(ddof=0) / s[s > 0].mean()) ** 2 if (s > 0).sum() > 1 else np.nan)
        t = pd.DataFrame({"so_ngay_co_ban": co_ban, "adi": so_ngay / co_ban.replace(0, np.nan), "cv2": cv2,
                          "sl": g["sl"].sum(), "ty_le_ngay_co_ban": co_ban / so_ngay})
        t["kieu"] = np.select([t.so_ngay_co_ban < C.MIN_NGAY_CO_BAN, (t.adi < 1.32) & (t.cv2 < 0.49), t.adi < 1.32, t.cv2 < 0.49],
                              ["Chưa đủ dữ liệu", "Smooth (đều)", "Erratic (thất thường)", "Intermittent (gián đoạn)"], default="Lumpy (cục)")
        t.to_parquet(C.DIR_STG / f"kieu_nhu_cau_{ten}.parquet")
        s = t.groupby("kieu").agg(so=("sl", "size"), sl=("sl", "sum"), adi_tv=("adi", "median"), cv2_tv=("cv2", "median"))
        s["ty_trong_sl"] = s["sl"] / s["sl"].sum()
        s.to_csv(C.DIR_TAB / f"T3_kieu_nhu_cau_{ten}.csv", encoding="utf-8-sig")
        out[ten] = s[["so", "ty_trong_sl"]].to_dict(orient="index")
        if ten == "nhom3":
            fig, ax = plt.subplots(figsize=(7.5, 5))
            for k, gg in t[t.kieu != "Chưa đủ dữ liệu"].groupby("kieu"):
                ax.scatter(gg["adi"], gg["cv2"], s=np.sqrt(gg["sl"]) * 1.2 + 8, alpha=.7, label=f"{k} ({len(gg)})")
            ax.axvline(1.32, color="k", ls="--", lw=.8); ax.axhline(0.49, color="k", ls="--", lw=.8)
            ax.set_xscale("log"); ax.set_xlabel("ADI – khoảng cách trung bình giữa hai ngày có bán (log)"); ax.set_ylabel("CV² số lượng ngày có bán")
            ax.legend(fontsize=8); ax.set_title("Phân loại kiểu nhu cầu Syntetos–Boylan (nhóm hàng cấp 3)")
            save(fig, "H3_9_syntetos_boylan")
    FACTS["kieu_nhu_cau"] = out


# ---------------- 3.11 Mặt hàng hay mua sỉ ----------------
def mua_si(df):
    def tinh(d):
        si = d[d.kenh == "DON_LON"]
        tong_sl = d[d.kenh.isin(["BAN_LE", "DON_LON"])].groupby("ma_hang")["sl"].sum()
        so_thang = d["thang"].nunique()
        g = si.groupby("ma_hang").agg(ten=("ten_hang", "last"), nhom2=("nhom2", "last"), so_lan=("ma_hd", "nunique"),
                                      so_thang=("thang", "nunique"), sl_tv=("sl", "median"), sl_si=("sl", "sum"),
                                      dt_si=("dt_thuc", "sum"), gia_von=("gia_von_sach", "median"))
        g["ty_le_qua_si"] = g["sl_si"] / tong_sl.reindex(g.index)
        g["muc"] = np.select([g.so_thang >= np.ceil(so_thang / 2), g.so_lan >= 2], ["Thường xuyên", "Thỉnh thoảng"], default="Một lần")
        g["du_phong"] = np.ceil(g["sl_tv"]); g["von_du_phong"] = g["du_phong"] * g["gia_von"]
        return g, so_thang
    t_cuoi = df.ngay.max().to_period("M")
    if df.loc[df.ngay.dt.to_period("M") == t_cuoi, "ngay"].dt.day.max() < 20:
        df = df[df.ngay.dt.to_period("M") < t_cuoi]  # bỏ tháng cuối chưa đủ để tính số tháng cho đúng
    g, so_thang = tinh(df)
    g.sort_values(["muc", "so_thang", "so_lan"], ascending=[False, False, False]).to_csv(C.DIR_TAB / "T3_mua_si.csv", encoding="utf-8-sig")
    m = g.groupby("muc").agg(so_ma=("ten", "size"), so_lan=("so_lan", "sum"), dt=("dt_si", "sum"), von=("von_du_phong", "sum"))
    m["ty_trong_dt_si"] = m["dt"] / g["dt_si"].sum()
    m.to_csv(C.DIR_TAB / "T3_mua_si_muc.csv", encoding="utf-8-sig")
    # kiểm chứng ngoài mẫu: chọn trên 07/2025–04/2026, đối chiếu 05–07/2026
    moc_oos = (df.ngay.max().to_period("M") - 2).to_timestamp()  # 3 tháng cuối dùng để kiểm chứng
    tr = df[df.ngay < moc_oos]; te = df[df.ngay >= moc_oos]
    g1, _ = tinh(tr)
    chon = g1[g1.muc == "Thường xuyên"]
    si_te = te[te.kenh == "DON_LON"]
    lan = si_te.groupby(["ma_hang", "ma_hd"])["sl"].sum().reset_index()
    lan = lan[lan.ma_hang.isin(chon.index)]
    lan["du"] = lan["sl"] <= lan["ma_hang"].map(chon["du_phong"])
    FACTS["mua_si"] = {"so_thang": so_thang, "muc": m.to_dict(orient="index"), "so_ma_si": len(g),
                       "oos_so_ma_chon": len(chon), "oos_von": float(chon["von_du_phong"].sum()),
                       "oos_so_ma_tai_phat": int(lan["ma_hang"].nunique()),
                       "oos_ty_le_lan_du": float(lan["du"].mean()) if len(lan) else np.nan,
                       "oos_ty_le_sl_du": float(np.minimum(lan["sl"], lan["ma_hang"].map(chon["du_phong"])).sum() / lan["sl"].sum()) if len(lan) else np.nan,
                       "oos_ty_trong_sl_si": float(lan["sl"].sum() / si_te["sl"].sum()),
                       "ty_le_qua_si_tv_thuong_xuyen": float(g.loc[g.muc == "Thường xuyên", "ty_le_qua_si"].median())}


def main():
    df, hd, nk = load()
    for f in (lambda: tong_quan(df, hd, nk), lambda: xu_huong(df, hd, nk), lambda: kenh(df, hd), lambda: gio_thu(hd, nk),
              lambda: bien_loi_nhuan(df)):
        f()
    abc = abc_xyz(df)
    le_tet(df, nk)
    gio_hang(df)
    het_hang(abc)
    kieu_nhu_cau()
    mua_si(df)
    (C.DIR_OUT / "facts_eda.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str)[:12000])


if __name__ == "__main__":
    main()
