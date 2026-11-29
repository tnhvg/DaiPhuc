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
    rep.p(f"Đề tài phân tích dữ liệu bán hàng KiotViet của cửa hàng tạp hoá BHS Đại Phúc ({vn(t['so_dong'])} dòng hàng, {vn(t['so_hoa_don'])} hoá đơn, "
          f"{vn(t['so_ma_hang'])} mã hàng, 15/07/2025 – 02/08/2026) trong thời gian em thực tập tại Công ty Cổ phần Giải pháp Công nghệ Hasu. "
          f"Dữ liệu được xử lý qua bảy bước B01–B07; 14 nhóm lỗi được gắn cờ và xử lý, doanh thu tính lại khớp với KiotViet tới từng hoá đơn.")
    rep.p(f"Doanh thu thuần đạt {trieu(t['doanh_thu'] / 1e3, 2)} tỷ đồng, biên lợi nhuận gộp {pct(t['bien_ln'])}. Đơn lớn chỉ chiếm "
          f"{pct(k['DON_LON']['ty_trong_hd'])} số hoá đơn nhưng {pct(k['DON_LON']['ty_trong_dt'])} doanh thu. So với cùng kỳ, lượng khách bán lẻ giảm "
          f"{pct(-fe['cung_ky']['Hoá đơn bán lẻ / ngày'])} nhưng giá trị mỗi hoá đơn tăng {pct(fe['cung_ky']['Giá trị mỗi hoá đơn bán lẻ (nghìn đ)'])}. "
          f"Các dòng có giá vốn cao gấp 1,5–3 lần giá bán gây lỗ {trieu(-tg['lo_nghi_sai'])} triệu đồng; nếu đây là lỗi nhập giá vốn thì biên thực là "
          f"{pct(tg['bien_neu_bo_nghi'])}.")
    rep.p(f"Em so sánh 12 mô hình dự báo bằng kiểm định trượt 12 tuần. Ở cấp nhóm hàng cấp 3, {TEN(ch)} đạt WAPE theo tuần {pct(d[ch]['WAPE_tuan'])}, "
          f"tốt hơn cách nhẩm trung bình 28 ngày ({pct(d['MA28']['WAPE_tuan'])}) nhưng chưa có ý nghĩa thống kê, và không vượt trội so với các phương pháp đơn giản khác. Dự báo được chuyển thành tồn kho an toàn, "
          f"điểm đặt hàng và Min/Max cho {vn(fi['so_ma'])} mã nhóm A, B. Trong mô phỏng 8 tuần, chính sách kết hợp (tồn kho an toàn cho hàng thường, "
          f"phân vị newsvendor cho hàng tươi) nâng tỷ lệ đáp ứng từ {pct(s0['fill_rate'])} lên {pct(s3['fill_rate'])}. Kết quả được đưa vào bảng cảnh báo "
          f"và ứng dụng web (11 màn hình giao diện và 2 trang nạp dữ liệu, lịch sử đánh giá) để cửa hàng dùng hằng tuần.")


TEN_MAP = {}


def TEN(m):
    return TEN_MAP.get(m, m)


def cam_doan_cam_on(rep):
    rep.h1("LỜI CAM ĐOAN", number=False)
    rep.p("Em xin cam đoan đề tài “Phân tích bán hàng, dự báo nhu cầu và tối ưu tồn kho cho cửa hàng bán lẻ BHS Đại Phúc dựa trên dữ liệu "
          "giao dịch KiotViet” do chính em thực hiện trong thời gian thực tập tại Công ty Cổ phần Giải pháp Công nghệ Hasu, dưới sự hướng dẫn "
          "của ThS. Trần Văn Lộc. Dữ liệu do cửa hàng BHS Đại Phúc cung cấp và đồng ý cho sử dụng; thông tin cá nhân của nhân viên đã được ẩn danh. "
          "Các số liệu, bảng và hình trong báo cáo được tính trực tiếp từ dữ liệu và có thể kiểm tra lại.")
    rep.p("Trong quá trình thực hiện, em có sử dụng công cụ trí tuệ nhân tạo (Claude, ChatGPT) để tìm hiểu khái niệm, hỗ trợ lập trình và kiểm tra "
          "văn bản theo đúng quy chế sử dụng AI của Khoa (khai báo chi tiết tại Phụ lục 5). Em đã tự chạy toàn bộ quy trình trên dữ liệu gốc, kiểm tra từng kết quả và chịu hoàn toàn trách "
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
    rep.p("Phần lớn cửa hàng tạp hoá đã dùng phần mềm bán hàng như KiotViet, nhưng dữ liệu thường chỉ dùng để xem doanh thu cuối ngày; còn "
          "câu hỏi nhập mặt hàng nào, nhập bao nhiêu vẫn được trả lời bằng kinh nghiệm. Nhập theo cảm tính gây thiếu hàng (mất doanh thu) hoặc "
          "thừa hàng (chôn vốn, hư hỏng). Các giải pháp dự báo hiện có chủ yếu dành cho chuỗi siêu thị lớn (Fildes, Ma, & Kolassa, 2022), trong khi "
          "dữ liệu của cửa hàng nhỏ ngắn, thưa và lẫn đơn sỉ, hàng trả, hàng tặng.")
    rep.p(f"Trong thời gian thực tập tại Công ty Cổ phần Giải pháp Công nghệ Hasu, em được giao phân tích dữ liệu của cửa hàng BHS Đại Phúc "
          f"({vn(t['so_dong'])} dòng hàng trong {t['so_ngay_lich']} ngày). Vì vậy em chọn đề tài đi từ dữ liệu bán hàng tới quyết định nhập hàng: "
          f"làm sạch dữ liệu, phân tích kinh doanh, dự báo nhu cầu và đề xuất chính sách tồn kho.")
    rep.h2("2. Mục tiêu nghiên cứu của đề tài")
    rep.p("**Mục tiêu chung:** xây dựng hệ thống phân tích bán hàng, dự báo nhu cầu 7 ngày và đề xuất chính sách tồn kho cho cửa hàng BHS Đại Phúc, "
          "có thể cập nhật khi có dữ liệu mới.")
    rep.p("**Mục tiêu cụ thể:**", indent=False)
    rep.bullets(["Làm sạch và kiểm soát chất lượng dữ liệu KiotViet, có đối soát với số liệu gốc.",
                 "Phân tích xu hướng, kênh bán, ngành hàng, biên lợi nhuận, ABC–XYZ, lễ Tết, giỏ hàng, dấu hiệu hết hàng.",
                 "So sánh 12 mô hình dự báo ở cấp nhóm hàng và mã hàng.",
                 "Tính tồn kho an toàn, điểm đặt hàng, Min/Max, mô phỏng hiệu quả; xây dựng cảnh báo và ứng dụng web."])
    rep.p("**Câu hỏi nghiên cứu:**", indent=False)
    rep.numbered(["Dữ liệu có những lỗi nào và cần xử lý ra sao để phản ánh đúng nhu cầu bán lẻ?",
                  "Những yếu tố nào quyết định doanh thu và lợi nhuận của cửa hàng?",
                  "Mô hình nào dự báo tốt nhất, và tốt hơn cách nhẩm của chủ cửa hàng bao nhiêu?",
                  "Chính sách tồn kho dựa trên dự báo có giảm thiếu hàng hay không, và phải đánh đổi điều gì?"])
    rep.h2("3. Phương pháp nghiên cứu")
    rep.bullets(["**Nghiên cứu tài liệu:** giáo trình và bài báo về dự báo bán lẻ, nhu cầu gián đoạn, quản trị tồn kho.",
                 "**Xử lý dữ liệu:** quy trình bảy bước B01–B07 bằng Python; mỗi quy tắc làm sạch được gắn cờ; đối soát với tổng của KiotViet.",
                 "**Phân tích định lượng:** thống kê mô tả, so sánh cùng kỳ, ABC–XYZ, hệ số lễ, FP-Growth, phân loại Syntetos–Boylan.",
                 "**Thực nghiệm mô hình:** kiểm định trượt 12 tuần, kiểm định Wilcoxon và Diebold–Mariano, giải thích bằng SHAP.",
                 "**Tồn kho và mô phỏng:** SS, ROP, EOQ, newsvendor; mô phỏng 8 tuần với 5 cách nhập hàng."])
    rep.h2("4. Đối tượng và phạm vi nghiên cứu")
    rep.p("**Đối tượng:** nhu cầu bán lẻ theo nhóm hàng và mã hàng của cửa hàng BHS Đại Phúc; phương pháp dự báo và chính sách tồn kho cho cửa hàng nhỏ.")
    rep.p("**Phạm vi:** dữ liệu bán hàng KiotViet từ 15/07/2025 đến 02/08/2026 (370 ngày mở cửa); dự báo số lượng bán lẻ 7 ngày cho nhóm hàng "
          "cấp 3 và mã hàng nhóm A, B. Dữ liệu không có số tồn kho và đơn nhập, nên đề xuất nhập hàng dựa trên nhu cầu dự báo. Đề tài thực hiện "
          "trong thời gian thực tập từ 03/08/2026 đến 03/11/2026.")
    rep.h2("5. Ý nghĩa của đề tài")
    rep.p("Về khoa học, đề tài kiểm chứng các phương pháp cho nhu cầu gián đoạn và mô hình học máy trên dữ liệu thật của một cửa hàng Việt Nam. "
          "Về thực tiễn, cửa hàng có danh sách việc cần làm (rà giá vốn, mã đang lỗ, mã nghi hết hàng), mức Min/Max cho từng mã và công cụ dùng hằng tuần.")
    rep.h2("6. Kết cấu của báo cáo")
    rep.p("Ngoài mở đầu, kết luận, tài liệu tham khảo và phụ lục, báo cáo gồm 5 chương: (1) Cơ sở lý thuyết; (2) Dữ liệu và quy trình xử lý "
          "dữ liệu; (3) Kết quả phân tích kinh doanh; (4) Mô hình dự báo, chính sách tồn kho và ứng dụng web; (5) Đánh giá kết quả và hướng phát triển.")


def boi_canh(rep, fe):
    t = fe["tong_quan"]
    rep.h2("2.1. Bối cảnh cửa hàng và bài toán kinh doanh")
    rep.p(f"BHS Đại Phúc là cửa hàng tạp hoá – siêu thị mini dùng KiotViet, kinh doanh {vn(t['so_ma_hang'])} mã hàng thuộc {t['so_nganh']} ngành, "
          f"mở cửa {t['so_ngay_mo']}/{t['so_ngay_lich']} ngày với {t['so_nhan_vien']} nhân viên; mỗi ngày khoảng {vn(t['hd_ngay_mo'])} hoá đơn bán lẻ, "
          f"doanh thu bình quân {vn(t['dt_ngay_mo']/1e6,1)} triệu đồng. Chủ cửa hàng nhập hàng theo kinh nghiệm – gần với lấy trung bình 28 ngày, nên "
          "báo cáo dùng trung bình 28 ngày làm mốc “cách nhẩm” để so sánh. Bốn vấn đề chính:")
    rep.numbered(["Mặt hàng bán chạy có những giai đoạn dài không phát sinh bán – dấu hiệu hết hàng mà cửa hàng không phát hiện kịp.",
                  "Giá vốn trên phần mềm có nhiều sai lệch (bằng 0, sai đơn vị), khiến chủ cửa hàng không biết chính xác nhóm hàng nào có lãi.",
                  "Đơn sỉ xuất hiện không đều, có thể vét hết tồn của hàng bán lẻ nếu không giữ dự phòng.",
                  "Không có quy tắc định lượng cho mức tồn tối thiểu – tối đa, nên tồn kho phụ thuộc vào trí nhớ người nhập hàng."])
    rep.p("Bài toán: *mỗi tuần nên nhập mỗi mặt hàng bao nhiêu để hạn chế hết hàng mà không chôn vốn?* Bài toán được chia thành ba phần (" + rep.next_table() + ").")
    rep.table(pd.DataFrame([
        ("Hiểu đúng dữ liệu", "Tách nhu cầu bán lẻ khỏi đơn sỉ, hàng trả, hàng tặng; sửa giá vốn", "Bảng chất lượng dữ liệu, đối soát", "Chương 2"),
        ("Hiểu hoạt động kinh doanh", "Ai mua, mua gì, khi nào, lãi ở đâu, mất ở đâu", "Hình, bảng phân tích; khuyến nghị", "Chương 3"),
        ("Dự báo và tối ưu tồn kho", "Dự báo 7 ngày; SS, ROP, EOQ, Min/Max; cảnh báo", "Bảng chính sách, mô phỏng, ứng dụng", "Chương 4")],
        columns=["Bài toán", "Câu hỏi", "Sản phẩm", "Trình bày"]), "Chuyển bài toán kinh doanh thành bài toán dữ liệu", source="Nguồn: Em đề xuất.", align_num=False)



def ke_hoach(rep):
    rep.table(pd.DataFrame([
        ("Tuần 1–2", "Tìm hiểu nghiệp vụ cửa hàng, cấu trúc báo cáo KiotViet", "Từ điển dữ liệu, danh sách câu hỏi kinh doanh"),
        ("Tuần 3–4", "Xây dựng quy trình nạp, làm sạch, đối soát (B01–B03)", "Bảng chất lượng dữ liệu, bảng mart"),
        ("Tuần 5–7", "Phân tích kinh doanh (B04)", "Hình và bảng Chương 3, danh sách khuyến nghị"),
        ("Tuần 8–10", "Thực nghiệm dự báo, kiểm định trượt (B05)", "Bảng điểm 12 mô hình, kiểm định thống kê"),
        ("Tuần 11–12", "Chính sách tồn kho, mô phỏng, cảnh báo, ứng dụng (B06)", "Bảng Min/Max, cảnh báo, ứng dụng Streamlit"),
        ("Tuần 13", "Viết báo cáo, trình bày kết quả với công ty", "Báo cáo, ứng dụng web")],
        columns=["Thời gian", "Nội dung công việc", "Sản phẩm"]), "Kết quả thực hiện so với kế hoạch ban đầu", source="Nguồn: Em tổng hợp.", align_num=False)


def chuong1(rep):
    rep.h1("CHƯƠNG 1: CƠ SỞ LÝ THUYẾT")
    rep.h2("1.1. Dự báo nhu cầu trong bán lẻ")
    rep.p("Dự báo nhu cầu là ước lượng lượng hàng khách sẽ mua trong tương lai; trong bán lẻ, đây là đầu vào cho đặt hàng và tồn kho "
          "(Fildes và cộng sự, 2022). Dữ liệu của cửa hàng nhỏ có các đặc điểm: **thưa** (nhiều ngày bán bằng 0), **bị kiểm duyệt** (hết hàng thì "
          "số bán bằng 0 dù vẫn có nhu cầu), **lẫn kênh** (đơn sỉ, hàng trả, hàng tặng) và **mùa vụ theo lịch Âm** (Tết, Trung thu).")
    rep.h2("1.2. Nhu cầu gián đoạn và phân loại Syntetos–Boylan")
    rep.p("Syntetos, Boylan và Croston (2005) phân loại chuỗi nhu cầu theo khoảng cách trung bình giữa hai lần bán (ADI) và độ biến động "
          "lượng bán (CV²) thành bốn kiểu (" + rep.next_table() + ").")
    rep.table(pd.DataFrame([("Đều (smooth)", "< 1,32", "< 0,49", "Làm trơn hàm mũ, học máy"), ("Thất thường (erratic)", "< 1,32", "≥ 0,49", "Học máy, tổ hợp"),
                            ("Gián đoạn (intermittent)", "≥ 1,32", "< 0,49", "Croston, SBA, TSB"), ("Cục (lumpy)", "≥ 1,32", "≥ 0,49", "SBA, TSB, gộp cấp cao")],
                           columns=["Kiểu nhu cầu", "ADI", "CV²", "Phương pháp phù hợp"]), "Phân loại kiểu nhu cầu theo Syntetos–Boylan",
              source="Nguồn: Em tổng hợp từ Syntetos và cộng sự (2005).", align_num=False)
    rep.h2("1.3. Các phương pháp dự báo")
    rep.bullets(["**Phương pháp cơ sở:** lặp lại tuần trước (Naive7), trung bình 7 và 28 ngày (MA7, MA28 – đại diện cách nhẩm), trung bình cùng thứ. "
                 "Đây là mốc tối thiểu mô hình phức tạp phải vượt qua (Hyndman & Athanasopoulos, 2021).",
                 "**San bằng mũ đơn (SES):** mức nền ℓₜ = α·yₜ + (1 − α)·ℓₜ₋₁, quan sát gần có trọng số lớn hơn.",
                 "**Croston, SBA, TSB:** dành cho hàng bán không đều. Croston (1972) làm trơn riêng lượng bán (z) và khoảng cách giữa hai lần bán (p); "
                 "SBA (Syntetos & Boylan, 2005) hiệu chỉnh độ lệch dương của Croston; TSB (Teunter, Syntetos, & Babai, 2011) làm trơn xác suất có bán (π) nên dự báo giảm dần khi hàng ngừng bán.",
                 "**LightGBM:** mô hình cây tăng cường học chung trên mọi chuỗi (Ke và cộng sự, 2017), dùng hàm mất mát Poisson/Tweedie cho dữ liệu "
                 "đếm nhiều số 0 – hướng tiếp cận thắng cuộc thi M5 (Makridakis, Spiliotis, & Assimakopoulos, 2022).",
                 "**Tổ hợp:** trung bình LightGBM với SBA và SES để giảm rủi ro chọn nhầm mô hình (Petropoulos & Kourentzes, 2015)."])
    rep.equation("Croston: ŷ = ẑ / p̂        SBA: ŷ = (1 − α/2)·ẑ / p̂        TSB: ŷ = π̂ · ẑ", "2.1")
    rep.h2("1.4. Đánh giá mô hình dự báo")
    rep.p("**Kiểm định trượt** (Tashman, 2000): đặt nhiều mốc cắt liên tiếp; tại mỗi mốc, mô hình chỉ dùng dữ liệu trước đó để dự báo 7 ngày sau. "
          "Các mốc được chia thành giai đoạn chọn mô hình và giai đoạn chấm điểm riêng, để không chọn mô hình trên chính dữ liệu chấm điểm.")
    rep.p("**Thước đo sai số** (Hyndman & Koehler, 2006): WAPE – tổng sai số tuyệt đối chia tổng lượng bán, dùng được khi có ngày bán bằng 0; "
          "RMSE; và Bias – dự báo thừa hay thiếu có hệ thống. Tiêu chí chính là WAPE theo tuần vì cửa hàng nhập hàng theo tuần.")
    rep.equation("WAPE = Σ|ŷ − y| / Σy        Bias = (Σŷ − Σy) / Σy", "2.2")
    rep.p("**Kiểm định thống kê:** Wilcoxon (1945) so sánh sai số hai mô hình trên các nhóm hàng; Diebold và Mariano (1995) so sánh trên chuỗi ngày, với phương sai ước lượng theo Newey và West (1987), "
          "của toàn cửa hàng. Hai kiểm định cho biết chênh lệch giữa mô hình và cách nhẩm là thật hay chỉ do ngẫu nhiên.")
    rep.h2("1.5. Quản trị tồn kho")
    rep.p("**ABC–XYZ:** ABC xếp mã hàng theo doanh thu cộng dồn (A: 80% đầu, B: 15%, C: 5%); XYZ xếp theo độ biến động lượng bán theo tuần "
          "(X ổn định, Z biến động mạnh) (Scholz-Reiter, Heger, Meinecke, & Bergmann, 2012).")
    rep.p("**Tồn kho an toàn (SS), điểm đặt hàng (ROP) và lượng đặt kinh tế (EOQ)** (Harris, 1913; Silver, Pyke, & Thomas, 2017), với d là nhu cầu ngày, "
          "σ là độ lệch chuẩn sai số dự báo, L là thời gian chờ hàng, Z ứng với mức phục vụ; D, S, H là nhu cầu năm, chi phí mỗi lần đặt và chi phí lưu kho:")
    rep.equation("SS = Z·σ·√L        ROP = d·L + SS        EOQ = √(2·D·S / H)", "2.3")
    rep.p("Chính sách Min/Max đặt Min = ROP, Max = ROP + EOQ. Với hàng tươi đặt một lần mỗi kỳ, mô hình **newsvendor** chọn lượng nhập bằng "
          "phân vị τ = Cu/(Cu + Co) của nhu cầu, với Cu là thiệt hại khi thiếu và Co là thiệt hại khi thừa một đơn vị (Arrow, Harris, & Marschak, 1951; Gneiting, 2011).")
    rep.h2("1.6. Các kỹ thuật phân tích bổ trợ")
    rep.bullets(["**Hệ số lễ Tết:** lượng bán trong dịp lễ ÷ lượng bán ngày thường; vì mỗi dịp mới quan sát một lần nên hệ số được co về 1.",
                 "**Phân tích giỏ hàng:** luật A → B đánh giá bằng độ hỗ trợ, độ tin cậy và lift (lift > 1: hay được mua cùng nhau) "
                 "(Agrawal & Srikant, 1994); dùng thuật toán FP-Growth (Han, Pei, & Yin, 2000).",
                 "**SHAP** (Lundberg & Lee, 2017): tách một dự báo thành đóng góp của từng yếu tố, giúp giải thích vì sao dự báo tăng hay giảm."])
    rep.h2("1.7. Tổng kết Chương 1")
    rep.p("Chương 1 trình bày nền tảng cho ba khối công việc: phân tích (ABC–XYZ, giỏ hàng, hệ số lễ), dự báo (12 mô hình, kiểm định trượt, "
          "thước đo sai số) và tồn kho (SS, ROP, EOQ, newsvendor).")
