"""B05 – Dự báo nhu cầu bán lẻ 7 ngày & kiểm định trượt theo thời gian (Chương 4).

Hai cấp dự báo:
  * nhom3   : nhóm hàng cấp 3 (cấp lập kế hoạch nhập hàng)
  * ma_hang : từng mã hàng nhóm A và B (cấp tính tồn kho an toàn – theo cách làm P18–P21)

Thiết kế kiểm định (rolling origin): 12 mốc cắt theo tuần, mỗi mốc dự báo 7 ngày (T2–CN).
4 mốc đầu = giai đoạn CHỌN mô hình, 8 mốc sau = giai đoạn CHẤM ĐIỂM. Mọi đặc trưng chỉ dùng dữ liệu
tới hết ngày mốc cắt. Ngày đóng cửa không được chấm điểm.
"""
import json
import time

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy import stats

import config as C
from plot_style import fmt_int, fmt_pct, plt, save, vn_number

TEN_MH = {
    "Naive7": "Naive cùng thứ tuần trước", "MA7": "Trung bình trượt 7 ngày", "MA28": "Trung bình trượt 28 ngày (cách nhẩm)",
    "SMA_thu": "TB cùng thứ 4 tuần", "SES": "San bằng mũ đơn (SES)", "Croston": "Croston", "SBA": "Croston–SBA",
    "TSB": "TSB", "LGBM_Poisson": "LightGBM toàn cục (Poisson)", "LGBM_Tweedie": "LightGBM toàn cục (Tweedie)",
    "TH_LGBM_SBA": "Tổ hợp LightGBM + SBA", "TH_LGBM_SES_SBA": "Tổ hợp LightGBM + SES + SBA",
}


# ====================== chuẩn bị ma trận ======================
def ma_tran(level):
    if level == "nhom3":
        d = pd.read_parquet(C.DIR_STG / "mart_ngay_nhom3.parquet").rename(columns={"nhom3": "id"})
        kieu = pd.read_parquet(C.DIR_STG / "kieu_nhu_cau_nhom3.parquet")["kieu"]
        nhom = d.groupby("id")["nganh"].first()
    else:
        d = pd.read_parquet(C.DIR_STG / "mart_ngay_ma_hang.parquet").rename(columns={"ma_hang": "id"})
        abc = pd.read_parquet(C.DIR_STG / "abc_xyz.parquet").set_index("ma_hang")
        keep = abc.index[abc["abc"].isin(["A", "B"])]
        d = d[d["id"].isin(keep)]
        kieu = pd.read_parquet(C.DIR_STG / "kieu_nhu_cau_ma_hang.parquet")["kieu"]
        nhom = pd.read_parquet(C.DIR_STG / "dim_ma_hang.parquet").set_index("ma_hang")["nhom3"]
    Y = d.pivot(index="ngay", columns="id", values="sl").sort_index()
    mo = d.groupby("ngay")["mo_cua"].first().reindex(Y.index)
    return Y, mo, kieu.reindex(Y.columns), nhom.reindex(Y.columns)


# ====================== mô hình thống kê (vector hoá theo chuỗi) ======================
def ffill_closed(Y):
    """Ngày đóng cửa (NaN) bị bỏ qua: các phương pháp đệ quy không cập nhật ở ngày đó."""
    return Y


def ses_level(V, alpha):
    lv = np.full(V.shape[1], np.nan)
    for t in range(V.shape[0]):
        v = V[t]
        ok = ~np.isnan(v)
        first = ok & np.isnan(lv)
        lv[first] = v[first]
        upd = ok & ~first
        lv[upd] = lv[upd] + alpha[upd] * (v[upd] - lv[upd])
    return lv


def chon_alpha_ses(V, grid=(0.05, 0.1, 0.2, 0.3, 0.5)):
    sse = []
    for a in grid:
        lv = np.full(V.shape[1], np.nan); s = np.zeros(V.shape[1])
        for t in range(V.shape[0]):
            v = V[t]; ok = ~np.isnan(v)
            e = np.where(ok & ~np.isnan(lv), v - lv, 0.0); s += e ** 2
            first = ok & np.isnan(lv); lv[first] = v[first]
            upd = ok & ~first; lv[upd] = lv[upd] + a * (v[upd] - lv[upd])
        sse.append(s)
    return np.array(grid)[np.argmin(np.vstack(sse), axis=0)]


def croston_family(V, alpha=0.1, beta=0.05):
    """Khởi tạo theo trung bình của cửa sổ (z0 = TB các lần có bán, p0 = ADI, π0 = tỷ lệ ngày có bán)
    để tránh lệch dương khi khởi tạo p = 1 ở chuỗi thưa (Syntetos & Boylan, 2005)."""
    n = V.shape[1]
    okd = ~np.isnan(V); posd = okd & (V > 0)
    n_pos = posd.sum(axis=0); n_ok = okd.sum(axis=0)
    z = np.where(n_pos > 0, np.nansum(np.where(posd, V, 0), axis=0) / np.maximum(n_pos, 1), np.nan)
    p = np.where(n_pos > 0, n_ok / np.maximum(n_pos, 1), np.nan)
    q = np.ones(n)
    tz = z.copy(); tp = np.where(n_ok > 0, n_pos / np.maximum(n_ok, 1), np.nan)
    for t in range(V.shape[0]):
        v = V[t]; ok = ~np.isnan(v)
        pos = ok & (v > 0) & ~np.isnan(z)
        z[pos] += alpha * (v[pos] - z[pos]); p[pos] += alpha * (q[pos] - p[pos])
        q[pos] = 1; q[ok & (v <= 0)] += 1
        u2 = ok & ~np.isnan(tp)
        tp[u2] += beta * (pos[u2].astype(float) - tp[u2])
        tz[pos] += alpha * (v[pos] - tz[pos])
    cro = z / p
    return np.nan_to_num(cro), np.nan_to_num(cro * (1 - alpha / 2)), np.nan_to_num(tz * tp)


def du_bao_thong_ke(Y, goc, ngay_dich, prof_thu):
    """Trả về dict tên -> mảng (7, n_series) dự báo cho 7 ngày sau mốc `goc`."""
    H = Y.loc[:goc]
    V = H.values
    n = V.shape[1]
    w = prof_thu.loc[ngay_dich.day_of_week].values[:, None]  # hệ số thứ cửa hàng (7,1)
    out = {}
    last7 = H.iloc[-7:]
    out["Naive7"] = np.nan_to_num(last7.reindex(ngay_dich - pd.Timedelta(days=7)).values)
    # ngày tuần trước đóng cửa -> dùng TB cùng thứ 4 tuần
    m7 = np.nanmean(H.iloc[-7:].values, axis=0); m28 = np.nanmean(H.iloc[-28:].values, axis=0)
    out["MA7"] = np.nan_to_num(m7)[None, :] * w
    out["MA28"] = np.nan_to_num(m28)[None, :] * w
    smt = []
    for dd in ngay_dich:
        lag = [dd - pd.Timedelta(days=7 * k) for k in range(1, 5)]
        smt.append(np.nanmean(H.reindex(lag).values, axis=0))
    out["SMA_thu"] = np.nan_to_num(np.vstack(smt))
    nan_naive = np.isnan(last7.reindex(ngay_dich - pd.Timedelta(days=7)).values)
    out["Naive7"] = np.where(nan_naive, out["SMA_thu"], out["Naive7"])
    V2 = V[-120:]
    alpha = chon_alpha_ses(V2)
    out["SES"] = np.nan_to_num(ses_level(V2, alpha))[None, :] * w
    cro, sba, tsb = croston_family(V[-180:])
    out["Croston"] = cro[None, :] * w; out["SBA"] = sba[None, :] * w; out["TSB"] = tsb[None, :] * w
    return out


# ====================== LightGBM toàn cục, dự báo trực tiếp nhiều bước ======================
def dac_trung_tai_goc(Y, goc_list, ma_id, le_ngay, hd_ngay, kieu_code, nhom_code):
    """Tạo bảng đặc trưng cho mỗi (mốc cắt o, chuỗi, h=1..7). Chỉ dùng dữ liệu <= o."""
    V = Y.values; idx = {d: i for i, d in enumerate(Y.index)}
    cs = np.nancumsum(np.nan_to_num(V), axis=0); cnt = np.cumsum(~np.isnan(V), axis=0)
    pos = np.cumsum(np.nan_to_num(V) > 0, axis=0)
    hdv = hd_ngay.reindex(Y.index).values
    rows = []
    for o in goc_list:
        i = idx[o]
        def mean_back(k):
            a = i - k
            s = cs[i] - (cs[a] if a >= 0 else 0); c = cnt[i] - (cnt[a] if a >= 0 else 0)
            return np.where(c > 0, s / np.maximum(c, 1), np.nan)
        m7, m28, m56, m112 = mean_back(7), mean_back(28), mean_back(56), mean_back(112)
        p28 = (pos[i] - pos[max(i - 28, 0)]) / np.maximum(cnt[i] - cnt[max(i - 28, 0)], 1)
        # số ngày kể từ lần bán cuối
        last = V[max(0, i - 90): i + 1]
        has = np.nan_to_num(last) > 0
        dsl = np.where(has.any(axis=0), np.argmax(has[::-1], axis=0), 90)
        tr7 = np.nanmean(hdv[max(0, i - 6): i + 1]) / max(np.nanmean(hdv[max(0, i - 55): i + 1]), 1e-9)
        lag0 = np.nan_to_num(V[i])
        for h in range(1, 8):
            dd = o + pd.Timedelta(days=h)
            j = i + h
            # trung bình cùng thứ 4 tuần gần nhất (so với ngày dự báo)
            ks = [j - 7 * k for k in range(1, 5) if j - 7 * k <= i]
            smt = np.nanmean(V[ks], axis=0) if ks else m28
            yv = V[j] if j < len(V) else np.full(V.shape[1], np.nan)
            rows.append(pd.DataFrame({
                "goc": o, "ngay": dd, "id": ma_id, "h": h, "thu": dd.day_of_week, "ngay_thang": dd.day,
                "le": le_ngay.get(dd, 0), "m7": m7, "m28": m28, "m56": m56, "m112": m112, "smt": smt,
                "p28": p28, "dsl": dsl, "lag0": lag0, "xu_huong": m7 / np.where(m56 > 0, m56, np.nan),
                "luong_khach": tr7, "kieu": kieu_code, "nhom": nhom_code, "y": yv}))
    return pd.concat(rows, ignore_index=True)


FEATS = ["h", "thu", "ngay_thang", "le", "m7", "m28", "m56", "m112", "smt", "p28", "dsl", "lag0", "xu_huong", "luong_khach", "kieu", "nhom", "id_code"]


def train_lgbm(train, objective, seed=C.SEED):
    params = dict(objective=objective, n_estimators=250 if C.NHANH else 450, learning_rate=0.04, num_leaves=31, min_child_samples=40,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, random_state=seed, verbose=-1)
    if objective == "tweedie":
        params["tweedie_variance_power"] = 1.3
    m = lgb.LGBMRegressor(**params)
    tr = train.dropna(subset=["y"])
    m.fit(tr[FEATS], tr["y"], categorical_feature=["kieu", "nhom", "id_code"])
    return m


# ====================== thước đo ======================
def diem(df, col, scale=None):
    d = df.dropna(subset=["y", col])
    y, f = d["y"].values, np.clip(d[col].values, 0, None)
    e = f - y
    w = d.groupby(["id", "goc"]).agg(y=("y", "sum"), f=(col, "sum"))
    ss_tot = ((w.y - w.y.mean()) ** 2).sum()
    nz = (np.abs(y) + np.abs(f)) > 0
    r = {"WAPE": np.abs(e).sum() / y.sum(), "WAPE_tuan": np.abs(w.f - w.y).sum() / w.y.sum(),
         "MAE": np.abs(e).mean(), "RMSE": np.sqrt((e ** 2).mean()),
         "sMAPE": np.mean(2 * np.abs(e[nz]) / (np.abs(y[nz]) + np.abs(f[nz]))),
         "Bias": e.sum() / y.sum(), "R2_tuan": 1 - ((w.f - w.y) ** 2).sum() / ss_tot if ss_tot > 0 else np.nan}
    if scale is not None:
        sc = d["id"].map(scale).values
        r["MASE"] = np.abs(e).sum() / np.nansum(sc)
    return r


def chay_level(level):
    t0 = time.time()
    Y, mo, kieu, nhom = ma_tran(level)
    Y.loc[~mo.values.astype(bool)] = np.nan  # ngày đóng cửa = NaN
    ngay_cuoi = Y.index.max()
    goc_cuoi = ngay_cuoi - pd.Timedelta(days=7)
    gocs = [goc_cuoi - pd.Timedelta(days=7 * k) for k in range(C.SO_MOC_KIEM_DINH - 1, -1, -1)]
    gocs_chon, gocs_cham = gocs[:C.SO_MOC_CHON], gocs[C.SO_MOC_CHON:]
    # hệ số thứ trong tuần của cửa hàng: tính trên 8 tuần trước mỗi mốc
    nk = pd.read_parquet(C.DIR_STG / "mart_ngay_cua_hang.parquet").set_index("ngay")
    sl_ch = nk["sl_BAN_LE"].where(nk["mo_cua"])
    hd_ngay = nk["so_hd_BAN_LE"].where(nk["mo_cua"])
    cs = pd.read_parquet(C.DIR_STG / "lich_le_cua_so.parquet")
    le_ngay = {d: 1 for d in cs["ngay"]}
    kieu_code = kieu.fillna("NA").astype("category").cat.codes.values
    nhom_code = nhom.fillna("NA").astype("category").cat.codes.values
    ma_id = Y.columns.values

    # bảng đặc trưng cho mọi mốc (mỗi 2 ngày ở lịch sử để huấn luyện, đủ mọi mốc kiểm định)
    i_min = 120
    buoc = (4 if level == "nhom3" else 8) if C.NHANH else (2 if level == "nhom3" else 4)
    goc_train_all = [d for d in Y.index[i_min::buoc] if d <= goc_cuoi]
    goc_all = sorted(set(goc_train_all) | set(gocs))
    F = dac_trung_tai_goc(Y, goc_all, ma_id, le_ngay, hd_ngay, kieu_code, nhom_code)
    F["id_code"] = pd.Categorical(F["id"]).codes
    print(level, "bảng đặc trưng", F.shape, f"{time.time()-t0:.0f}s")

    # scale cho MASE: MAE naive7 trong lịch sử trước mốc đầu tiên
    Hs = Y.loc[:gocs[0]]
    scale = (Hs - Hs.shift(7)).abs().mean()

    kq = []
    for o in gocs:
        ngay_dich = pd.date_range(o + pd.Timedelta(days=1), periods=7)
        prof = sl_ch.loc[o - pd.Timedelta(days=55): o]
        prof = (prof.groupby(prof.index.day_of_week).mean() / prof.mean()).reindex(range(7)).fillna(1.0)
        st = du_bao_thong_ke(Y, o, ngay_dich, prof)
        base = pd.DataFrame({"goc": np.repeat(o, 7 * len(ma_id)), "ngay": np.repeat(ngay_dich, len(ma_id)),
                             "id": np.tile(ma_id, 7)})
        for k, v in st.items():
            base[k] = v.reshape(-1)
        tr = F[(F["goc"] + pd.to_timedelta(F["h"], unit="D")) <= o]
        te = F[F["goc"] == o]
        for obj, ten in [("poisson", "LGBM_Poisson"), ("tweedie", "LGBM_Tweedie")]:
            m = train_lgbm(tr, obj)
            p = te[["ngay", "id"]].copy(); p[ten] = m.predict(te[FEATS])
            base = base.merge(p, on=["ngay", "id"], how="left")
            if o == gocs[-1] and obj == "poisson":
                imp = pd.DataFrame({"dac_trung": FEATS, "gain": m.booster_.feature_importance("gain")})
                imp["ty_le"] = imp["gain"] / imp["gain"].sum()
                imp.sort_values("gain", ascending=False).to_csv(C.DIR_TAB / f"T4_do_quan_trong_{level}.csv", index=False, encoding="utf-8-sig")
        base["y"] = Y.reindex(ngay_dich).values.reshape(-1)
        kq.append(base)
        print(level, o.date(), f"{time.time()-t0:.0f}s")
    R = pd.concat(kq, ignore_index=True)
    R["TH_LGBM_SBA"] = (R["LGBM_Poisson"] + R["SBA"]) / 2
    R["TH_LGBM_SES_SBA"] = (R["LGBM_Poisson"] + R["SES"] + R["SBA"]) / 3
    R["giai_doan"] = np.where(R["goc"].isin(gocs_chon), "chon", "cham")
    R["kieu"] = R["id"].map(kieu)
    R.to_parquet(C.DIR_STG / f"backtest_{level}.parquet", index=False)

    mh = list(TEN_MH)
    bang = []
    for gd in ["chon", "cham"]:
        for m_ in mh:
            r = diem(R[R.giai_doan == gd], m_, scale); r.update({"giai_doan": gd, "mo_hinh": m_}); bang.append(r)
    B = pd.DataFrame(bang)
    chon = B[(B.giai_doan == "chon") & (B.Bias.abs() <= C.NGUONG_BIAS_CHON)].sort_values(C.TIEU_CHI_CHON[level])
    pd.DataFrame({"tieu_chi": [C.TIEU_CHI_CHON[level]]}).to_csv(C.DIR_TAB / f"T4_tieu_chi_{level}.csv", index=False)
    mo_hinh_chon = chon["mo_hinh"].iloc[0] if len(chon) else B[B.giai_doan == "chon"].sort_values(C.TIEU_CHI_CHON[level])["mo_hinh"].iloc[0]
    B.to_csv(C.DIR_TAB / f"T4_diem_{level}.csv", index=False, encoding="utf-8-sig")
    return R, B, mo_hinh_chon, gocs, scale


def kiem_dinh(R, chon, so_sanh, level):
    """(1) Wilcoxon cặp trên sai số tuyệt đối tuần của từng chuỗi (quan sát chéo, đúng giả định cặp);
       (2) Diebold–Mariano trên chuỗi THỜI GIAN chênh lệch tổn thất tuần ở cấp cửa hàng (HAC Newey–West)."""
    c = R[R.giai_doan == "cham"].dropna(subset=["y"])
    w = c.groupby(["id", "goc"]).agg(y=("y", "sum"), a=(chon, "sum"), b=(so_sanh, "sum"))
    s = w.assign(ea=(w.a - w.y).abs(), eb=(w.b - w.y).abs()).groupby("id")[["ea", "eb", "y"]].sum()
    s = s[s.y > 0]
    if chon == so_sanh:
        return {"so_chuoi": int(len(s)), "ty_le_chuoi_tot_hon": 0.0, "wilcoxon_p": float("nan"), "dm_stat": float("nan"),
                "dm_p": float("nan"), "so_ngay_dm": 0}
    wil = stats.wilcoxon(s["ea"], s["eb"], alternative="two-sided")
    # DM theo ngày ở cấp tổng (|e| loss), độ trễ HAC = 6
    t = c.groupby("ngay").agg(y=("y", "sum"), a=(chon, "sum"), b=(so_sanh, "sum"))
    dlt = (t.a - t.y).abs() - (t.b - t.y).abs()
    T = len(dlt); dbar = dlt.mean(); L = 6
    g = [np.sum((dlt - dbar).values[k:] * (dlt - dbar).values[:T - k]) / T for k in range(L + 1)]
    lrv = g[0] + 2 * sum((1 - k / (L + 1)) * g[k] for k in range(1, L + 1))
    dm = dbar / np.sqrt(lrv / T)
    dm *= np.sqrt((T + 1 - 2 * L + L * (L - 1) / T) / T)  # hiệu chỉnh mẫu nhỏ Harvey–Leybourne–Newbold (1997), h = L
    p_dm = 2 * stats.t.sf(abs(dm), df=T - 1)  # kiểm định hai phía
    return {"so_chuoi": int(len(s)), "ty_le_chuoi_tot_hon": float((s.ea < s.eb).mean()), "wilcoxon_p": float(wil.pvalue),
            "dm_stat": float(dm), "dm_p": float(p_dm), "so_ngay_dm": int(T)}


def theo_cap_gop(R, cols, nhom_map, nganh_map=None):
    c = R[R.giai_doan == "cham"].dropna(subset=["y"]).copy()
    out = []
    lv = {"Nhóm cấp 3": c}
    if nganh_map is not None:
        lv["Ngành hàng"] = c.assign(id=c["id"].map(nganh_map)).groupby(["id", "goc", "ngay"], as_index=False)[["y"] + cols].sum()
    lv["Toàn cửa hàng"] = c.assign(id="ALL").groupby(["id", "goc", "ngay"], as_index=False)[["y"] + cols].sum()
    for k, d in lv.items():
        for m_ in cols:
            r = diem(d, m_); out.append({"cap": k, "mo_hinh": m_, "WAPE_tuan": r["WAPE_tuan"], "WAPE": r["WAPE"], "Bias": r["Bias"]})
    return pd.DataFrame(out)


def main():
    facts = {}
    for level in ["nhom3", "ma_hang"]:
        R, B, chon, gocs, scale = chay_level(level)
        facts[level] = {"mo_hinh_chon": chon, "goc_dau": str(gocs[0].date()), "goc_cuoi": str(gocs[-1].date()),
                        "so_chuoi": int(R["id"].nunique()), "diem": B.to_dict(orient="records")}
        cham = B[B.giai_doan == "cham"].set_index("mo_hinh")
        facts[level]["kiem_dinh_vs_MA28"] = kiem_dinh(R, chon, "MA28", level)
        facts[level]["kiem_dinh_vs_SMA_thu"] = kiem_dinh(R, chon, "SMA_thu", level)
        # theo kiểu nhu cầu
        kt = []
        for k, g in R[R.giai_doan == "cham"].groupby("kieu"):
            for m_ in [chon, "MA28", "SBA", "LGBM_Poisson", "SES"]:
                r = diem(g, m_); kt.append({"kieu": k, "mo_hinh": m_, "WAPE_tuan": r["WAPE_tuan"], "Bias": r["Bias"], "so_chuoi": g["id"].nunique()})
        pd.DataFrame(kt).drop_duplicates(["kieu", "mo_hinh"]).to_csv(C.DIR_TAB / f"T4_theo_kieu_{level}.csv", index=False, encoding="utf-8-sig")
        if level == "nhom3":
            n3 = pd.read_parquet(C.DIR_STG / "mart_ngay_nhom3.parquet").groupby("nhom3")["nganh"].first()
            cg = theo_cap_gop(R, [chon, "MA28", "SMA_thu", "LGBM_Poisson", "SBA"], None, n3)
            cg = cg.drop_duplicates(["cap", "mo_hinh"])
            cg.to_csv(C.DIR_TAB / "T4_cap_gop.csv", index=False, encoding="utf-8-sig")
            facts[level]["cap_gop"] = cg.to_dict(orient="records")
            # Hình so sánh mô hình
            b = B[B.giai_doan == "cham"].sort_values("WAPE_tuan")
            fig, ax = plt.subplots(figsize=(9, 4.6))
            cl = [C.MAU["nhan"] if m_ == chon else (C.MAU["cam"] if m_ == "MA28" else C.MAU["chinh"]) for m_ in b.mo_hinh]
            ax.barh([TEN_MH[m_] for m_ in b.mo_hinh], b["WAPE_tuan"], color=cl)
            for yy, (v, bi) in enumerate(zip(b["WAPE_tuan"], b["Bias"])):
                ax.text(v + .003, yy, f"{vn_number(v*100,1)}% (bias {vn_number(bi*100,1)}%)", va="center", fontsize=8)
            ax.invert_yaxis(); fmt_pct(ax, "x"); ax.set_xlabel("WAPE theo tuần – 8 mốc chấm điểm")
            ax.set_xlim(0, b["WAPE_tuan"].max() * 1.35)
            ax.set_title("So sánh sai số các mô hình ở cấp nhóm hàng cấp 3")
            save(fig, "H4_2_so_sanh_mo_hinh")
            # Hình dự báo vs thực tế cấp cửa hàng
            t = R.groupby("ngay")[["y", chon, "MA28"]].sum(min_count=1)
            fig, ax = plt.subplots(figsize=(10, 3.8))
            ax.plot(t.index, t["y"], "k-", lw=1.4, label="Thực tế")
            ax.plot(t.index, t[chon], color=C.MAU["nhan"], lw=1.4, label=TEN_MH[chon])
            ax.plot(t.index, t["MA28"], color=C.MAU["cam"], lw=1, ls="--", label=TEN_MH["MA28"])
            ax.axvline(gocs[C.SO_MOC_CHON] + pd.Timedelta(hours=12), color=C.MAU["xam"], ls=":")
            ax.text(gocs[C.SO_MOC_CHON], ax.get_ylim()[1] * .95, "  ← chọn | chấm điểm →", color=C.MAU["xam"], fontsize=8)
            fmt_int(ax); ax.legend(ncol=3, loc="lower left"); ax.set_ylabel("Số lượng bán lẻ / ngày")
            ax.set_title("Dự báo và thực tế tổng số lượng bán lẻ toàn cửa hàng – 12 tuần kiểm định")
            save(fig, "H4_3_du_bao_tong")
        print(level, "chọn:", chon)
        print(B[B.giai_doan == "cham"].round(3).to_string())
    (C.DIR_OUT / "facts_forecast.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    # Hình thiết kế kiểm định
    fig, ax = plt.subplots(figsize=(10, 3.2))
    for k in range(C.SO_MOC_KIEM_DINH):
        cl = C.MAU["cam"] if k < C.SO_MOC_CHON else C.MAU["nhan"]
        ax.barh(k, 30, left=0, color=C.MAU["chinh"], alpha=.25)
        ax.barh(k, k, left=30, color=C.MAU["chinh"], alpha=.25)
        ax.barh(k, 1, left=30 + k, color=cl)
    ax.set_yticks(range(C.SO_MOC_KIEM_DINH), [f"Mốc {k+1}" for k in range(C.SO_MOC_KIEM_DINH)], fontsize=7)
    ax.invert_yaxis(); ax.set_xticks([]); ax.grid(False)
    ax.text(5, -1, "Dữ liệu huấn luyện (mở rộng dần, chỉ trước mốc cắt)", fontsize=8, color=C.MAU["chinh"])
    ax.text(30, 13.2, "Cam: 4 tuần chọn mô hình   ·   Đỏ: 8 tuần chấm điểm (mỗi ô = 7 ngày dự báo)", fontsize=8)
    ax.set_title("Thiết kế kiểm định trượt theo thời gian (rolling origin) 12 tuần")
    save(fig, "H4_1_thiet_ke_kiem_dinh")


if __name__ == "__main__":
    main()
