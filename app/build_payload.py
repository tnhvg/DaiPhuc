"""Gom các bảng ĐÃ TỔNG HỢP của pipeline thành app/data/payload.json cho trang web.

Python chuẩn bị dữ liệu → chèn JSON vào trang HTML/JS → Streamlit nhúng toàn màn hình.
Chỉ dùng dữ liệu tổng hợp (theo ngày, nhóm, mã hàng); không có tên nhân viên, mã hoá đơn hay giao dịch chi tiết.
Chạy:  .venv\\Scripts\\python app\\build_payload.py   (sau khi đã chạy B01–B06)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import config as C  # noqa: E402

TAB, OUT, STG = C.DIR_TAB, C.DIR_OUT, C.DIR_STG
THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def rd(name, **kw):
    f = TAB / f"{name}.csv"
    if not f.exists():                      # bước tuỳ chọn (vd. SHAP) không chạy ở chế độ nhanh -> dùng bảng mẫu
        f = ROOT / "reports" / "tables" / f"{name}.csv"
    return pd.read_csv(f, **kw)


def recs(df, nd=6):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].round(nd)
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    return json.loads(df.to_json(orient="records", force_ascii=False))


GIO = list(range(6, 23))


def bao_cao_ngay(hd, nk, sku_all, dim):
    """Số liệu cho trang 'Báo cáo cuối ngày': mỗi ngày một bản ghi gọn (doanh thu theo kênh, theo giờ, top 5 mã)."""
    h = hd[hd.kenh.isin(["BAN_LE", "DON_LON"])]
    gio = (h[h.gio.between(GIO[0], GIO[-1])].groupby(["ngay", "gio"])["dt"].sum().unstack(fill_value=0)
           .reindex(columns=GIO, fill_value=0))
    sk = sku_all[sku_all.sl > 0]
    so_sku = sk.groupby("ngay")["ma_hang"].nunique()
    top = sk.sort_values("dt", ascending=False).groupby("ngay").head(5)
    ten = dim["ten_hang"]
    top_map = {d: [[m.replace("{DEL}", ""), str(ten.get(m, m)), round(float(s), 1), round(float(v))] for m, s, v in zip(g.ma_hang, g.sl, g.dt)]
               for d, g in top.groupby("ngay")}
    out = {}
    for r in nk.itertuples():
        if not r.mo_cua:
            continue
        d = r.ngay
        out[d.strftime("%Y-%m-%d")] = {
            "le": round(r.dt_BAN_LE), "lon": round(r.dt_DON_LON), "tra": round(r.dt_TRA_HANG),
            "hd_le": int(r.so_hd_BAN_LE), "hd_lon": int(r.so_hd_DON_LON), "hd_tra": int(r.so_hd_TRA_HANG),
            "sl": round(float(r.sl_BAN_LE + r.sl_DON_LON), 1), "ln": round(r.ln_BAN_LE + r.ln_DON_LON),
            "sku": int(so_sku.get(d, 0)),
            "gio": [round(v / 1000) for v in (gio.loc[d].tolist() if d in gio.index else [0] * len(GIO))],
            "top": top_map.get(d, [])}
    return {"gio": GIO, "ngay": out}


def anh_minh_hoa():
    """Ảnh thật của cửa hàng (tuỳ chọn): đặt hero/welcome/f1/f2/f3.jpg vào app/assets; không có thì web vẽ hình minh hoạ."""
    import base64
    res = {}
    for k in ("hero", "welcome", "f1", "f2", "f3"):
        for ext, mime in ((".jpg", "jpeg"), (".jpeg", "jpeg"), (".png", "png"), (".webp", "webp")):
            f = ROOT / "app" / "assets" / f"{k}{ext}"
            if f.exists():
                res[k] = f"data:image/{mime};base64," + base64.b64encode(f.read_bytes()).decode()
                break
    return res


def main(out=None, lich_su=None, standalone=True):
    fe = json.loads((OUT / "facts_eda.json").read_text(encoding="utf-8"))
    ff = json.loads((OUT / "facts_forecast.json").read_text(encoding="utf-8"))
    fi = json.loads((OUT / "facts_inventory.json").read_text(encoding="utf-8"))
    from b05_forecast import TEN_MH

    nk = pd.read_parquet(STG / "mart_ngay_cua_hang.parquet")
    hd = pd.read_parquet(STG / "mart_hoa_don.parquet")
    p = {}
    p["meta"] = {"tu": fe["tong_quan"]["tu_ngay"], "den": fe["tong_quan"]["den_ngay"], "ngay_du_bao": fi["ngay_du_bao"],
                 "mo_hinh_nhom3": TEN_MH[ff["nhom3"]["mo_hinh_chon"]], "mo_hinh_ma_hang": TEN_MH[ff["ma_hang"]["mo_hinh_chon"]],
                 "lead_time": C.LEAD_TIME_MAC_DINH, "muc_phuc_vu": C.MUC_PHUC_VU, "nguong_ton_nhieu": C.NGUONG_TON_NHIEU_NGAY}
    p["kpi"] = {"tong_quan": fe["tong_quan"], "kenh": fe["kenh"], "cung_ky": fe["cung_ky"], "tang_gia_von": fe["tang_gia_von"],
                "het_hang": fe["het_hang"], "gio_thu": fe["gio_thu"], "tet": {k: v for k, v in fe["tet"].items() if k.startswith("hs_") or k == "ngay_tet"}}
    # doanh thu theo ngày (bán lẻ / đơn lớn)
    nk2 = nk[["ngay", "dt_BAN_LE", "dt_DON_LON", "so_hd_BAN_LE", "mo_cua"]].copy()
    p["ngay"] = recs(nk2, 0)
    p["thang"] = recs(rd("T3_chi_so_thang"), 4)
    p["cung_ky"] = recs(rd("T3_cung_ky"), 4)
    # bản đồ nhiệt giờ × thứ
    hl = hd[hd.kenh == "BAN_LE"]
    so_ngay_thu = nk[nk.mo_cua].groupby(nk.loc[nk.mo_cua, "ngay"].dt.day_of_week).size()
    hm = hl.groupby(["thu", "gio"]).size().unstack(fill_value=0).div(so_ngay_thu, axis=0).loc[:, 6:22]
    p["heat"] = {"thu": THU, "gio": [int(g) for g in hm.columns], "z": np.round(hm.values, 1).tolist()}
    # ngành, ma trận nhóm 2, ABC-XYZ, giá vốn
    p["nganh"] = recs(rd("T3_nganh"))
    p["nhom2"] = recs(rd("T3_ma_tran_nhom2"))
    ab = pd.read_parquet(STG / "abc_xyz.parquet")
    p["abcxyz"] = {"so_ma": pd.crosstab(ab.abc, ab.xyz).reindex(index=list("ABC"), columns=list("XYZ"), fill_value=0).values.tolist(),
                   "ty_trong": np.round(pd.crosstab(ab.abc, ab.xyz, values=ab.dt, aggfunc="sum", normalize=True)
                                        .reindex(index=list("ABC"), columns=list("XYZ")).fillna(0).values, 4).tolist(),
                   "abc": recs(rd("T3_abc"))}
    p["tang_gia_von"] = recs(rd("T3_tang_gia_von"))
    p["ma_lo"] = recs(rd("T3_ma_hang_lo_nhieu_nhat", dtype={"ma_hang": str}).head(15))
    p["le"] = recs(rd("T3_he_so_le"))
    p["tet_nganh"] = recs(rd("T3_he_so_tet_nganh"))
    p["luat"] = recs(rd("T3_luat_ket_hop"))
    si = rd("T3_mua_si", dtype={"ma_hang": str})
    p["mua_si"] = recs(si[si.muc == "Thường xuyên"].sort_values(["so_thang", "so_lan"], ascending=False))
    p["mua_si_muc"] = recs(rd("T3_mua_si_muc"))
    # mô hình
    for lv in ("nhom3", "ma_hang"):
        b = rd(f"T4_diem_{lv}"); b["ten"] = b["mo_hinh"].map(TEN_MH)
        p[f"diem_{lv}"] = recs(b)
    bt = pd.read_parquet(STG / "backtest_nhom3.parquet")
    ch = ff["nhom3"]["mo_hinh_chon"]
    s = bt.groupby("ngay")[["y", ch, "MA28"]].sum(min_count=1).reset_index().rename(columns={ch: "mo_hinh"})
    p["backtest"] = {"goc_cham": str(sorted(bt.loc[bt.giai_doan == "cham", "goc"].unique())[0].date()), "chuoi": recs(s, 1)}
    p["kiem_dinh"] = ff["nhom3"]["kiem_dinh_vs_MA28"]
    p["cap_gop"] = recs(rd("T4_cap_gop"))
    p["shap"] = recs(rd("T4_shap").rename(columns={"Unnamed: 0": "dac_trung"}).sort_values("mean_abs_shap", ascending=False))
    p["mo_phong"] = recs(rd("T4_mo_phong"))
    # sản phẩm: chính sách + dự báo 7 ngày + bán 8 tuần gần nhất
    cs = pd.read_csv(OUT / "chinh_sach_ton_kho.csv", dtype={"ma_hang": str})
    fut = pd.read_parquet(STG / "du_bao_7_ngay_ma_hang.parquet")
    f7 = fut.pivot(index="id", columns="ngay", values="du_bao").round(2)
    p["ngay_du_bao"] = [d.strftime("%Y-%m-%d") for d in f7.columns]
    sku = pd.read_parquet(STG / "mart_ngay_ma_hang.parquet")
    sku = sku[sku.ma_hang.isin(cs.ma_hang)]
    sku["tuan"] = sku["ngay"].dt.to_period("W-SUN").dt.start_time
    # 8 tuần gần nhất; bỏ tuần cuối nếu chưa đủ 7 ngày (dữ liệu không kết thúc vào Chủ nhật)
    tuans = sorted(sku["tuan"].unique())
    tuan_cuoi = tuans[-8:] if sku["ngay"].max().day_of_week == 6 else tuans[-9:-1]
    w = sku[sku.tuan.isin(tuan_cuoi)].groupby(["ma_hang", "tuan"])["sl"].sum().unstack(fill_value=0)
    dim = pd.read_parquet(STG / "dim_ma_hang.parquet").set_index("ma_hang")
    cs["nganh"] = cs["ma_hang"].map(dim["nganh"])
    cs["du_bao_ngay"] = cs["ma_hang"].map(lambda m: f7.loc[m].tolist() if m in f7.index else [0] * 7)
    cs["ban_8_tuan"] = cs["ma_hang"].map(lambda m: w.loc[m].round(1).tolist() if m in w.index else [0] * 8)
    keep = ["ma_hang", "ten", "nganh", "nhom3", "abc", "xyz", "hang_tuoi", "gia_ban", "gia_von", "du_bao_7_ngay", "d", "sigma_ngay",
            "muc_phuc_vu", "SS", "ROP", "EOQ", "Min", "Max", "chu_ky_dat_ngay", "du_bao_ngay", "ban_8_tuan"]
    p["san_pham"] = recs(cs[keep], 3)
    p["tuan_8"] = [pd.Timestamp(t).strftime("%d/%m") for t in tuan_cuoi]
    p["canh_bao"] = recs(pd.read_csv(OUT / "canh_bao.csv", dtype={"ma_hang": str}).fillna(""))
    p["bc_ngay"] = bao_cao_ngay(hd, nk, sku_all=pd.read_parquet(STG / "mart_ngay_ma_hang.parquet"), dim=dim)
    p["anh"] = anh_minh_hoa()
    f_vl = OUT / "facts_vong_lap.json"
    if lich_su is None and f_vl.exists():   # lịch sử vòng lặp đã ghi nhận (kiểm định + các lần nạp dữ liệu thật)
        lich_su = json.loads(f_vl.read_text(encoding="utf-8")).get("lich_su")
    if lich_su is None:                     # khởi tạo lịch sử vòng lặp từ 12 mốc kiểm định trượt
        import vong_lap as VL
        bt_mh = pd.read_parquet(STG / "backtest_ma_hang.parquet")
        lich_su = VL.lich_su_tu_kiem_dinh(bt_mh, ff["ma_hang"]["mo_hinh_chon"])
    p["lich_su"] = lich_su
    p["meta"]["ngay_chay"] = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
    out = Path(out) if out else ROOT / "app" / "data" / "payload.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(p, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("payload", out, f"{out.stat().st_size/1e6:.2f} MB", "| sản phẩm:", len(p["san_pham"]))
    if standalone:   # bản độc lập: mở trực tiếp bằng trình duyệt, không cần Streamlit
        html = (ROOT / "app" / "daiphuc.html").read_text(encoding="utf-8")
        js = json.dumps(p, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        (ROOT / "app" / "DaiPhuc_web.html").write_text(html.replace("__PAYLOAD__", js), encoding="utf-8")
        print("bản độc lập: app/DaiPhuc_web.html")
    return out


if __name__ == "__main__":
    main()
