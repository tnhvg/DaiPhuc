"""B07 – Sinh báo cáo Word trên file mẫu trình bày (bìa, cam đoan, cảm ơn, mục lục, xác nhận, nhận xét).

Giữ nguyên từ file cũ: 2 trang bìa (logo, tên đề tài, bảng ký), lời cam đoan, lời cảm ơn, mục lục (trường TOC),
trang "Xác nhận của đơn vị thực tập" (ảnh scan) và hai trang nhận xét. Thay: tóm tắt, danh mục bảng/hình,
bảng chữ viết tắt và toàn bộ nội dung từ "MỞ ĐẦU" đến hết phụ lục.
"""
import json

import config as C
import report_front as RF
from b05_forecast import TEN_MH
from docx_template import TemplateReport
from report_body import chuong3, chuong4, chuong5, chuong6, ket_luan, phu_luc, tai_lieu

KHUON = C.ROOT.parent / "[KHDL] - [231124029131] - [49K29.1] - [NGUYỄN THỊ MỸ THANH].docx"

VIET_TAT = [
    ("ABC–XYZ", "ABC – XYZ analysis", "Phân loại hàng theo giá trị doanh thu (ABC) và độ biến động nhu cầu (XYZ)"),
    ("ADI", "Average Demand Interval", "Khoảng cách trung bình giữa hai ngày có nhu cầu"),
    ("AOV", "Average Order Value", "Giá trị trung bình mỗi hoá đơn"),
    ("CV²", "Squared Coefficient of Variation", "Bình phương hệ số biến thiên của các lần có nhu cầu"),
    ("DM", "Diebold–Mariano test", "Kiểm định so sánh độ chính xác của hai dự báo trên chuỗi thời gian"),
    ("EOQ", "Economic Order Quantity", "Lượng đặt hàng kinh tế"),
    ("LightGBM", "Light Gradient Boosting Machine", "Thuật toán cây quyết định tăng cường theo gradient"),
    ("MA7, MA28", "Moving Average", "Trung bình trượt 7 ngày, 28 ngày"),
    ("MAE", "Mean Absolute Error", "Sai số tuyệt đối trung bình"),
    ("MASE", "Mean Absolute Scaled Error", "Sai số tuyệt đối trung bình đã chuẩn hoá theo phương pháp Naive"),
    ("POS", "Point of Sale", "Phần mềm bán hàng tại quầy"),
    ("RMSE", "Root Mean Squared Error", "Căn bậc hai sai số bình phương trung bình"),
    ("ROP", "Reorder Point", "Điểm đặt hàng lại"),
    ("SBA", "Syntetos–Boylan Approximation", "Phương pháp Croston đã hiệu chỉnh độ lệch"),
    ("SES", "Simple Exponential Smoothing", "San bằng mũ đơn"),
    ("SHAP", "SHapley Additive exPlanations", "Phương pháp giải thích đóng góp của từng biến vào dự báo"),
    ("SS", "Safety Stock", "Tồn kho an toàn"),
    ("sMAPE", "Symmetric Mean Absolute Percentage Error", "Sai số phần trăm tuyệt đối đối xứng"),
    ("TSB", "Teunter–Syntetos–Babai", "Phương pháp dự báo nhu cầu gián đoạn có làm trơn xác suất có nhu cầu"),
    ("WAPE", "Weighted Absolute Percentage Error", "Tổng sai số tuyệt đối chia tổng số bán thực tế"),
]


def load(name):
    return json.loads((C.DIR_OUT / name).read_text(encoding="utf-8"))


def main():
    fe, ff, fi, fs = load("facts_eda.json"), load("facts_forecast.json"), load("facts_inventory.json"), load("facts_shap.json")
    RF.TEN_MAP.update(TEN_MH)
    rep = TemplateReport(KHUON)

    # 1) Tóm tắt: thay nội dung giữa "TÓM TẮT" và "LỜI CAM ĐOAN"
    rep.clear_between(rep.find_h1("TÓM TẮT"), rep.find_h1("LỜI CAM ĐOAN"))
    rep.set_anchor(rep.find_h1("LỜI CAM ĐOAN"))
    RF.tom_tat(rep, fe, ff, fi)
    # 2) Lời cam đoan: bỏ chi tiết Chronos (không còn dùng trong báo cáo này)
    rep.replace_text("kể cả mô hình Chronos, ", "")
    rep.replace_text("Toàn bộ quy trình, kể cả mô hình Chronos, được", "Toàn bộ quy trình được")
    rep.replace_text("(Claude Code) để hỗ trợ lập trình, rà soát số liệu.",
                     "(Claude Code) để hỗ trợ lập trình, xây dựng ứng dụng web và soạn thảo; phạm vi sử dụng được khai báo đầy đủ ở "
                     "Phụ lục 5 theo Quy chế sử dụng AI của Khoa Thương mại điện tử.")
    # 3) Nội dung chính: thay toàn bộ từ "MỞ ĐẦU" tới trước "XÁC NHẬN CỦA ĐƠN VỊ THỰC TẬP"
    xn = rep.find_h1("XÁC NHẬN CỦA ĐƠN VỊ THỰC TẬP")
    md = rep.find_h1("MỞ ĐẦU")
    rep.clear_between(md, xn, include_start=True)
    rep.set_anchor(xn)
    RF.mo_dau(rep, fe)
    RF.chuong1(rep)
    chuong3(rep, fe)
    chuong4(rep, fe)
    chuong5(rep, fe, ff, fi, fs)
    chuong6(rep, fe, ff, fi)
    ket_luan(rep, fe, ff, fi)
    tai_lieu(rep)
    phu_luc(rep)
    # 4) Danh mục bảng, hình, chữ viết tắt
    rep.fill_list("DANH MỤC CÁC BẢNG BIỂU", "DANH MỤC CÁC HÌNH VẼ", rep.ds_bang)
    rep.fill_list("DANH MỤC CÁC HÌNH VẼ", "DANH MỤC CÁC KÝ HIỆU", rep.ds_hinh)
    rep.fill_abbrev(VIET_TAT)
    for h in ("DANH MỤC CÁC BẢNG BIỂU", "DANH MỤC CÁC HÌNH VẼ", "DANH MỤC CÁC KÝ HIỆU"):
        rep.ensure_page_break(h)
    out = C.ROOT / "reports" / "Bao_cao_DaiPhuc.docx"
    try:
        rep.save(out)
    except PermissionError:   # file đang mở trong Word -> lưu bản mới bên cạnh, không đụng file đang mở
        out = out.with_name("Bao_cao_DaiPhuc_ban_moi.docx")
        rep.save(out)
        print("Bao_cao_DaiPhuc.docx đang mở trong Word -> đã lưu sang", out.name)
    print("Đã lưu", out, "| bảng:", len(rep.ds_bang), "| hình:", len(rep.ds_hinh))


if __name__ == "__main__":
    main()
