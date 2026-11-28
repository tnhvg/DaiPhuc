"""B05b – Giải thích mô hình LightGBM cấp nhóm hàng cấp 3 bằng SHAP (mốc cắt cuối cùng)."""
import json

import numpy as np
import pandas as pd
import shap

import b05_forecast as F5
import config as C
from plot_style import plt, save, vn_number

TEN_DT = {"m7": "TB 7 ngày gần nhất", "m28": "TB 28 ngày", "m56": "TB 56 ngày", "m112": "TB 112 ngày", "smt": "TB cùng thứ 4 tuần",
          "p28": "Tỷ lệ ngày có bán 28 ngày", "dsl": "Số ngày từ lần bán cuối", "lag0": "Số bán ngày mốc cắt", "xu_huong": "Xu hướng (TB7/TB56)",
          "luong_khach": "Lượng khách 7 ngày / 56 ngày", "kieu": "Kiểu nhu cầu", "nhom": "Ngành hàng", "id_code": "Mã nhóm hàng",
          "h": "Số ngày tới (h)", "thu": "Thứ trong tuần", "ngay_thang": "Ngày trong tháng", "le": "Nằm trong cửa sổ lễ"}


def main():
    Y, mo, kieu, nhom = F5.ma_tran("nhom3")
    Y.loc[~mo.values.astype(bool)] = np.nan
    o = Y.index.max() - pd.Timedelta(days=7)
    nk = pd.read_parquet(C.DIR_STG / "mart_ngay_cua_hang.parquet").set_index("ngay")
    hd_ngay = nk["so_hd_BAN_LE"].where(nk["mo_cua"])
    cs = pd.read_parquet(C.DIR_STG / "lich_le_cua_so.parquet"); le = {d: 1 for d in cs["ngay"]}
    kc = kieu.fillna("NA").astype("category").cat.codes.values; nc = nhom.fillna("NA").astype("category").cat.codes.values
    gocs = sorted(set([d for d in Y.index[120::2] if d <= o] + [o]))
    Fm = F5.dac_trung_tai_goc(Y, gocs, Y.columns.values, le, hd_ngay, kc, nc)
    Fm["id_code"] = pd.Categorical(Fm["id"]).codes
    tr = Fm[(Fm["goc"] + pd.to_timedelta(Fm["h"], unit="D")) <= o]
    te = Fm[Fm["goc"] == o]
    m = F5.train_lgbm(tr, "tweedie")
    ex = shap.TreeExplainer(m)
    sv = ex.shap_values(te[F5.FEATS])
    imp = pd.Series(np.abs(sv).mean(axis=0), index=F5.FEATS).sort_values()
    imp.rename(index=TEN_DT).to_csv(C.DIR_TAB / "T4_shap.csv", encoding="utf-8-sig", header=["mean_abs_shap"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh([TEN_DT[k] for k in imp.index], imp.values, color=C.MAU["chinh"])
    ax.set_xlabel("|SHAP| trung bình (log số lượng dự báo)"); ax.set_title("Mức ảnh hưởng của các đặc trưng trong LightGBM (cấp nhóm hàng cấp 3)")
    save(fig, "H4_4_shap")
    # ví dụ giải thích 1 dự báo: nhóm bán nhiều nhất, ngày đầu tiên
    top = Y.sum().idxmax()
    i = np.where((te["id"].values == top) & (te["h"].values == 1))[0][0]
    contrib = pd.Series(sv[i], index=[TEN_DT[k] for k in F5.FEATS]).sort_values(key=np.abs, ascending=False)
    ex_row = {"nhom": top, "ngay": str(te.iloc[i]["ngay"].date()), "base": float(ex.expected_value), "pred": float(m.predict(te.iloc[[i]][F5.FEATS])[0]),
              "top": contrib.head(5).round(3).to_dict()}
    json.dump({"shap_top": imp.sort_values(ascending=False).rename(index=TEN_DT).head(6).to_dict(), "vi_du": ex_row},
              open(C.DIR_OUT / "facts_shap.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(imp.sort_values(ascending=False).head(8)); print(ex_row)


if __name__ == "__main__":
    main()
