"""Nạp file KiotViet mới → tự đánh giá dự báo cũ → học lại mô hình → xuất payload mới cho trang web.

Dùng:  python src/hoc_lai.py <file.xlsx> <thu_muc_lam_viec> [--payload-cu app/data/payload.json] [--nhanh]
Chạy trong tiến trình riêng để mỗi lần nạp có thư mục làm việc riêng (không đè dữ liệu mẫu, không lẫn giữa người dùng).
File Excel gốc bị xoá ngay sau bước nạp (có tên nhân viên).
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("xlsx"); ap.add_argument("work"); ap.add_argument("--payload-cu", default=None)
ap.add_argument("--nhanh", action="store_true"); ap.add_argument("--giu-file", action="store_true")
ap.add_argument("--luon-hoc-lai", action="store_true")
args = ap.parse_args()
os.environ["DAIPHUC_XLSX"] = str(Path(args.xlsx).resolve())
os.environ["DAIPHUC_WORK"] = str(Path(args.work).resolve())
if args.nhanh:
    os.environ["DAIPHUC_NHANH"] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "app"))

import pandas as pd  # noqa: E402

import config as C  # noqa: E402
import vong_lap as VL  # noqa: E402

T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:5.0f}s] {msg}", flush=True)


def buoc(ten, mod):
    log(f"▶ {ten}")
    __import__(mod).main()


def main():
    cu = json.loads(Path(args.payload_cu).read_text(encoding="utf-8")) if args.payload_cu and Path(args.payload_cu).exists() else None
    import builtins
    _print = builtins.print
    builtins.print = lambda *a, **k: None          # tắt bảng in dài của từng bước, chỉ giữ nhật ký tiến độ
    try:
        buoc("B01 – Nạp file, ẩn danh nhân viên", "b01_ingest")
        if not args.giu_file:
            Path(args.xlsx).unlink(missing_ok=True)
        buoc("B02 – Làm sạch, tách kênh, đối soát", "b02_clean")
        buoc("B03 – Bảng mart, lịch lễ", "b03_marts")
    finally:
        builtins.print = _print
    sku = pd.read_parquet(C.DIR_STG / "mart_ngay_ma_hang.parquet")
    den_moi = sku["ngay"].max()
    # ---- vòng lặp tự đánh giá ----
    rec, qd = None, {"hoc_lai": True, "ly_do": ["lần chạy đầu tiên"], "trang_thai": "Chưa có dự báo cũ để đối chiếu."}
    if cu:
        rec = VL.doi_chieu(VL.snapshot(cu), sku)
        den_cu = pd.Timestamp(cu["meta"]["den"])
        ref = next((r["WAPE_tuan"] for r in cu["diem_ma_hang"] if r["giai_doan"] == "cham" and r["ten"] == cu["meta"]["mo_hinh_ma_hang"]), None)
        qd = VL.quyet_dinh(rec, ref, int((den_moi - den_cu).days))
        if den_moi < den_cu:
            qd["trang_thai"] = (f"File vừa nạp chỉ có dữ liệu tới {den_moi:%d/%m/%Y}, cũ hơn dữ liệu đang dùng ({den_cu:%d/%m/%Y}). "
                                "Hãy xuất lại file KiotViet đầy đủ tới ngày mới nhất.")
        if rec:
            log(f"Đối chiếu dự báo cũ ({rec['tu']} → {rec['den']}, {rec['so_ngay']} ngày, {rec['so_ma']} mã): "
                f"WAPE tuần {rec['WAPE_tuan']:.1%}, độ lệch {rec['Bias']:+.1%}")
        log(f"Trạng thái: {qd['trang_thai']}")
    if not (qd["hoc_lai"] or args.luon_hoc_lai):
        log("Không cần học lại (chưa có đủ dữ liệu mới). Giữ nguyên mô hình và dự báo cũ, chỉ ghi kết quả đối chiếu.")
        if rec:
            cu["lich_su"] = cu.get("lich_su", []) + [VL.ban_ghi(rec, qd, str(den_moi.date()))]
        out = Path(args.work) / "payload.json"
        out.write_text(json.dumps(cu, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        ket_qua = {"hoc_lai": False, "danh_gia": rec, "quyet_dinh": qd, "payload": str(out)}
        (Path(args.work) / "ket_qua.json").write_text(json.dumps(ket_qua, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    log("Học lại vì: " + "; ".join(qd["ly_do"] or ["người dùng yêu cầu"]))
    builtins.print = lambda *a, **k: None
    try:
        buoc("B04 – Phân tích kinh doanh", "b04_eda")
        buoc("B05 – Kiểm định trượt 12 mô hình (bước lâu nhất)", "b05_forecast")
        buoc("B06 – Dự báo 7 ngày, chính sách tồn kho, cảnh báo", "b06_inventory")
    finally:
        builtins.print = _print
    import build_payload as BP
    if cu:
        lich_su = cu.get("lich_su", []) + [VL.ban_ghi(rec, qd, str(den_moi.date()))]
    else:   # lần chạy đầu: khởi tạo lịch sử từ 12 mốc kiểm định trượt vừa chạy
        ff = json.loads((C.DIR_OUT / "facts_forecast.json").read_text(encoding="utf-8"))
        lich_su = VL.lich_su_tu_kiem_dinh(pd.read_parquet(C.DIR_STG / "backtest_ma_hang.parquet"), ff["ma_hang"]["mo_hinh_chon"])
    out = BP.main(out=Path(args.work) / "payload.json", lich_su=lich_su, standalone=False)
    ket_qua = {"hoc_lai": True, "danh_gia": rec, "quyet_dinh": qd, "payload": str(out)}
    (Path(args.work) / "ket_qua.json").write_text(json.dumps(ket_qua, ensure_ascii=False, indent=1), encoding="utf-8")
    log("✔ Xong. Dự báo mới cho " + " → ".join(json.loads(Path(out).read_text(encoding='utf-8'))["ngay_du_bao"][::6]))


if __name__ == "__main__":
    main()
