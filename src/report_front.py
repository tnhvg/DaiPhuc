"""Phần đầu báo cáo: bìa, tóm tắt, cam đoan, cảm ơn, danh mục, mở đầu, Chương 1, Chương 2."""
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Pt

import pandas as pd

from docx_helpers import pct, trieu, vn


def mark(rep, text):
    """Đoạn cần sinh viên kiểm tra/bổ sung – tô vàng để dễ thấy."""
    p = rep.doc.add_paragraph()
    r = p.add_run(text); r.font.highlight_color = WD_COLOR_INDEX.YELLOW; r.italic = True
    return p


def bia(rep, phu=False):
    for t in ["ĐẠI HỌC ĐÀ NẴNG", "TRƯỜNG ĐẠI HỌC KINH TẾ", "KHOA THƯƠNG MẠI ĐIỆN TỬ"]:
        rep.center(t, 14, bold=True, space_after=0)
    rep.center("..........oOo..........", 12, space_after=60)
    rep.center("BÁO CÁO THỰC TẬP TỐT NGHIỆP", 20, bold=True, space_after=24)
    rep.center("Đề tài:", 14, italic=True, space_after=6)
    rep.center("PHÂN TÍCH BÁN HÀNG, DỰ BÁO NHU CẦU VÀ TỐI ƯU TỒN KHO CHO CỬA HÀNG BÁN LẺ BHS ĐẠI PHÚC "
               "DỰA TRÊN DỮ LIỆU GIAO DỊCH KIOTVIET", 16, bold=True, space_after=60)
    if not phu:
        for k, v in [("Học phần", "Báo cáo thực tập tốt nghiệp"), ("Lớp", "49K29.1"), ("Chuyên ngành", "Khoa học dữ liệu và Phân tích kinh doanh"),
                     ("Giảng viên hướng dẫn", "ThS. Trần Văn Lộc"), ("Sinh viên thực hiện", "Nguyễn Thị Mỹ Thanh"), ("Mã số sinh viên", "231124029131")]:
            p = rep.doc.add_paragraph(); p.paragraph_format.left_indent = __import__("docx.shared", fromlist=["Cm"]).Cm(3)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(f"{k}:\t"); r.bold = True; p.add_run(v)
    rep.center("Đà Nẵng, tháng 12 năm 2026", 13, italic=True, space_after=0).paragraph_format.space_before = Pt(60)


def tom_tat(rep, fe, ff, fi):
    t = fe["tong_quan"]; k = fe["kenh"]; b = fe["bien"]; tg = fe["tang_gia_von"]
    n3 = ff["nhom3"]; ch = n3["mo_hinh_chon"]
    d = {r["mo_hinh"]: r for r in n3["diem"] if r["giai_doan"] == "cham"}
    sim = {r["chinh_sach"]: r for r in fi["sim"]}
    s0 = sim["Cách nhẩm (TB 28 ngày)"]; s3 = sim["Đề xuất: SS cho hàng thường, phân vị cho hàng tươi"]; s2 = sim["Mô hình + tồn kho an toàn (Z·σ·√7)"]
    rep.h1("TÓM TẮT", new_page=True, number=False)
    rep.p(f"Đề tài được thực hiện trong thời gian thực tập tại Công ty Cổ phần Giải pháp Công nghệ Hasu, trên dữ liệu bán hàng của cửa hàng "
          f"tạp hoá BHS Đại Phúc – một khách hàng của công ty. Bộ dữ liệu gồm {vn(t['so_dong'])} dòng hàng, {vn(t['so_hoa_don'])} hoá đơn và "
          f"{vn(t['so_ma_hang'])} mã hàng, xuất từ KiotViet trong hơn 12 tháng (15/07/2025 – 02/08/2026). Dữ liệu được tổ chức thành quy trình "
          f"bảy bước có đánh số (B01–B07) theo kiến trúc raw – staging – mart; 14 nhóm vấn đề chất lượng dữ liệu được gắn cờ và xử lý, doanh thu "
          f"tính lại khớp với KiotViet tới từng hoá đơn (100% hoá đơn lệch không quá 1 đồng, mỗi tháng lệch dưới 20 đồng).")
    rep.p(f"Về kinh doanh, doanh thu thuần đạt {trieu(t['doanh_thu'] / 1e3, 2)} tỷ đồng với biên lợi nhuận gộp {pct(t['bien_ln'])}. "
          f"Đơn lớn chỉ chiếm {pct(k['DON_LON']['ty_trong_hd'])} số hoá đơn nhưng đóng góp {pct(k['DON_LON']['ty_trong_dt'])} doanh thu, với biên "
          f"thấp hơn bán lẻ ({pct(k['DON_LON']['bien_ln'])} so với {pct(k['BAN_LE']['bien_ln'])}). So với cùng kỳ năm trước, lượng khách bán lẻ "
          f"giảm {pct(-fe['cung_ky']['Hoá đơn bán lẻ / ngày'])} nhưng giá trị mỗi hoá đơn tăng {pct(fe['cung_ky']['Giá trị mỗi hoá đơn bán lẻ (nghìn đ)'])}. "
          f"Phát hiện có giá trị nhất là {vn(tg['bang']['1,5–3,0 (nghi sai giá vốn)']['so_dong'])} dòng có giá vốn cao gấp 1,5–3 lần giá bán, tạo ra "
          f"khoản lỗ {trieu(-tg['lo_nghi_sai'])} triệu đồng; nếu đây là sai sót nhập giá vốn thì biên thực của cửa hàng là {pct(tg['bien_neu_bo_nghi'])} "
          f"chứ không phải {pct(t['bien_ln'])}. Phân tích ABC–XYZ cho thấy {vn(fe['abc']['a']['A']['so_ma'])} mã nhóm A tạo 80% doanh thu nhưng gần như "
          f"toàn bộ thuộc nhóm Z (biến động mạnh), nên cần dự báo ở cấp nhóm hàng và chính sách tồn kho có dự phòng.")
    rep.p(f"Về dự báo, đề tài so sánh 12 mô hình (cơ sở, làm trơn hàm mũ, Croston/SBA/TSB cho nhu cầu gián đoạn, LightGBM toàn cục và tổ hợp) "
          f"bằng kiểm định trượt 12 tuần, tách 4 tuần chọn mô hình và 8 tuần chấm điểm. Mô hình được chọn ở cấp nhóm hàng cấp 3 là "
          f"{TEN(ch)}, đạt WAPE theo tuần {pct(d[ch]['WAPE_tuan'])} trên 8 tuần chấm điểm, tốt hơn cách nhẩm theo trung bình 28 ngày "
          f"({pct(d['MA28']['WAPE_tuan'])}). Dự báo được chuyển thành chính sách tồn kho cho {vn(fi['so_ma'])} mã nhóm A, B "
          f"(tồn kho an toàn, điểm đặt hàng, EOQ, Min/Max theo mức phục vụ 98/95/90%). Trong mô phỏng 8 tuần có chuyển tồn, chính sách kết hợp "
          f"(tồn kho an toàn cho hàng thường, phân vị newsvendor cho hàng tươi) nâng tỷ lệ đáp ứng nhu cầu từ {pct(s0['fill_rate'])} lên {pct(s3['fill_rate'])} và giảm lợi nhuận bị mất do thiếu hàng "
          f"từ {vn(s0['ln_mat_trieu'],1)} xuống {vn(s3['ln_mat_trieu'],1)} triệu đồng, đổi lại tồn kho bình quân tăng. Toàn bộ kết quả được đóng gói "
          f"thành bảng cảnh báo và ứng dụng Streamlit để cửa hàng dùng hằng tuần.")
    rep.p("**Từ khoá:** dự báo nhu cầu bán lẻ, nhu cầu gián đoạn, LightGBM, ABC–XYZ, tồn kho an toàn, newsvendor, KiotViet.", indent=False)


TEN_MAP = {}


def TEN(m):
    return TEN_MAP.get(m, m)


def cam_doan_cam_on(rep):
    rep.h1("LỜI CAM ĐOAN", number=False)
    rep.p("Em xin cam đoan đề tài “Phân tích bán hàng, dự báo nhu cầu và tối ưu tồn kho cho cửa hàng bán lẻ BHS Đại Phúc dựa trên dữ liệu "
          "giao dịch KiotViet” do chính em thực hiện trong thời gian thực tập tại Công ty Cổ phần Giải pháp Công nghệ Hasu, dưới sự hướng dẫn "
          "của ThS. Trần Văn Lộc. Dữ liệu do cửa hàng BHS Đại Phúc cung cấp và đồng ý cho sử dụng; thông tin cá nhân của nhân viên đã được ẩn danh. "
          "Các số liệu, bảng và hình trong báo cáo được sinh tự động từ mã nguồn nộp kèm (kho mã DaiPhuc) và có thể tái lập.")
    rep.p("Trong quá trình thực hiện, em có sử dụng công cụ trí tuệ nhân tạo (Claude Code) để hỗ trợ lập trình và rà soát số liệu theo đúng "
          "quy chế sử dụng AI của Khoa. Em đã tự chạy lại toàn bộ quy trình trên dữ liệu gốc, kiểm tra từng kết quả và chịu hoàn toàn trách "
          "nhiệm về nội dung báo cáo. Các tài liệu tham khảo được trích dẫn theo chuẩn APA.")
    rep.p("Đà Nẵng, ngày ... tháng 12 năm 2026", align="right", indent=False)
    rep.p("**Người cam đoan**", align="right", indent=False)
    rep.p("Nguyễn Thị Mỹ Thanh", align="right", indent=False)
    rep.h1("LỜI CẢM ƠN", number=False)
    rep.p("Trong quá trình thực tập và hoàn thành báo cáo, em đã nhận được nhiều sự giúp đỡ từ nhà trường, thầy cô và đơn vị thực tập.")
    rep.p("Em xin chân thành cảm ơn quý thầy cô Khoa Thương mại điện tử, Trường Đại học Kinh tế – Đại học Đà Nẵng đã trang bị cho em nền tảng "
          "về dữ liệu, học máy và phân tích kinh doanh. Em đặc biệt cảm ơn ThS. Trần Văn Lộc đã tận tình hướng dẫn, góp ý thẳng thắn để báo cáo "
          "được làm lại chặt chẽ và đầy đủ hơn.")
    rep.p("Em xin cảm ơn Ban Giám đốc Công ty Cổ phần Giải pháp Công nghệ Hasu, đặc biệt là anh Nguyễn Anh Đức – Giám đốc công ty, đã tiếp nhận "
          "em thực tập và tạo điều kiện làm việc trên dữ liệu thật; cảm ơn chủ cửa hàng BHS Đại Phúc đã tin tưởng cung cấp dữ liệu bán hàng.")
    mark(rep, "[Kiểm tra lại: thời gian thực tập trong báo cáo phải trùng với giấy xác nhận có dấu của công ty.]")
    rep.p("Do thời gian và kiến thức còn hạn chế, báo cáo khó tránh khỏi thiếu sót. Em rất mong nhận được góp ý của quý thầy cô.")
    rep.p("Em xin chân thành cảm ơn!", align="right", indent=False)


def danh_muc(rep):
    rep.h1("MỤC LỤC", number=False); rep.toc()
    rep.h1("DANH MỤC CÁC BẢNG BIỂU", number=False); rep.placeholder("DS_BANG")
    rep.h1("DANH MỤC CÁC HÌNH VẼ, ĐỒ THỊ", number=False); rep.placeholder("DS_HINH")
    rep.h1("DANH MỤC CÁC KÝ HIỆU, CHỮ VIẾT TẮT", number=False)
    ab = [("ABC–XYZ", "Phân loại hàng theo giá trị (ABC) và độ biến động nhu cầu (XYZ)"), ("ADI", "Average Demand Interval – khoảng cách TB giữa hai lần có nhu cầu"),
          ("AOV", "Average Order Value – giá trị trung bình mỗi hoá đơn"), ("CV²", "Bình phương hệ số biến thiên"),
          ("DM", "Kiểm định Diebold–Mariano"), ("EOQ", "Economic Order Quantity – lượng đặt hàng kinh tế"),
          ("ETL", "Extract – Transform – Load"), ("LightGBM", "Light Gradient Boosting Machine"), ("MA7, MA28", "Trung bình trượt 7, 28 ngày"),
          ("MAE", "Mean Absolute Error"), ("MASE", "Mean Absolute Scaled Error"), ("POS", "Point of Sale – phần mềm bán hàng"),
          ("RMSE", "Root Mean Squared Error"), ("ROP", "Reorder Point – điểm đặt hàng lại"), ("SBA", "Syntetos–Boylan Approximation"),
          ("SES", "Simple Exponential Smoothing – san bằng mũ đơn"), ("SHAP", "SHapley Additive exPlanations"), ("SKU", "Stock Keeping Unit – mã hàng"),
          ("SS", "Safety Stock – tồn kho an toàn"), ("sMAPE", "Symmetric Mean Absolute Percentage Error"), ("TSB", "Teunter–Syntetos–Babai"),
          ("WAPE", "Weighted Absolute Percentage Error"), ("WAPE_tuan", "WAPE tính trên tổng 7 ngày của mỗi chuỗi – mỗi mốc")]
    rep.table(pd.DataFrame(ab, columns=["Ký hiệu", "Ý nghĩa"]), "Các ký hiệu, chữ viết tắt", source=False, align_num=False)
    rep.n_bang = 0; rep.ds_bang.pop()


def mo_dau(rep, fe):
    t = fe["tong_quan"]
    rep.h1("MỞ ĐẦU", number=False)
    rep.h2("1. Tính cấp thiết của đề tài")
    rep.p("Cửa hàng tạp hoá và siêu thị mini vẫn là kênh mua sắm thường xuyên nhất của hộ gia đình Việt Nam. Phần lớn các cửa hàng này đã dùng "
          "phần mềm bán hàng (POS) như KiotViet, nên mỗi ngày phát sinh hàng trăm dòng giao dịch có đủ thời gian, mã hàng, giá bán và giá vốn. "
          "Tuy vậy, dữ liệu thường chỉ được mở ra để xem doanh thu cuối ngày; còn câu hỏi quan trọng nhất – nhập mặt hàng nào, nhập bao nhiêu, "
          "giữ tồn bao nhiêu là đủ – vẫn được trả lời bằng kinh nghiệm của chủ cửa hàng.")
    rep.p("Nhập hàng theo cảm tính gây ra hai loại thiệt hại trái chiều: thiếu hàng làm mất doanh thu và mất khách; thừa hàng làm chôn vốn, "
          "tăng chi phí lưu kho và gây hư hỏng với hàng có hạn dùng ngắn. Fildes, Ma và Kolassa (2022) chỉ ra rằng dự báo nhu cầu là đầu vào "
          "của hầu hết quyết định vận hành bán lẻ, nhưng phần lớn nghiên cứu hướng tới chuỗi siêu thị lớn có dữ liệu nhiều năm. Với một cửa hàng "
          "độc lập, dữ liệu ngắn, thưa và lẫn nhiều loại giao dịch không phải nhu cầu bán lẻ (đơn sỉ, hàng trả, hàng tặng), nên không thể áp "
          "dụng nguyên mẫu các giải pháp đó.")
    rep.p(f"Trong thời gian thực tập tại Công ty Cổ phần Giải pháp Công nghệ Hasu, em được giao phân tích dữ liệu của cửa hàng BHS Đại Phúc. "
          f"Bộ dữ liệu mới nhất gồm {vn(t['so_dong'])} dòng hàng trong {t['so_ngay_lich']} ngày, dài hơn 12 tháng nên lần đầu tiên cho phép so sánh "
          f"cùng kỳ và quan sát trọn một chu kỳ lễ Tết. Báo cáo trước của em được nhận xét là còn đơn giản; vì vậy đề tài được làm lại từ đầu "
          f"với quy trình dữ liệu có kiểm soát, phân tích kinh doanh sâu hơn, bộ mô hình dự báo được kiểm định nghiêm ngặt và – điểm mới quan trọng "
          f"nhất – chuyển dự báo thành chính sách tồn kho cụ thể (tồn kho an toàn, điểm đặt hàng, lượng đặt hàng kinh tế, cảnh báo).")
    rep.h2("2. Mục tiêu nghiên cứu")
    rep.h3("2.1. Mục tiêu chung")
    rep.p("Xây dựng hệ thống phân tích bán hàng, dự báo nhu cầu ngắn hạn và đề xuất chính sách tồn kho cho cửa hàng BHS Đại Phúc, có thể chạy lại "
          "tự động mỗi khi có dữ liệu mới.")
    rep.h3("2.2. Mục tiêu cụ thể")
    rep.numbered(["Hệ thống hoá lý thuyết về dự báo nhu cầu bán lẻ, nhu cầu gián đoạn, đánh giá dự báo và quản trị tồn kho.",
                  "Xây dựng quy trình nạp – làm sạch – kiểm soát chất lượng dữ liệu KiotViet có đối soát và có thể tái lập.",
                  "Phân tích tình hình kinh doanh: xu hướng và cùng kỳ, kênh bán, giờ và thứ, ngành hàng và biên lợi nhuận, ABC–XYZ, lễ Tết, giỏ hàng, dấu hiệu hết hàng, mua sỉ.",
                  "So sánh 12 mô hình dự báo ở hai cấp (nhóm hàng cấp 3 và mã hàng) bằng kiểm định trượt và kiểm định thống kê.",
                  "Chuyển dự báo thành chính sách tồn kho (SS, ROP, EOQ, Min/Max, phân vị newsvendor), mô phỏng hiệu quả và xây dựng bảng cảnh báo.",
                  "Đóng gói kết quả thành kho mã nguồn và ứng dụng web để cửa hàng sử dụng."])
    rep.h3("2.3. Câu hỏi nghiên cứu")
    rep.numbered(["Dữ liệu KiotViet của cửa hàng có những vấn đề chất lượng nào và cần xử lý ra sao để phản ánh đúng nhu cầu bán lẻ?",
                  "Những yếu tố nào (kênh bán, thời điểm, ngành hàng, giá vốn, lễ Tết) quyết định doanh thu và lợi nhuận của cửa hàng?",
                  "Với dữ liệu thưa và hơn một năm lịch sử, mô hình nào dự báo tốt nhất ở cấp nhóm hàng và mã hàng, và tốt hơn cách nhẩm của chủ cửa hàng bao nhiêu?",
                  "Chính sách tồn kho dựa trên dự báo có giảm được thiếu hàng so với cách nhẩm hay không, và phải đánh đổi điều gì?"])
    rep.h2("3. Đối tượng và phạm vi nghiên cứu")
    rep.bullets(["**Đối tượng:** hành vi mua hàng, nhu cầu bán lẻ theo nhóm hàng và mã hàng; các phương pháp dự báo và chính sách tồn kho phù hợp với cửa hàng bán lẻ nhỏ.",
                 "**Không gian:** cửa hàng tạp hoá BHS Đại Phúc (một chi nhánh), khách hàng của Công ty Cổ phần Giải pháp Công nghệ Hasu.",
                 "**Thời gian dữ liệu:** 15/07/2025 – 02/08/2026 (384 ngày theo lịch, 370 ngày mở cửa).",
                 "**Nội dung:** dự báo số lượng bán lẻ theo ngày, chân trời 7 ngày, ở nhóm hàng cấp 3 và mã hàng nhóm A, B. Dữ liệu không có tồn kho, đơn nhập và thông tin khách hàng; vì vậy cảnh báo tồn kho được thiết kế để nhận số tồn do cửa hàng nhập vào."])
    rep.h2("4. Phương pháp nghiên cứu")
    rep.bullets(["**Nghiên cứu tài liệu:** giáo trình và bài báo về dự báo bán lẻ, nhu cầu gián đoạn, đánh giá dự báo, quản trị tồn kho, khai phá luật kết hợp.",
                 "**Kỹ thuật dữ liệu:** quy trình B01–B07 bằng Python (pandas, pyarrow), mỗi quy tắc làm sạch để lại cờ đánh dấu; đối soát với tổng tháng và tổng hoá đơn của KiotViet.",
                 "**Phân tích định lượng:** thống kê mô tả, phân rã doanh thu, Pareto/ABC–XYZ, ma trận doanh thu × biên, hệ số lễ có co về 1, FP-Growth, xác suất chuỗi ngày không bán, phân loại Syntetos–Boylan.",
                 "**Thực nghiệm mô hình:** 12 mô hình, kiểm định trượt 12 tuần, chọn mô hình có ràng buộc độ lệch, kiểm định Wilcoxon và Diebold–Mariano, giải thích bằng SHAP.",
                 "**Tối ưu tồn kho và mô phỏng:** công thức SS/ROP/EOQ theo mức phục vụ ABC, phân vị newsvendor, mô phỏng chính sách 8 tuần có chuyển tồn."])
    rep.h2("5. Ý nghĩa của đề tài")
    rep.p("Về khoa học, đề tài kiểm chứng trên dữ liệu thật của một cửa hàng Việt Nam các phương pháp dành cho nhu cầu gián đoạn, mô hình học máy "
          "toàn cục và cách nối dự báo với quyết định tồn kho; đồng thời trình bày quy trình đánh giá tránh rò rỉ dữ liệu và thiên lệch chọn mô hình. "
          "Về thực tiễn, cửa hàng nhận được danh sách việc cần làm ngay (rà giá vốn, mã đang lỗ, mã nghi hết hàng), bảng tham chiếu Min/Max cho "
          "từng mã và công cụ chạy lại hằng tuần.")
    rep.h2("6. Kết cấu của báo cáo")
    rep.p("Ngoài phần mở đầu, kết luận, tài liệu tham khảo và phụ lục, báo cáo gồm 6 chương:", indent=False)
    rep.bullets(["Chương 1: Tổng quan về đơn vị thực tập và bài toán kinh doanh.", "Chương 2: Cơ sở lý thuyết và tổng quan nghiên cứu.",
                 "Chương 3: Dữ liệu và quy trình xử lý dữ liệu.", "Chương 4: Kết quả phân tích kinh doanh.",
                 "Chương 5: Mô hình dự báo nhu cầu và chính sách tồn kho.", "Chương 6: Đánh giá kết quả, hạn chế và hướng phát triển."])


def chuong1(rep, fe):
    t = fe["tong_quan"]
    rep.h1("CHƯƠNG 1: TỔNG QUAN VỀ ĐƠN VỊ THỰC TẬP VÀ BÀI TOÁN KINH DOANH")
    rep.h2("1.1. Công ty Cổ phần Giải pháp Công nghệ Hasu")
    rep.p("Công ty Cổ phần Giải pháp Công nghệ Hasu là đơn vị tiếp nhận em thực tập. Công ty cung cấp giải pháp công nghệ và hỗ trợ dữ liệu cho "
          "các khách hàng kinh doanh, trong đó có các cửa hàng bán lẻ sử dụng phần mềm bán hàng. Trong thời gian thực tập, em làm việc dưới sự "
          "hướng dẫn trực tiếp của anh Nguyễn Anh Đức – Giám đốc công ty, với nhiệm vụ khai thác dữ liệu bán hàng của khách hàng BHS Đại Phúc "
          "để đề xuất giải pháp phân tích và nhập hàng.")
    mark(rep, "[Sinh viên bổ sung: năm thành lập, địa chỉ, lĩnh vực hoạt động chính, sơ đồ tổ chức và vị trí thực tập theo hồ sơ công ty.]")
    rep.h2("1.2. Công việc thực tập")
    rep.table(pd.DataFrame([
        ("Tuần 1–2", "Tìm hiểu nghiệp vụ cửa hàng, cấu trúc báo cáo KiotViet", "Từ điển dữ liệu, danh sách câu hỏi kinh doanh"),
        ("Tuần 3–4", "Xây dựng quy trình nạp, làm sạch, đối soát (B01–B03)", "Bảng chất lượng dữ liệu, bảng mart"),
        ("Tuần 5–7", "Phân tích kinh doanh (B04)", "Hình và bảng Chương 4, danh sách khuyến nghị"),
        ("Tuần 8–10", "Thực nghiệm dự báo, kiểm định trượt (B05)", "Bảng điểm 12 mô hình, kiểm định thống kê"),
        ("Tuần 11–12", "Chính sách tồn kho, mô phỏng, cảnh báo, ứng dụng (B06)", "Bảng Min/Max, cảnh báo, ứng dụng Streamlit"),
        ("Tuần 13", "Viết báo cáo tự động (B07), trình bày với công ty", "Báo cáo, kho mã nguồn DaiPhuc")],
        columns=["Thời gian", "Nội dung công việc", "Sản phẩm"]), "Kế hoạch và kết quả công việc trong thời gian thực tập", source="Nguồn: Tác giả tổng hợp.", align_num=False)
    rep.h2("1.3. Cửa hàng BHS Đại Phúc")
    rep.p(f"BHS Đại Phúc là cửa hàng bán lẻ tạp hoá – siêu thị mini, bán hàng bằng phần mềm KiotViet. Trong kỳ dữ liệu, cửa hàng kinh doanh "
          f"{vn(t['so_ma_hang'])} mã hàng thuộc {t['so_nganh']} ngành, {t['so_nhom2']} nhóm cấp 2 và {t['so_nhom3']} nhóm cấp 3; mở cửa "
          f"{t['so_ngay_mo']}/{t['so_ngay_lich']} ngày, có {t['so_nhan_vien']} nhân viên bán hàng (đã ẩn danh). Mỗi ngày cửa hàng phục vụ "
          f"khoảng {vn(t['hd_ngay_mo'])} hoá đơn bán lẻ, doanh thu bình quân {vn(t['dt_ngay_mo']/1e6,1)} triệu đồng/ngày. Ngoài khách lẻ, cửa hàng "
          f"còn nhận đơn số lượng lớn của khách sỉ, cơ quan và hộ kinh doanh nhỏ.")
    rep.h2("1.4. Quy trình nhập hàng hiện tại và vấn đề")
    rep.p("Hiện nay chủ cửa hàng quyết định nhập hàng theo kinh nghiệm: quan sát kệ, nhớ lượng bán vài tuần gần đây và ước lượng. Cách làm này "
          "gần với lấy trung bình 28 ngày rồi nhân lên cho một tuần, nên báo cáo dùng trung bình trượt 28 ngày làm mốc “cách nhẩm” để so sánh. "
          "Qua trao đổi và khảo sát dữ liệu, em xác định bốn vấn đề chính:")
    rep.numbered(["Mặt hàng bán chạy có những giai đoạn dài không phát sinh bán – dấu hiệu hết hàng mà cửa hàng không phát hiện kịp.",
                  "Giá vốn trên phần mềm có nhiều sai lệch (bằng 0, sai đơn vị), khiến chủ cửa hàng không biết chính xác nhóm hàng nào có lãi.",
                  "Đơn sỉ xuất hiện không đều, có thể vét hết tồn của hàng bán lẻ nếu không giữ dự phòng.",
                  "Không có quy tắc định lượng cho mức tồn tối thiểu – tối đa, nên tồn kho phụ thuộc vào trí nhớ người nhập hàng."])
    rep.h2("1.5. Bài toán kinh doanh và bài toán dữ liệu")
    rep.p("Từ các vấn đề trên, bài toán kinh doanh được phát biểu: *mỗi tuần, cửa hàng nên nhập mỗi mặt hàng bao nhiêu để hạn chế hết hàng "
          "mà không chôn vốn, và con số đề xuất đó đáng tin đến mức nào?* Bài toán này được chuyển thành ba bài toán dữ liệu (Bảng 1.2).")
    rep.table(pd.DataFrame([
        ("Hiểu đúng dữ liệu", "Tách nhu cầu bán lẻ khỏi đơn sỉ, hàng trả, hàng tặng; sửa giá vốn", "Bảng chất lượng dữ liệu, đối soát", "Chương 3"),
        ("Hiểu hoạt động kinh doanh", "Ai mua, mua gì, khi nào, lãi ở đâu, mất ở đâu", "Hình, bảng phân tích; khuyến nghị", "Chương 4"),
        ("Dự báo và tối ưu tồn kho", "Dự báo 7 ngày; SS, ROP, EOQ, Min/Max; cảnh báo", "Bảng chính sách, mô phỏng, ứng dụng", "Chương 5")],
        columns=["Bài toán", "Câu hỏi", "Sản phẩm", "Trình bày"]), "Chuyển bài toán kinh doanh thành bài toán dữ liệu", source="Nguồn: Tác giả đề xuất.", align_num=False)


def chuong2(rep):
    rep.h1("CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU")
    rep.h2("2.1. Dự báo nhu cầu trong bán lẻ")
    rep.h3("2.1.1. Khái niệm và vai trò")
    rep.p("Dự báo nhu cầu là ước lượng lượng hàng khách sẽ mua trong một khoảng thời gian tương lai. Trong bán lẻ, dự báo là đầu vào cho đặt "
          "hàng, bố trí nhân sự, định giá và khuyến mãi (Fildes và cộng sự, 2022). Chất lượng dự báo không có giá trị tự thân; giá trị chỉ được "
          "tạo ra khi dự báo được chuyển thành quyết định tốt hơn – vì vậy đề tài đánh giá cả sai số dự báo lẫn chi phí tồn kho tương ứng.")
    rep.h3("2.1.2. Đặc điểm dữ liệu bán lẻ của cửa hàng nhỏ")
    rep.bullets(["**Thưa và gián đoạn:** phần lớn mã hàng không bán mỗi ngày, nhiều ngày bán bằng 0.",
                 "**Bị kiểm duyệt (censored):** khi hết hàng, số bán bằng 0 nhưng nhu cầu thật lớn hơn 0; dữ liệu bán chỉ là cận dưới của nhu cầu.",
                 "**Lẫn kênh:** đơn sỉ, hàng trả, hàng tặng nằm chung với bán lẻ, tạo các đỉnh giả.",
                 "**Lịch sử ngắn, mùa vụ theo lịch Âm:** Tết, Trung thu, Rằm thay đổi ngày dương mỗi năm.",
                 "**Phân cấp:** mã hàng → nhóm cấp 3 → nhóm cấp 2 → ngành → cửa hàng; gộp lên cấp cao giảm nhiễu."])
    rep.h2("2.2. Nhu cầu gián đoạn và phân loại Syntetos–Boylan")
    rep.p("Syntetos, Boylan và Croston (2005) phân loại chuỗi nhu cầu theo hai chỉ số: khoảng cách trung bình giữa hai lần có nhu cầu (ADI) "
          "và bình phương hệ số biến thiên của các lần có nhu cầu (CV²). Ngưỡng ADI = 1,32 và CV² = 0,49 chia chuỗi thành bốn kiểu (Bảng 2.1); "
          "mỗi kiểu phù hợp với một nhóm phương pháp khác nhau.")
    rep.table(pd.DataFrame([("Smooth (đều)", "< 1,32", "< 0,49", "Làm trơn hàm mũ, học máy"), ("Erratic (thất thường)", "< 1,32", "≥ 0,49", "Học máy, tổ hợp"),
                            ("Intermittent (gián đoạn)", "≥ 1,32", "< 0,49", "Croston, SBA, TSB"), ("Lumpy (cục)", "≥ 1,32", "≥ 0,49", "SBA, TSB, gộp cấp cao")],
                           columns=["Kiểu nhu cầu", "ADI", "CV²", "Phương pháp phù hợp"]), "Phân loại kiểu nhu cầu theo Syntetos–Boylan",
              source="Nguồn: Tổng hợp từ Syntetos và cộng sự (2005).", align_num=False)
    rep.h2("2.3. Các phương pháp dự báo")
    rep.h3("2.3.1. Phương pháp cơ sở")
    rep.p("Phương pháp cơ sở là thước đo tối thiểu mà mọi mô hình phức tạp phải vượt qua (Hyndman & Athanasopoulos, 2021). Đề tài dùng bốn "
          "phương pháp: Naive cùng thứ tuần trước; trung bình trượt 7 ngày (MA7); trung bình trượt 28 ngày (MA28 – đại diện cách nhẩm); và "
          "trung bình cùng thứ của 4 tuần gần nhất. Các trung bình phẳng được nhân với hệ số thứ trong tuần của cửa hàng để có dự báo theo ngày.")
    rep.h3("2.3.2. San bằng mũ đơn (SES)")
    rep.p("SES cập nhật mức nền theo công thức ℓₜ = α·yₜ + (1 − α)·ℓₜ₋₁, với α ∈ (0, 1) điều chỉnh tốc độ quên quá khứ. Đề tài chọn α cho "
          "từng chuỗi trong lưới {0,05; 0,1; 0,2; 0,3; 0,5} theo tổng bình phương sai số một bước trên 120 ngày gần nhất.")
    rep.h3("2.3.3. Phương pháp cho nhu cầu gián đoạn: Croston, SBA, TSB")
    rep.p("Croston (1972) tách chuỗi thành hai phần: cỡ nhu cầu khi có bán (zₜ) và khoảng cách giữa hai lần bán (pₜ), làm trơn riêng từng phần; "
          "dự báo mỗi ngày là ẑ/p̂. Syntetos và Boylan (2005) chứng minh Croston bị lệch dương và đề xuất hiệu chỉnh SBA nhân thêm (1 − α/2). "
          "Teunter, Syntetos và Babai (2011) đề xuất TSB làm trơn xác suất có nhu cầu thay cho khoảng cách, nên dự báo giảm dần khi mặt hàng "
          "ngừng bán – phù hợp với hàng sắp hết vòng đời.")
    rep.equation("Croston: ŷ = ẑ / p̂        SBA: ŷ = (1 − α/2)·ẑ / p̂        TSB: ŷ = π̂ · ẑ", "2.1")
    rep.h3("2.3.4. Học máy toàn cục: LightGBM")
    rep.p("Thay vì một mô hình cho mỗi chuỗi, mô hình toàn cục học chung trên tất cả chuỗi nên tận dụng được thông tin chéo – yếu tố then chốt "
          "giúp các phương pháp cây tăng cường thắng cuộc thi M5 (Makridakis và cộng sự, 2022). LightGBM (Ke và cộng sự, 2017) xây dựng cây theo "
          "lá với histogram, nhanh và xử lý tốt biến phân loại. Với dữ liệu đếm nhiều số 0, hàm mất mát Poisson hoặc Tweedie phù hợp hơn bình "
          "phương sai số. Đề tài dùng chiến lược dự báo trực tiếp nhiều bước: mỗi dòng huấn luyện là (mốc cắt, chuỗi, h = 1..7), đặc trưng chỉ "
          "dùng thông tin đến hết mốc cắt.")
    rep.h3("2.3.5. Kết hợp dự báo")
    rep.p("Kết hợp nhiều dự báo thường giảm sai số và giảm rủi ro chọn nhầm mô hình (Petropoulos & Kourentzes, 2015). Đề tài thử hai tổ hợp trung "
          "bình đơn giản: LightGBM + SBA và LightGBM + SES + SBA.")
    rep.table(pd.DataFrame([("Cơ sở", "Naive7, MA7, MA28, TB cùng thứ", "Đơn giản, dễ giải thích", "Không học mùa vụ, xu hướng"),
                            ("Làm trơn", "SES", "Thích nghi nhanh với thay đổi mức", "Dự báo phẳng"),
                            ("Gián đoạn", "Croston, SBA, TSB", "Đúng bản chất chuỗi thưa", "Không dùng biến ngoài"),
                            ("Học máy", "LightGBM Poisson, Tweedie", "Học chéo nhiều chuỗi, nhiều biến", "Cần nhiều dữ liệu, khó giải thích"),
                            ("Tổ hợp", "LGBM+SBA, LGBM+SES+SBA", "Giảm rủi ro mô hình", "Kế thừa lệch của thành phần")],
                           columns=["Nhóm", "Mô hình", "Ưu điểm", "Hạn chế"]), "Các phương pháp dự báo được so sánh", source="Nguồn: Tác giả tổng hợp.", align_num=False)
    rep.h2("2.4. Đánh giá mô hình dự báo")
    rep.h3("2.4.1. Kiểm định trượt theo thời gian")
    rep.p("Chuỗi thời gian không được chia ngẫu nhiên. Kiểm định trượt (rolling origin) đặt nhiều mốc cắt liên tiếp; tại mỗi mốc, mô hình chỉ "
          "dùng dữ liệu trước mốc để dự báo khoảng sau mốc (Tashman, 2000). Để tránh thiên lệch do chọn mô hình trên chính dữ liệu chấm điểm, "
          "các mốc được chia thành giai đoạn chọn và giai đoạn chấm điểm riêng biệt.")
    rep.h3("2.4.2. Các thước đo sai số")
    rep.p("MAPE không xác định khi số bán bằng 0, nên đề tài dùng bộ thước đo gồm WAPE, WAPE theo tuần, MAE, RMSE, sMAPE, MASE, độ lệch (Bias) và "
          "R² theo tuần (Hyndman & Koehler, 2006). Tiêu chí chọn mô hình là WAPE theo tuần vì cửa hàng nhập hàng theo tuần; ràng buộc |Bias| ≤ 10% "
          "loại các mô hình dự báo thấp có hệ thống – vốn trông tốt về WAPE nhưng gây thiếu hàng.")
    rep.equation("WAPE = Σ|ŷ − y| / Σy        Bias = (Σŷ − Σy) / Σy        MASE = Σ|ŷ − y| / Σ|yₜ − yₜ₋₇|", "2.2")
    rep.h3("2.4.3. Kiểm định thống kê")
    rep.p("Kiểm định Wilcoxon dấu hạng (Wilcoxon, 1945) so sánh cặp sai số của hai mô hình trên cùng các nhóm hàng – đây là dữ liệu chéo nên "
          "không cần giả định chuẩn. Kiểm định Diebold–Mariano (1995) được thiết kế cho một chuỗi thời gian chênh lệch tổn thất; vì vậy đề tài "
          "chỉ áp dụng DM trên chuỗi ngày của tổng cửa hàng, với phương sai dài hạn ước lượng theo Newey–West – khắc phục cách dùng sai DM trên "
          "dữ liệu chéo ở báo cáo trước.")
    rep.h2("2.5. Quản trị tồn kho")
    rep.h3("2.5.1. Phân loại ABC–XYZ")
    rep.p("ABC xếp mặt hàng theo giá trị cộng dồn (A: 80% doanh thu đầu, B: 15% tiếp theo, C: 5% còn lại), dựa trên nguyên lý Pareto. XYZ xếp theo "
          "hệ số biến thiên số bán theo tuần (X < 0,5; Y 0,5–1; Z > 1). Ma trận 9 ô giúp chọn mức phục vụ và cách dự báo phù hợp cho từng nhóm "
          "(Scholz-Reiter và cộng sự, 2012).")
    rep.h3("2.5.2. Tồn kho an toàn, điểm đặt hàng và lượng đặt hàng kinh tế")
    rep.p("Với nhu cầu ngày trung bình d, độ lệch chuẩn sai số dự báo ngày σ, thời gian chờ hàng L ngày và hệ số Z ứng với mức phục vụ mong muốn, "
          "tồn kho an toàn, điểm đặt hàng và lượng đặt hàng kinh tế (Harris, 1913; Silver và cộng sự, 2017) là:")
    rep.equation("SS = Z·σ·√L        ROP = d·L + SS        EOQ = √(2·D·S / H)", "2.3")
    rep.p("trong đó D là nhu cầu năm, S là chi phí mỗi lần đặt hàng, H là chi phí lưu kho một đơn vị mỗi năm. Chính sách Min/Max đặt Min = ROP "
          "và Max = ROP + EOQ: khi tồn khả dụng (tồn tại kho + hàng đang về) chạm Min thì đặt hàng để đưa tồn về Max.")
    rep.h3("2.5.3. Mô hình newsvendor và phân vị tối ưu")
    rep.p("Khi mỗi kỳ chỉ đặt hàng một lần, lượng đặt tối ưu là phân vị τ của phân phối nhu cầu với τ = Cu/(Cu + Co), trong đó Cu là thiệt hại "
          "khi thiếu một đơn vị (lợi nhuận bị mất) và Co là thiệt hại khi thừa một đơn vị (chi phí lưu kho, hư hỏng) (Arrow và cộng sự, 1951). "
          "Gneiting (2011) chỉ ra rằng dự báo điểm tối ưu cho hàm tổn thất bất đối xứng chính là một phân vị – lý do không nên nhập đúng bằng "
          "dự báo trung bình.")
    rep.h2("2.6. Ảnh hưởng của lễ Tết")
    rep.p("Hiệu ứng lễ được đo bằng hệ số = trung bình bán mỗi ngày trong cửa sổ ảnh hưởng của dịp lễ ÷ trung bình ngày thường quanh đó. Vì mỗi "
          "dịp mới quan sát một lần, hệ số được co về 1 theo số lần quan sát n: hệ số dùng = 1 + (hệ số gốc − 1)·n/(n + k), với k = 1. Các dịp "
          "Âm lịch (Tết Nguyên đán, Rằm, Trung thu, Vu Lan, Đoan Ngọ, ông Công ông Táo) được đổi sang ngày dương cho từng năm.")
    rep.h2("2.7. Phân tích giỏ hàng")
    rep.p("Luật kết hợp A → B được đánh giá bằng độ hỗ trợ (tỷ lệ hoá đơn có cả A và B), độ tin cậy P(B|A) và lift = P(B|A)/P(B); lift > 1 cho "
          "thấy A và B được mua cùng nhau nhiều hơn ngẫu nhiên (Agrawal & Srikant, 1994). Thuật toán FP-Growth (Han và cộng sự, 2000) tìm tập "
          "phổ biến mà không cần sinh ứng viên, phù hợp với hàng chục nghìn hoá đơn.")
    rep.h2("2.8. Giải thích mô hình bằng SHAP")
    rep.p("SHAP (Lundberg & Lee, 2017) phân rã một dự báo thành tổng đóng góp của từng đặc trưng dựa trên giá trị Shapley của lý thuyết trò chơi. "
          "Với mô hình cây, TreeExplainer tính chính xác và nhanh, giúp chủ cửa hàng hiểu vì sao dự báo tăng hay giảm.")
    rep.h2("2.9. Tổng quan nghiên cứu liên quan và khoảng trống")
    rep.p("Các nghiên cứu về dự báo bán lẻ đã chứng minh ưu thế của mô hình toàn cục (Makridakis và cộng sự, 2022) và vai trò của phương pháp "
          "chuyên cho nhu cầu gián đoạn (Syntetos & Boylan, 2005; Teunter và cộng sự, 2011). Tuy nhiên, phần lớn dữ liệu đến từ chuỗi bán lẻ lớn "
          "ở nước ngoài. Ở Việt Nam, các nghiên cứu ứng dụng thường dừng ở trực quan hoá doanh thu hoặc dự báo tổng, ít đề cập tới chất lượng dữ "
          "liệu POS, tách kênh bán, kiểm định chống rò rỉ và chuyển dự báo thành chính sách tồn kho. Đề tài này lấp khoảng trống đó ở quy mô "
          "một cửa hàng độc lập.")
    rep.h2("Tổng kết Chương 2")
    rep.p("Chương 2 đã trình bày nền tảng lý thuyết cho ba khối công việc: phân tích (ABC–XYZ, luật kết hợp, hệ số lễ), dự báo (12 mô hình, kiểm "
          "định trượt, thước đo và kiểm định thống kê) và tồn kho (SS, ROP, EOQ, newsvendor). Các lựa chọn cụ thể được áp dụng ở Chương 3–5.")
