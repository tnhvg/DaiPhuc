"""B07 – Sinh báo cáo Word tự động từ các bảng, hình và facts_*.json."""
import json

import config as C
import report_front as RF
from b05_forecast import TEN_MH
from docx_helpers import Report
from report_body import chuong3, chuong4, chuong5, chuong6, ket_luan, phu_luc, tai_lieu


def load(name):
    return json.loads((C.DIR_OUT / name).read_text(encoding="utf-8"))


def main():
    fe, ff, fi, fs = load("facts_eda.json"), load("facts_forecast.json"), load("facts_inventory.json"), load("facts_shap.json")
    RF.TEN_MAP.update(TEN_MH)
    rep = Report()
    RF.bia(rep)
    rep.page_break(); RF.bia(rep, phu=True)
    RF.tom_tat(rep, fe, ff, fi)
    RF.cam_doan_cam_on(rep)
    RF.danh_muc(rep)
    RF.mo_dau(rep, fe)
    RF.chuong1(rep, fe)
    RF.chuong2(rep)
    chuong3(rep, fe)
    chuong4(rep, fe)
    chuong5(rep, fe, ff, fi, fs)
    chuong6(rep, fe, ff, fi)
    ket_luan(rep, fe, ff, fi)
    tai_lieu(rep)
    phu_luc(rep)
    rep.fill_list("DS_BANG", [b for b in rep.ds_bang if not b.startswith("Bảng PL")] + [b for b in rep.ds_bang if b.startswith("Bảng PL")])
    rep.fill_list("DS_HINH", rep.ds_hinh)
    out = C.ROOT / "reports" / "Bao_cao_DaiPhuc.docx"
    rep.save(out)
    print("Đã lưu", out, "| bảng:", len(rep.ds_bang), "| hình:", len(rep.ds_hinh))


if __name__ == "__main__":
    main()
