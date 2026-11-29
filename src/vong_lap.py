"""Vòng lặp tự đánh giá và học lại (lưu "snapshot" dự báo rồi đối chiếu với thực tế).

Mỗi lần chạy, dự báo 7 ngày tới của từng mã A, B được lưu trong payload (snapshot). Khi nạp dữ liệu mới:
  1) đối chiếu snapshot với số bán thực tế của đúng những ngày đó → WAPE ngày, WAPE tuần, độ lệch;
  2) so với mức sai số tham chiếu của lần kiểm định gần nhất để phát hiện "trôi" (drift);
  3) quyết định học lại khi có ≥ 7 ngày dữ liệu mới, hoặc sai số vượt 1,2 lần mức tham chiếu, hoặc |độ lệch| > 15%.
"""
from datetime import datetime

import numpy as np
import pandas as pd

NGUONG_TROI = 1.2
NGUONG_LECH = 0.15
SO_NGAY_DOI_CHIEU_TOI_THIEU = 5  # số ngày mở cửa tối thiểu để đánh giá trôi / lệch


def snapshot(payload: dict) -> pd.DataFrame:
    ngay = pd.to_datetime(payload["ngay_du_bao"])
    rows = [(sp["ma_hang"], sp["abc"], d, v) for sp in payload["san_pham"] for d, v in zip(ngay, sp["du_bao_ngay"])]
    return pd.DataFrame(rows, columns=["ma_hang", "abc", "ngay", "du_bao"])


def doi_chieu(snap: pd.DataFrame, sku_mart: pd.DataFrame) -> dict | None:
    """sku_mart: lưới ngày × mã hàng (cột ngay, ma_hang, sl, mo_cua) của dữ liệu MỚI."""
    m = snap.merge(sku_mart[["ngay", "ma_hang", "sl", "mo_cua"]], on=["ngay", "ma_hang"], how="inner")
    m = m[m["mo_cua"].fillna(False).astype(bool)]
    if m.empty:
        return None
    m["sl"] = m["sl"].fillna(0)
    w = m.groupby("ma_hang").agg(y=("sl", "sum"), f=("du_bao", "sum"), abc=("abc", "first"))
    e = (m["du_bao"] - m["sl"])
    rec = {"tu": str(m["ngay"].min().date()), "den": str(m["ngay"].max().date()), "so_ngay": int(m["ngay"].nunique()),
           "so_ma": int(w.shape[0]), "thuc_te": float(m["sl"].sum()), "du_bao": float(m["du_bao"].sum()),
           "WAPE_ngay": float(e.abs().sum() / max(m["sl"].sum(), 1e-9)),
           "WAPE_tuan": float((w.f - w.y).abs().sum() / max(w.y.sum(), 1e-9)),
           "Bias": float((m["du_bao"].sum() - m["sl"].sum()) / max(m["sl"].sum(), 1e-9))}
    for k, g in w.groupby("abc"):
        rec[f"WAPE_tuan_{k}"] = float((g.f - g.y).abs().sum() / max(g.y.sum(), 1e-9))
    return rec


def quyet_dinh(rec: dict | None, wape_tham_chieu: float | None, so_ngay_moi: int) -> dict:
    ly_do = []
    if so_ngay_moi >= 7:
        ly_do.append(f"có {so_ngay_moi} ngày dữ liệu mới")
    du_ngay = bool(rec) and rec["so_ngay"] >= SO_NGAY_DOI_CHIEU_TOI_THIEU
    if du_ngay and wape_tham_chieu and rec["WAPE_tuan"] > NGUONG_TROI * wape_tham_chieu:
        ly_do.append(f"sai số tuần {rec['WAPE_tuan']:.1%} vượt {NGUONG_TROI:g} lần mức tham chiếu {wape_tham_chieu:.1%}".replace(".", ","))
    if du_ngay and abs(rec["Bias"]) > NGUONG_LECH:
        ly_do.append(f"độ lệch {rec['Bias']:+.1%} vượt ±{NGUONG_LECH:.0%}".replace(".", ","))
    if rec is None:
        trang_thai = "Chưa có ngày nào trùng với dự báo lần trước để đối chiếu."
    elif not du_ngay:
        trang_thai = f"Mới có {rec['so_ngay']} ngày thực tế để đối chiếu – cần ít nhất {SO_NGAY_DOI_CHIEU_TOI_THIEU} ngày mở cửa."
    elif wape_tham_chieu and rec["WAPE_tuan"] > NGUONG_TROI * wape_tham_chieu:
        trang_thai = "Cảnh báo: sai số tăng rõ so với lúc kiểm định – mô hình cần học lại."
    elif abs(rec["Bias"]) > NGUONG_LECH:
        trang_thai = "Cảnh báo: dự báo lệch có hệ thống so với thực tế – mô hình cần học lại."
    else:
        trang_thai = "Ổn định: sai số tuần và độ lệch nằm trong ngưỡng so với lúc kiểm định."
    return {"hoc_lai": bool(ly_do), "ly_do": ly_do, "trang_thai": trang_thai}


def lich_su_tu_kiem_dinh(bt: pd.DataFrame, model: str) -> list[dict]:
    """Khởi tạo lịch sử: mỗi mốc của kiểm định trượt đóng vai trò một lần chạy hằng tuần (minh hoạ vòng lặp)."""
    out = []
    for goc, g in bt.dropna(subset=["y"]).groupby("goc"):
        w = g.groupby("id").agg(y=("y", "sum"), f=(model, "sum"))
        out.append({"lan_chay": str(pd.Timestamp(goc).date()), "nguon": "Kiểm định trượt (minh hoạ)",
                    "tu": str((pd.Timestamp(goc) + pd.Timedelta(days=1)).date()), "den": str((pd.Timestamp(goc) + pd.Timedelta(days=7)).date()),
                    "so_ngay": int(g["ngay"].nunique()), "so_ma": int(w.shape[0]),
                    "WAPE_ngay": float((g[model].clip(lower=0) - g["y"]).abs().sum() / max(g["y"].sum(), 1e-9)),
                    "WAPE_tuan": float((w.f - w.y).abs().sum() / max(w.y.sum(), 1e-9)),
                    "Bias": float((g[model].sum() - g["y"].sum()) / max(g["y"].sum(), 1e-9)), "hoc_lai": True})
    return out


def ban_ghi(rec: dict | None, qd: dict, data_den: str) -> dict:
    r = dict(rec or {})
    r.update({"lan_chay": datetime.now().strftime("%Y-%m-%d %H:%M"), "nguon": "Dự báo thật (nạp dữ liệu mới)",
              "du_lieu_den": data_den, "hoc_lai": qd["hoc_lai"], "ly_do": "; ".join(qd["ly_do"]), "trang_thai": qd["trang_thai"]})
    return r
