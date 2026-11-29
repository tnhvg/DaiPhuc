"""B06 – Từ dự báo đến quyết định nhập hàng (Chương 4, phần 2).

1) Dự báo 7 ngày tới (03/08–09/08/2026) cho mã hàng A, B bằng mô hình đã chọn ở B05, học lại trên toàn bộ dữ liệu.
2) Độ lệch chuẩn sai số dự báo ngày (σ) của từng mã lấy từ 12 tuần kiểm định.
3) Chính sách tồn kho theo ABC: SS = Z·σ·√L ; ROP = d·L + SS ; EOQ = √(2DS/H) ; Min = ROP ; Max = ROP + EOQ.
4) Mức nhập theo phân vị (newsvendor): τ = Cu/(Cu+Co) theo biên lợi nhuận và hạn dùng của mã hàng.
5) Mô phỏng 8 tuần chấm điểm có chuyển tồn, so sánh 4 cách nhập hàng.
6) Bảng cảnh báo dựa trên dữ liệu thật (nghi đang hết hàng, bán lỗ, giá vốn bất thường, dịp lễ sắp tới, dự phòng sỉ).
"""
import json

import numpy as np
import pandas as pd
from scipy import stats

import config as C
import b05_forecast as F5
from plot_style import fmt_pct, plt, save, vn_number

RE_TUOI = "Sữa chua|Rau, củ|Trái cây|Thịt|Trứng|sơ chế|trữ mát"


def du_bao_tuong_lai(level, model, so_ngay=7):
    Y, mo, kieu, nhom = F5.ma_tran(level)
    Y.loc[~mo.values.astype(bool)] = np.nan
    o = Y.index.max()
    Yx = Y.reindex(pd.date_range(Y.index.min(), o + pd.Timedelta(days=so_ngay)))
    nk = pd.read_parquet(C.DIR_STG / "mart_ngay_cua_hang.parquet").set_index("ngay")
    sl_ch = nk["sl_BAN_LE"].where(nk["mo_cua"]); hd_ngay = nk["so_hd_BAN_LE"].where(nk["mo_cua"])
    cs = pd.read_parquet(C.DIR_STG / "lich_le_cua_so.parquet"); le_ngay = {d: 1 for d in cs["ngay"]}
    kc = kieu.fillna("NA").astype("category").cat.codes.values; nc = nhom.fillna("NA").astype("category").cat.codes.values
    gocs = [d for d in Y.index[120::(8 if C.NHANH else 4)]] + [o]
    Fm = F5.dac_trung_tai_goc(Yx, sorted(set(gocs)), Y.columns.values, le_ngay, hd_ngay, kc, nc)
    Fm["id_code"] = pd.Categorical(Fm["id"]).codes
    ngay_dich = pd.date_range(o + pd.Timedelta(days=1), periods=so_ngay)
    prof = sl_ch.loc[o - pd.Timedelta(days=55): o]
    prof = (prof.groupby(prof.index.day_of_week).mean() / prof.mean()).reindex(range(7)).fillna(1.0)
    st = F5.du_bao_thong_ke(Y, o, ngay_dich, prof)
    out = pd.DataFrame({"ngay": np.repeat(ngay_dich, Y.shape[1]), "id": np.tile(Y.columns.values, so_ngay)})
    for k, v in st.items():
        out[k] = v.reshape(-1)
    tr = Fm[(Fm["goc"] + pd.to_timedelta(Fm["h"], unit="D")) <= o]
    te = Fm[Fm["goc"] == o]
    # huấn luyện đúng hàm mất mát của mô hình đã chọn (tổ hợp dùng LightGBM Poisson như trong kiểm định)
    p = te[["ngay", "id"]].copy()
    for obj, ten in (("poisson", "LGBM_Poisson"), ("tweedie", "LGBM_Tweedie")):
        if model == ten or (model.startswith("TH_") and ten == "LGBM_Poisson"):
            p[ten] = F5.train_lgbm(tr, obj).predict(te[F5.FEATS])
    out = out.merge(p, on=["ngay", "id"], how="left")
    if "LGBM_Poisson" in out:
        out["TH_LGBM_SBA"] = (out["LGBM_Poisson"] + out["SBA"]) / 2
        out["TH_LGBM_SES_SBA"] = (out["LGBM_Poisson"] + out["SES"] + out["SBA"]) / 3
    if model not in out:
        raise KeyError(f"Không tạo được dự báo tương lai cho mô hình {model}")
    out["du_bao"] = out[model]
    return out


def main():
    ff = json.loads((C.DIR_OUT / "facts_forecast.json").read_text(encoding="utf-8"))
    fe = json.loads((C.DIR_OUT / "facts_eda.json").read_text(encoding="utf-8"))
    model = ff["ma_hang"]["mo_hinh_chon"]
    bt = pd.read_parquet(C.DIR_STG / "backtest_ma_hang.parquet")
    abc = pd.read_parquet(C.DIR_STG / "abc_xyz.parquet").set_index("ma_hang")
    dim = pd.read_parquet(C.DIR_STG / "dim_ma_hang.parquet").set_index("ma_hang")
    stg = pd.read_parquet(C.DIR_STG / "stg_sales.parquet")
    ban = stg[stg.kenh == "BAN_LE"]
    # giá bán & giá vốn hiện hành: trung vị 60 ngày cuối
    gan = ban[ban.ngay >= ban.ngay.max() - pd.Timedelta(days=60)]
    gia = gan.groupby("ma_hang").agg(gia_ban=("gia_ban", "median"), gia_von=("gia_von_sach", "median"))
    gia = gia.combine_first(dim[["gia_ban", "gia_von"]])
    tuoi = (dim["nhom2"].str.contains(RE_TUOI, regex=True) | dim["ten_hang"].str.lower().str.contains("bánh mì|bánh mỳ|sandwich|hamburger")).rename("hang_tuoi")

    # ---------- 1) dự báo tương lai ----------
    fut = du_bao_tuong_lai("ma_hang", model)
    fut.to_parquet(C.DIR_STG / "du_bao_7_ngay_ma_hang.parquet", index=False)
    d7 = fut.groupby("id")["du_bao"].sum().rename("du_bao_7_ngay")

    # ---------- 2) σ sai số ngày từ kiểm định ----------
    e = bt.dropna(subset=["y"]).assign(err=lambda x: x["y"] - x[model].clip(lower=0))
    sig = e.groupby("id")["err"].std(ddof=1).rename("sigma_ngay")
    ew = bt.dropna(subset=["y"]).groupby(["id", "goc"]).agg(y=("y", "sum"), f=(model, "sum"))
    sig_w = (ew.y - ew.f).groupby("id").std(ddof=1).rename("sigma_tuan")
    # σ dùng cho MÔ PHỎNG chỉ lấy từ giai đoạn chọn (4 tuần), để không nhìn trước 8 tuần chấm điểm
    sig_chon = e[e.giai_doan == "chon"].groupby("id")["err"].std(ddof=1).rename("sigma_chon")

    # ---------- 3) chính sách ABC ----------
    cs = pd.concat([d7, sig, sig_w, sig_chon], axis=1).join(abc[["ten", "abc", "xyz", "nhom", "nhom3"]]).join(gia).join(tuoi)
    cs["hang_tuoi"] = cs["hang_tuoi"].fillna(False)
    cs["d"] = cs["du_bao_7_ngay"] / 7
    ty_le_mo = fe["tong_quan"]["so_ngay_mo"] / fe["tong_quan"]["so_ngay_lich"]
    cs["D_nam"] = cs["d"] * 365 * ty_le_mo
    cs["sigma_ngay"] = cs["sigma_ngay"].fillna(cs["d"] * 0.5)
    cs["sigma_chon"] = cs["sigma_chon"].fillna(cs["sigma_ngay"])
    cs["muc_phuc_vu"] = cs["abc"].map(C.MUC_PHUC_VU)
    cs["Z"] = stats.norm.ppf(cs["muc_phuc_vu"])
    cs["L"] = C.LEAD_TIME_MAC_DINH
    cs["SS"] = np.ceil(cs["Z"] * cs["sigma_ngay"] * np.sqrt(cs["L"]))
    cs["ROP"] = np.ceil(cs["d"] * cs["L"] + cs["SS"])
    H = cs["gia_von"] * C.TY_LE_CHI_PHI_LUU
    cs["EOQ"] = np.ceil(np.sqrt(2 * cs["D_nam"] * C.CHI_PHI_DAT_HANG / H.where(H > 0)))
    # hàng tươi: không nhập quá 7 ngày bán
    cs.loc[cs.hang_tuoi, "EOQ"] = np.minimum(cs.loc[cs.hang_tuoi, "EOQ"], np.ceil(cs.loc[cs.hang_tuoi, "d"] * 7))
    cs["Min"] = cs["ROP"]; cs["Max"] = cs["ROP"] + cs["EOQ"]
    cs["chu_ky_dat_ngay"] = cs["EOQ"] / cs["d"].where(cs["d"] > 0)
    cs["von_SS"] = cs["SS"] * cs["gia_von"]; cs["von_Max"] = cs["Max"] * cs["gia_von"]
    # độ nhạy theo lead time
    for L in (1, 7):
        cs[f"SS_L{L}"] = np.ceil(cs["Z"] * cs["sigma_ngay"] * np.sqrt(L))
    cs.index.name = "ma_hang"
    out_cols = ["ten", "nhom3", "abc", "xyz", "hang_tuoi", "gia_ban", "gia_von", "du_bao_7_ngay", "d", "sigma_ngay", "muc_phuc_vu", "Z",
                "L", "SS", "ROP", "EOQ", "Min", "Max", "chu_ky_dat_ngay", "von_SS", "von_Max", "SS_L1", "SS_L7"]
    cs[out_cols].sort_values(["abc", "du_bao_7_ngay"], ascending=[True, False]).to_csv(C.DIR_OUT / "chinh_sach_ton_kho.csv", encoding="utf-8-sig")
    tom = cs.groupby("abc").agg(so_ma=("d", "size"), du_bao_7=("du_bao_7_ngay", "sum"), von_SS=("von_SS", "sum"), von_Max=("von_Max", "sum"),
                                SS_tv=("SS", "median"), EOQ_tv=("EOQ", "median"), chu_ky_tv=("chu_ky_dat_ngay", "median"))
    tom.to_csv(C.DIR_TAB / "T4_chinh_sach_tom_tat.csv", encoding="utf-8-sig")
    vd = cs.sort_values("du_bao_7_ngay", ascending=False).head(12)[["ten", "abc", "du_bao_7_ngay", "sigma_ngay", "SS", "ROP", "EOQ", "Min", "Max"]]
    vd.to_csv(C.DIR_TAB / "T4_chinh_sach_vi_du.csv", encoding="utf-8-sig")
    do_nhay = pd.DataFrame({"L": [1, 3, 7], "von_SS": [(cs["SS_L1"] * cs["gia_von"]).sum(), cs["von_SS"].sum(), (cs["SS_L7"] * cs["gia_von"]).sum()]})
    eoq_s = []
    for S in (15_000, 30_000, 60_000):
        eo = np.ceil(np.sqrt(2 * cs["D_nam"] * S / H.where(H > 0)))
        eoq_s.append({"S": S, "EOQ_tv": float(eo.median()), "so_lan_dat_nam_tv": float((cs["D_nam"] / eo).median())})
    do_nhay.to_csv(C.DIR_TAB / "T4_do_nhay_lead_time.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(eoq_s).to_csv(C.DIR_TAB / "T4_do_nhay_chi_phi_dat.csv", index=False, encoding="utf-8-sig")

    # ---------- 4) phân vị newsvendor ----------
    cs["Cu"] = (cs["gia_ban"] - cs["gia_von"]).clip(lower=0)
    cs["Co"] = np.where(cs["hang_tuoi"], cs["gia_von"] * 0.5, cs["gia_von"] * C.TY_LE_CHI_PHI_LUU / 52)
    cs["tau"] = (cs["Cu"] / (cs["Cu"] + cs["Co"])).clip(0.5, 0.95)
    # phân phối tỷ số thực tế/dự báo theo tuần ở giai đoạn CHỌN (không nhìn giai đoạn chấm điểm)
    ewc = bt[bt.giai_doan == "chon"].dropna(subset=["y"]).groupby(["id", "goc"]).agg(y=("y", "sum"), f=(model, "sum"), kieu=("kieu", "first"))
    ewc = ewc[ewc.f > 0.5]
    ewc["r"] = ewc["y"] / ewc["f"]
    cs["kieu"] = cs.index.map(bt.groupby("id")["kieu"].first())

    def q_ratio(row):
        g = ewc.loc[ewc.kieu == row.kieu, "r"]
        g = g if len(g) >= 30 else ewc["r"]
        return float(np.quantile(g, row.tau))
    cs["he_so_phan_vi"] = cs.apply(q_ratio, axis=1)
    hp = ewc.groupby("kieu")["r"].quantile([0.5, 0.8, 0.9, 0.95]).unstack()
    hp.to_csv(C.DIR_TAB / "T4_he_so_phan_vi.csv", encoding="utf-8-sig")
    tau_bang = cs.groupby(["hang_tuoi"]).agg(so_ma=("tau", "size"), tau_tv=("tau", "median"), tau_min=("tau", "min"), tau_max=("tau", "max"))
    tau_bang.to_csv(C.DIR_TAB / "T4_tau.csv", encoding="utf-8-sig")

    # ---------- 5) mô phỏng 8 tuần chấm điểm ----------
    c = bt[bt.giai_doan == "cham"].copy()
    wk = c.groupby(["id", "goc"]).agg(y=("y", lambda s: s.fillna(0).sum()), f_mh=(model, "sum"), f_ma=("MA28", "sum")).reset_index()
    wk = wk.merge(cs[["sigma_chon", "Z", "he_so_phan_vi", "gia_ban", "gia_von", "hang_tuoi"]], left_on="id", right_index=True, how="inner")
    wk["S_nham"] = np.ceil(wk["f_ma"])
    wk["S_mh"] = np.ceil(wk["f_mh"])
    wk["S_ss"] = np.ceil(wk["f_mh"] + wk["Z"] * wk["sigma_chon"] * np.sqrt(7))
    wk["S_pv"] = np.ceil(wk["f_mh"] * wk["he_so_phan_vi"])
    # đề xuất: hàng thường giữ SS theo ABC; hàng tươi nhập theo phân vị τ (không giữ dự trữ vượt hạn dùng)
    wk["S_kh"] = np.where(wk["hang_tuoi"], wk["S_pv"], wk["S_ss"])
    kq = []
    for pol, ten in [("S_nham", "Cách nhẩm (TB 28 ngày)"), ("S_mh", "Dự báo điểm của mô hình"),
                     ("S_ss", "Mô hình + tồn kho an toàn (Z·σ·√7)"), ("S_pv", "Mô hình + phân vị newsvendor"),
                     ("S_kh", "Đề xuất: SS cho hàng thường, phân vị cho hàng tươi")]:
        tot = {"thieu_sl": 0, "ban": 0, "cau": 0, "lo_ln": 0, "luu": 0, "hong": 0, "hong_sl": 0, "ton_tb": 0, "tuan_het": 0, "tuan_co_cau": 0}
        for sid, g in wk.sort_values("goc").groupby("id"):
            inv = 0.0
            for r in g.itertuples():
                S = getattr(r, pol)
                inv = max(inv, S)  # nhập lên mức S đầu tuần (không trả hàng nếu đang dư)
                ban_ = min(r.y, inv); thieu = r.y - ban_
                ton_dau = inv; inv -= ban_
                tot["thieu_sl"] += thieu; tot["ban"] += ban_; tot["cau"] += r.y
                tot["lo_ln"] += thieu * max(r.gia_ban - r.gia_von, 0)
                tot["luu"] += (ton_dau + inv) / 2 * r.gia_von * C.TY_LE_CHI_PHI_LUU / 52
                tot["ton_tb"] += (ton_dau + inv) / 2 * r.gia_von
                if r.y > 0:
                    tot["tuan_co_cau"] += 1; tot["tuan_het"] += thieu > 0
                if r.hang_tuoi and inv > 0:   # hàng hạn dùng ≤ 7 ngày: phần dư cuối tuần bị huỷ
                    tot["hong"] += inv * r.gia_von; tot["hong_sl"] += inv; inv = 0
        n_tuan = wk["goc"].nunique()
        kq.append({"chinh_sach": ten, "fill_rate": tot["ban"] / tot["cau"], "ty_le_tuan_du_hang": 1 - tot["tuan_het"] / tot["tuan_co_cau"],
                   "hang_thieu_sl": tot["thieu_sl"], "ln_mat_trieu": tot["lo_ln"] / 1e6, "chi_phi_luu_trieu": tot["luu"] / 1e6,
                   "hang_huy_trieu": tot["hong"] / 1e6, "tong_chi_phi_trieu": (tot["lo_ln"] + tot["luu"] + tot["hong"]) / 1e6,
                   "ton_kho_tb_trieu": tot["ton_tb"] / n_tuan / 1e6})
    sim = pd.DataFrame(kq)
    sim.to_csv(C.DIR_TAB / "T4_mo_phong.csv", index=False, encoding="utf-8-sig")
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    x = np.arange(len(sim)); lab = ["Nhẩm\nTB28", "Mô hình\n(điểm)", "Mô hình\n+ SS", "Mô hình\n+ phân vị", "Đề xuất\nkết hợp"]
    ax[0].bar(x, sim["ln_mat_trieu"], color=C.MAU["nhan"], label="LN mất do thiếu hàng")
    ax[0].bar(x, sim["chi_phi_luu_trieu"], bottom=sim["ln_mat_trieu"], color=C.MAU["cam"], label="Chi phí lưu kho")
    ax[0].bar(x, sim["hang_huy_trieu"], bottom=sim["ln_mat_trieu"] + sim["chi_phi_luu_trieu"], color=C.MAU["xam"], label="Hàng tươi huỷ")
    ax[0].set_xticks(x, lab); ax[0].set_ylabel("Triệu đồng / 8 tuần"); ax[0].legend(fontsize=8); ax[0].set_title("Chi phí theo cách nhập hàng")
    ax[1].bar(x, sim["fill_rate"], color=C.MAU["chinh"]); fmt_pct(ax[1]); ax[1].set_ylim(sim["fill_rate"].min() - .05, 1)
    for i, (v, t) in enumerate(zip(sim["fill_rate"], sim["ton_kho_tb_trieu"])):
        ax[1].text(i, v + .004, f"{vn_number(v*100,1)}%\ntồn {vn_number(t,0)} tr", ha="center", fontsize=8)
    ax[1].set_xticks(x, lab); ax[1].set_title("Tỷ lệ đáp ứng nhu cầu (fill rate) và tồn kho TB")
    save(fig, "H4_5_mo_phong")

    # ---------- 6) cảnh báo ----------
    hh = pd.read_csv(C.DIR_TAB / "T3_nghi_het_hang.csv", dtype={"ma_hang": str})
    dang_het = hh[hh.den_cuoi_ky & hh.abc.isin(["A", "B"])].drop_duplicates("ma_hang").set_index("ma_hang")
    gan30 = stg[(stg.ngay > stg.ngay.max() - pd.Timedelta(days=30)) & (stg.kenh == "BAN_LE")]
    m30 = gan30.groupby("ma_hang").agg(dt=("dt_thuc", "sum"), ln=("ln_thuc", "sum"), gv_cao=("gia_von_sach", "max"), gb=("gia_ban", "median"))
    ban_lo = m30[(m30.ln < 0) & (m30.dt > 200_000)]
    si = pd.read_csv(C.DIR_TAB / "T3_mua_si.csv", dtype={"ma_hang": str}).set_index("ma_hang")
    si_tx = si[si.muc == "Thường xuyên"]
    so_thang_si = fe["mua_si"]["so_thang"]
    lich = pd.read_parquet(C.DIR_STG / "lich_le.parquet")
    hs = pd.read_csv(C.DIR_TAB / "T3_he_so_le.csv")
    o = stg.ngay.max()
    sap = lich[(lich.ngay_le > o) & (lich.ngay_le <= o + pd.Timedelta(days=35))].merge(hs[["ten_dip", "he_so_sl", "he_so_sl_co"]], on="ten_dip", how="left")
    rows = []
    for ma, r in dang_het.iterrows():
        rows.append({"muc": "1-KHẨN", "loai": "NGHI_DANG_HET_HANG", "ma_hang": ma, "ten": r["ten"], "abc": r["abc"],
                     "chi_tiet": f"Không bán {int(r.so_ngay)} ngày mở cửa liên tiếp tới cuối kỳ (bình thường bán {vn_number(r.p_ngay_co_ban*100,0)}% số ngày)",
                     "goi_y": f"Kiểm kho; nếu hết thì nhập ngay tối thiểu ROP = {int(cs.loc[ma,'ROP']) if ma in cs.index and pd.notna(cs.loc[ma,'ROP']) else '—'}"})
    for ma, r in ban_lo.iterrows():
        rows.append({"muc": "2-CAO", "loai": "BAN_LO_30_NGAY", "ma_hang": ma, "ten": dim.loc[ma, "ten_hang"] if ma in dim.index else ma,
                     "abc": abc.loc[ma, "abc"] if ma in abc.index else "", "chi_tiet": f"Lỗ {vn_number(-r.ln/1e3,0)} nghìn đ trên doanh thu {vn_number(r['dt']/1e6,2)} triệu đ (30 ngày)",
                     "goi_y": "Đối chiếu giá vốn với hoá đơn nhập; điều chỉnh giá bán nếu giá nhập đã tăng"})
    for ma, r in si_tx.iterrows():
        rows.append({"muc": "3-TB", "loai": "DU_PHONG_DON_SI", "ma_hang": ma, "ten": r["ten"], "abc": abc.loc[ma, "abc"] if ma in abc.index else "",
                     "chi_tiet": f"Có đơn sỉ ở {int(r.so_thang)}/{so_thang_si} tháng, trung vị {vn_number(r.sl_tv,0)} sp/lần",
                     "goi_y": f"Giữ thêm {int(r.du_phong)} sp ngoài mức Max bán lẻ"})
    for r in sap.itertuples():
        rows.append({"muc": "3-TB", "loai": "DIP_LE_SAP_TOI", "ma_hang": "", "ten": r.ten_dip, "abc": "",
                     "chi_tiet": f"{r.ngay_le:%d/%m/%Y}; hệ số số lượng lịch sử {vn_number(r.he_so_sl,2) if pd.notna(r.he_so_sl) else 'chưa có'}"
                                  + (f", sau khi co về 1: {vn_number(r.he_so_sl_co,2)}" if pd.notna(r.he_so_sl) else ""),
                     "goi_y": "Điều chỉnh dự báo theo hệ số đã co về 1" if pd.notna(r.he_so_sl) else "Chưa có lịch sử – theo dõi"})
    cb = pd.DataFrame(rows)
    cb.to_csv(C.DIR_OUT / "canh_bao.csv", index=False, encoding="utf-8-sig")
    cbt = cb.groupby(["muc", "loai"]).size().rename("so_canh_bao").reset_index()
    cbt.to_csv(C.DIR_TAB / "T4_canh_bao_tom_tat.csv", index=False, encoding="utf-8-sig")

    facts = {"model": model, "so_ma": len(cs), "tom": tom.to_dict(orient="index"), "do_nhay_L": do_nhay.to_dict(orient="records"),
             "do_nhay_S": eoq_s, "sim": sim.to_dict(orient="records"), "tau": tau_bang.reset_index().to_dict(orient="records"),
             "so_hang_tuoi": int(cs.hang_tuoi.sum()), "canh_bao": cbt.to_dict(orient="records"),
             "von_SS_tong": float(cs["von_SS"].sum()), "von_Max_tong": float(cs["von_Max"].sum()),
             "du_bao_7_tong": float(cs["du_bao_7_ngay"].sum()), "ngay_du_bao": [str(fut.ngay.min().date()), str(fut.ngay.max().date())],
             "sap_le": sap[["ten_dip", "ngay_le"]].astype(str).to_dict(orient="records")}
    (C.DIR_OUT / "facts_inventory.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(tom.round(1).to_string()); print(sim.round(3).to_string()); print(cbt.to_string()); print(tau_bang); print(hp.round(2))


if __name__ == "__main__":
    main()
