"""Chương 3–6, kết luận, tài liệu tham khảo, phụ lục."""
import json

import numpy as np
import pandas as pd

import config as C
from docx_helpers import pct, trieu, vn
from report_front import TEN, boi_canh, ke_hoach, mark

FIG, TAB, OUT = C.DIR_FIG, C.DIR_TAB, C.DIR_OUT


def rd(name, **kw):
    return pd.read_csv(TAB / f"{name}.csv", **kw)


# ============================== CHƯƠNG 3 ==============================
def chuong3(rep, fe):
    t = fe["tong_quan"]
    meta = json.loads((C.DIR_RAW / "raw_meta.json").read_text(encoding="utf-8"))
    rep.h1("CHƯƠNG 2: DỮ LIỆU VÀ QUY TRÌNH XỬ LÝ DỮ LIỆU")
    boi_canh(rep, fe)
    rep.h2("2.2. Mô tả dữ liệu")
    rep.p(f"Dữ liệu là báo cáo “Bán hàng theo lợi nhuận” xuất từ KiotViet, một tệp Excel {meta['so_dong']:,} dòng × {meta['so_cot']} cột".replace(",", ".") +
          ". Mỗi dòng là một mặt hàng trên một hoá đơn, kèm hai tầng tổng hợp do KiotViet tính sẵn: tổng theo tháng và tổng theo hoá đơn. "
          "Chính hai tầng tổng này cho phép đối soát lại kết quả làm sạch tới từng đồng. Ánh xạ đầy đủ 26 cột sang tên chuẩn nằm ở Phụ lục 1.")
    rep.table(pd.read_csv(TAB / "T2_tong_quan.csv"), "Tổng quan dữ liệu bán hàng của cửa hàng BHS Đại Phúc", widths=[10, 6], align_num=False)
    rep.h2("2.3. Kiến trúc hệ thống")
    rep.p("Toàn bộ công việc được chia thành bảy bước B01–B07, "
          "mỗi bước là một tệp Python độc lập, đọc đầu vào từ bước trước và ghi kết quả ra tệp parquet/CSV (" + rep.next_table() + "). Cách làm này giúp chạy "
          "lại từng phần, kiểm tra trung gian và bảo đảm mọi con số trong báo cáo đều tính lại được từ dữ liệu gốc.")
    rep.table(pd.DataFrame([
        ("B01", "RAW", "Nạp Excel, đổi tên cột, ép kiểu, ẩn danh người bán, băm SHA-256 tệp", "raw_sales.parquet"),
        ("B02", "STAGING", "14 quy tắc chất lượng, cờ is_*, chuẩn hoá cây nhóm hàng, sửa giá vốn, phân bổ giảm giá, tách 4 kênh, đối soát", "stg_sales.parquet"),
        ("B03", "MART", "Bảng hoá đơn; ngày × kênh; lưới đủ ngày × mã hàng và ngày × nhóm cấp 3 (bán lẻ); lịch lễ Âm/Dương", "mart_*.parquet, lich_le"),
        ("B04", "PHÂN TÍCH", "Xu hướng, cùng kỳ, giờ × thứ, ngành, ABC–XYZ, lễ Tết, giỏ hàng, hết hàng, kiểu nhu cầu, mua sỉ", "H3_*, T3_*, facts_eda"),
        ("B05", "DỰ BÁO", "12 mô hình × 2 cấp, kiểm định trượt 12 tuần, Wilcoxon, DM, SHAP", "backtest_*, T4_*, facts_forecast"),
        ("B06", "TỒN KHO", "Dự báo 7 ngày, SS/ROP/EOQ/Min/Max, newsvendor, mô phỏng, cảnh báo", "chinh_sach_ton_kho, canh_bao"),
        ("B07", "BÁO CÁO & WEB", "Tổng hợp bảng, hình cho báo cáo; dữ liệu cho ứng dụng web", "reports/, app/")],
        columns=["Bước", "Tầng", "Việc làm", "Kết quả"]), "Các bước của quy trình dữ liệu", source="Nguồn: Em thiết kế.", widths=[1.3, 2.3, 8.5, 4], align_num=False)
    rep.p("Mọi bảng trung gian chứa thông tin giao dịch (tầng raw, staging) chỉ lưu trên máy và bị chặn khỏi kho mã bằng .gitignore; kho mã chỉ "
          "chứa mã nguồn, bảng tổng hợp và hình.")
    rep.h2("2.4. Làm sạch và kiểm soát chất lượng dữ liệu")
    rep.h3("2.4.1. Nguyên tắc chung")
    rep.p("Tầng raw giữ nguyên giá trị gốc. Mọi quy tắc làm sạch nằm ở tầng staging và **không xoá dòng** – mỗi quy tắc để lại một cột cờ "
          "(is_tra_hang, is_gv_bang_0, is_gv_sai_don_vi…) để có thể lần lại và đo ảnh hưởng của từng quy tắc. " + rep.next_table() + " tổng hợp 14 nhóm vấn đề.")
    qa = rd("T2_chat_luong_du_lieu")
    so_gv0 = int(qa.loc[qa["Vấn đề"] == "Giá vốn bằng 0", "Số dòng / ngày"].iloc[0])
    qa["Tỷ lệ"] = qa["Tỷ lệ"].map(lambda x: pct(x, 2) if pd.notna(x) else "–")
    qa["Số dòng / ngày"] = qa["Số dòng / ngày"].map(vn)
    qa.insert(0, "STT", range(1, len(qa) + 1))
    rep.table(qa[["STT", "Vấn đề", "Số dòng / ngày", "Tỷ lệ", "Cách xử lý"]], "Các vấn đề chất lượng dữ liệu và cách xử lý", widths=[1, 5, 2, 1.7, 6.3], font=10)
    rep.h3("2.4.2. Giá vốn bằng 0 và sai đơn vị")
    tg = fe["tang_gia_von"]; b = fe["bien"]
    rep.p(f"Có {vn(so_gv0)} dòng giá vốn bằng 0 với tổng doanh thu "
          f"{trieu(b['dt_dong_gv0'])} triệu đồng; nếu giữ nguyên, toàn bộ doanh thu này bị tính là lãi. Ví dụ điển hình là nước tinh khiết TH true water, "
          f"bánh mì Staff và canh chua hàu – đều là mã có giá vốn ở những lần bán khác. Ngược lại, {vn(b['so_dong_sai'])} dòng có giá vốn lớn hơn 3 lần "
          f"giá bán – ví dụ kẹo mút bán theo que 1.000 đ nhưng giá vốn ghi 52.920 đ đúng bằng giá cả túi 58 que, hoặc sữa Milo bán theo hộp nhưng giá vốn "
          f"ghi theo lốc. Các dòng này tạo khoản “lỗ giả” {trieu(-b['lo_gia_sai_don_vi'])} triệu đồng trên doanh thu chỉ {trieu(b['dt_dong_sai_don_vi'])} "
          f"triệu đồng. Cả hai trường hợp được thay bằng trung vị giá vốn hợp lệ của chính mã hàng, nếu không có thì theo tỷ lệ giá vốn/giá bán "
          f"trung vị của nhóm cấp 3. Sau khi sửa, biên lợi nhuận gộp chung từ {pct(b['bien_goc_chua_sua'])} (số liệu thô) về {pct(fe['tong_quan']['bien_ln'])}.")
    rep.h3("2.4.3. Chuẩn hoá cây nhóm hàng")
    rep.p("Cây nhóm hàng ba cấp của KiotViet có bốn loại lỗi: (i) nhóm nằm sai cấp hoặc đã xoá (“Gạo”, “Dưỡng Thể”, “Bánh{DEL}”, “chưa khai báo”); "
          "(ii) 13.041 dòng chỉ có 1–2 cấp; (iii) toàn bộ 14.849 dòng thuốc lá nằm trong ngành “Chăm sóc cá nhân > Gây Hại Sức Khỏe”; (iv) một số nhóm "
          "trùng nghĩa (“Mì ăn liền” và “Mì, bún, phở, cháo ăn liền”). Ba lỗi đầu được sửa bằng bảng ánh xạ; thuốc lá được tách thành ngành riêng vì "
          "có hành vi mua và biên khác hẳn; lỗi trùng nghĩa được giữ lại và xử lý khi đọc kết quả giỏ hàng (Mục 3.8).")
    rep.h3("2.4.4. Phân bổ giảm giá hoá đơn")
    rep.p("Giá bán trên mỗi dòng là giá trước giảm giá cấp hoá đơn. Doanh thu thực của mỗi dòng được tính bằng tiền hàng × (doanh thu hoá đơn ÷ "
          "tổng tiền hàng hoá đơn), tức phân bổ giảm giá theo tỷ trọng tiền hàng. Có 1.327 dòng thuộc hoá đơn có giảm giá.")
    rep.h3("2.4.5. Đối soát doanh thu")
    ds = rd("T2_doi_soat_thang")
    ds2 = pd.DataFrame({"Tháng": ds["thang_kv"], "Doanh thu KiotViet (đ)": ds["dt_kiotviet"].map(vn), "Doanh thu tính lại (đ)": ds["dt_tinh_lai"].map(vn),
                        "Chênh lệch (đ)": ds["chenh_lech_dt"].map(lambda x: vn(x, 1)), "Chênh lệch giá vốn gốc (đ)": ds["chenh_lech_gv"].map(lambda x: vn(x, 1))})
    rep.p("Doanh thu được tính lại từ cấp dòng rồi cộng lên tháng và so với tổng tháng của KiotViet (" + rep.next_table() + "). Chênh lệch lớn nhất chưa tới 20 đồng "
          "một tháng, do làm tròn khi phân bổ giảm giá; ở cấp hoá đơn, 100% hoá đơn khớp trong phạm vi 1 đồng. Giá vốn gốc cũng khớp với tổng giá "
          "vốn KiotViet (lệch dưới 150 đồng/tháng), chứng tỏ việc nạp dữ liệu không làm mất hay nhân đôi dòng nào.")
    rep.table(ds2, "Đối soát doanh thu theo tháng giữa KiotViet và dữ liệu đã làm sạch", font=10, note="Tháng 07/2025 bắt đầu từ ngày 15; tháng 08/2026 chỉ có 2 ngày.")
    rep.h3("2.4.6. Phân loại kênh giao dịch")
    k = rd("T2_kenh_ban", index_col=0)
    rep.p("Không phải dòng nào cũng phản ánh nhu cầu bán lẻ hằng ngày. Cột ghi chú của KiotViet trống hoàn toàn trong bộ dữ liệu mới, nên kênh được "
          "xác định bằng quy tắc định lượng: (1) **Trả hàng** – mã phiếu TH hoặc số lượng âm; (2) **Khuyến mại 0 đồng** – giá bán bằng 0 hoặc hàng tặng "
          f"khai trương; (3) **Đơn lớn** – hoá đơn từ {C.NGUONG_DON_LON_HD_SL} sản phẩm hoặc {vn(C.NGUONG_DON_LON_HD_TIEN)} đồng trở lên, hoặc có một dòng "
          f"từ {C.NGUONG_DON_LON_SL_DONG} sản phẩm và gấp {vn(C.HE_SO_DIEN_HINH)} lần mức mua điển hình của mã đó; (4) **Bán lẻ** – còn lại. "
          "Mức mua điển hình là trung vị số lượng của các lần bán *trước đó*, nên quy tắc không dùng thông tin tương lai.")
    k2 = pd.DataFrame({"Kênh": ["Bán lẻ", "Đơn lớn", "Khuyến mại 0 đồng", "Trả hàng"],
                       "Số hoá đơn": [vn(k.loc[i, "so_hd"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Tỷ trọng HĐ": [pct(k.loc[i, "ty_trong_hd"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Số lượng": [vn(k.loc[i, "so_luong"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Doanh thu (tr.đ)": [trieu(k.loc[i, "doanh_thu"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Tỷ trọng DT": [pct(k.loc[i, "ty_trong_dt"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Biên LN": [pct(k.loc[i, "bien_ln"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]]})
    rep.table(k2, "Phân loại kênh giao dịch", font=10, note="Một hoá đơn có thể chứa dòng thuộc hai kênh (ví dụ dòng hàng tặng trong hoá đơn bán lẻ).")
    rep.p(f"Đơn lớn chỉ chiếm {pct(k.loc['DON_LON','ty_trong_hd'])} số hoá đơn nhưng tới {pct(k.loc['DON_LON','so_luong'] / k.loc[['BAN_LE','DON_LON'],'so_luong'].sum())} "
          "số lượng bán ra. Nếu giữ chung với bán lẻ, các đơn này tạo những đỉnh giả mà mô hình không thể và không nên học theo. Vì vậy mô hình dự "
          "báo chỉ dùng kênh bán lẻ, còn kênh đơn lớn được phân tích riêng ở Mục 3.2 và 3.11.")
    rep.h3("2.4.7. Bảo mật, ẩn danh và tính tái lập")
    rep.bullets(["Tên 11 nhân viên được thay bằng mã NV01–NV11 ngay ở tầng raw, theo thứ tự lần xuất hiện đầu tiên nên mã ổn định giữa các lần chạy.",
                 "Tệp Excel gốc và các tệp parquet không đưa lên kho mã; ứng dụng web chỉ đọc bảng đã tổng hợp.",
                 f"Tệp nguồn được băm SHA-256 ({meta['sha256'][:16]}…) và lưu cùng số dòng, khoảng thời gian để biết kết quả ứng với phiên bản dữ liệu nào.",
                 "Toàn bộ quy trình chạy lại bằng một lệnh (src/run_all.py); hạt giống ngẫu nhiên cố định (42) nên kết quả lần nào cũng giống nhau."])
    rep.h2("Tổng kết Chương 2")
    rep.p("Chương 2 đã xây dựng quy trình dữ liệu bảy bước, xử lý 14 nhóm vấn đề chất lượng (nổi bật là giá vốn bằng 0, giá vốn sai đơn vị và thuốc "
          "lá sai ngành), đối soát khớp với KiotViet và tách bốn kênh giao dịch. Đây là câu trả lời cho câu hỏi nghiên cứu thứ nhất và là nền tảng "
          "cho phân tích ở Chương 3 và mô hình ở Chương 4.")


# ============================== CHƯƠNG 4 ==============================
def chuong4(rep, fe):
    t = fe["tong_quan"]; ck = fe["cung_ky"]; pr = fe["phan_ra"]; g = fe["gio_thu"]; b = fe["bien"]; a = fe["abc"]; tet = fe["tet"]
    rep.h1("CHƯƠNG 3: KẾT QUẢ PHÂN TÍCH KINH DOANH")
    rep.p("Chương này trình bày kết quả phân tích trên dữ liệu đã làm sạch. Với quyết định vận hành (nhập bao nhiêu, xếp ca), báo cáo dùng số "
          "lượng và số hoá đơn; với quyết định tài chính (định giá, chọn nhóm hàng), báo cáo dùng doanh thu và lợi nhuận. Các chỉ số theo thời "
          "gian luôn tính trên **số ngày mở cửa** vì tháng 07/2025 bắt đầu từ ngày 15, tháng 02/2026 nghỉ Tết 7 ngày và tháng 08/2026 chỉ có 2 ngày.")
    # 4.1
    rep.h2("3.1. Xu hướng doanh thu, lượng khách và biên lợi nhuận")
    rep.figure(FIG / "H3_1_doanh_thu_thang.png", "Doanh thu trung bình mỗi ngày mở cửa theo tháng và kênh bán")
    m = rd("T3_chi_so_thang")
    m2 = pd.DataFrame({"Tháng": pd.to_datetime(m["thang"]).dt.strftime("%m/%Y"), "Ngày mở": m["ngay_mo"],
                       "DT bán lẻ/ngày (tr.đ)": (m["dt_le_ngay"] / 1e6).map(lambda x: vn(x, 2)), "HĐ bán lẻ/ngày": m["hd_le_ngay"].map(lambda x: vn(x, 1)),
                       "Giá trị HĐ (nghìn đ)": (m["aov_le"] / 1e3).map(lambda x: vn(x, 1)), "Biên bán lẻ": m["bien_le"].map(pct),
                       "DT đơn lớn/ngày (tr.đ)": (m["dt_si_ngay"] / 1e6).map(lambda x: vn(x, 2))})
    rep.table(m2, "Chỉ số bán lẻ theo tháng", font=10)
    th = fe["thang"]
    rep.p(f"Doanh thu bán lẻ tăng mạnh từ tháng 11/2025, đạt đỉnh {vn(th['dt_le_ngay_max']/1e6,1)} triệu đồng/ngày trong tháng 02/2026 (mùa Tết), "
          f"rồi giảm dần còn khoảng 14,5 triệu đồng/ngày trong tháng 07/2026. Số hoá đơn bán lẻ cao nhất vào tháng {pd.Period(th['hd_le_ngay_max_thang']).strftime('%m/%Y')} "
          f"({vn(th['hd_le_ngay_max'])} hoá đơn/ngày) và thấp nhất vào tháng {pd.Period(th['hd_le_ngay_min_thang']).strftime('%m/%Y')} ({vn(th['hd_le_ngay_min'])} hoá đơn/ngày). "
          f"Biên lợi nhuận bán lẻ dao động mạnh: cao nhất {pct(th['bien_le_max'])} (tháng {pd.Period(th['bien_le_max_thang']).strftime('%m/%Y')}) và thấp nhất "
          f"{pct(th['bien_le_min'])} (tháng {pd.Period(th['bien_le_min_thang']).strftime('%m/%Y')}). Biên tụt sâu trong tháng 01–04/2026 chủ yếu do ngành thực phẩm khô, "
          "đông mát và dầu ăn có nhiều dòng giá vốn cao hơn giá bán (Mục 3.5).")
    rep.figure(FIG / "H3_2_khach_aov_tuan.png", "Lượng khách bán lẻ và giá trị mỗi hoá đơn theo tuần")
    rep.p(f"Để biết doanh thu thay đổi vì số khách hay vì mức chi tiêu, doanh thu được phân rã thành số hoá đơn × giá trị mỗi hoá đơn. So sánh "
          f"giai đoạn 08–12/2025 với 03–07/2026 (bỏ hai tháng Tết), số hoá đơn bán lẻ giảm từ {vn(pr['hd_h1'])} xuống {vn(pr['hd_h2'])} hoá đơn/ngày "
          f"({pct(pr['hd_h2']/pr['hd_h1']-1)}), trong khi giá trị mỗi hoá đơn gần như không đổi ({vn(pr['aov_h1']/1e3,1)} so với {vn(pr['aov_h2']/1e3,1)} nghìn đồng). "
          f"Như vậy **doanh thu giảm vì có ít khách hơn chứ không phải khách mua ít đi**. Sụt giảm diễn ra đều ở mọi khung giờ (sáng "
          f"{pct(fe['khung_gio_thay_doi']['Sáng 6–11h'])}, tối {pct(fe['khung_gio_thay_doi']['Tối 17–23h'])}), gợi ý nguyên nhân mang tính tổng thể như "
          "cạnh tranh mới quanh khu vực hoặc thay đổi dân cư, cần chủ cửa hàng xác nhận.")
    cky = rd("T3_cung_ky")
    cky2 = pd.DataFrame({"Chỉ tiêu": cky["Chỉ tiêu"], "15/07–02/08/2025": cky.iloc[:, 1].map(lambda x: vn(x, 1)),
                         "15/07–02/08/2026": cky.iloc[:, 2].map(lambda x: vn(x, 1)), "Thay đổi": cky["Thay đổi"].map(pct)})
    rep.p("Nhờ dữ liệu dài hơn 12 tháng, lần đầu tiên có thể so sánh **cùng kỳ** trên cùng 19 ngày của hai năm (" + rep.next_table() + ") – cách so sánh loại bỏ được ảnh hưởng mùa vụ.", indent=True)
    rep.table(cky2, "So sánh cùng kỳ 15/07–02/08 năm 2025 và 2026", widths=[7, 3, 3, 2.5])
    rep.p(f"Cùng kỳ năm nay, số hoá đơn bán lẻ giảm {pct(-ck['Hoá đơn bán lẻ / ngày'])} nhưng giá trị mỗi hoá đơn tăng {pct(ck['Giá trị mỗi hoá đơn bán lẻ (nghìn đ)'])}, "
          f"nên doanh thu bán lẻ chỉ giảm {pct(-ck['Doanh thu bán lẻ / ngày (triệu đ)'])}. Doanh thu đơn lớn tăng {pct(ck['Doanh thu đơn lớn / ngày (triệu đ)'])}, "
          "cho thấy cửa hàng đang dịch chuyển dần sang phục vụ khách mua số lượng lớn.")
    # 4.2 kênh
    k = fe["kenh"]; dl = fe["don_lon"]
    rep.h2("3.2. Hai kênh bán: bán lẻ và đơn lớn")
    rep.figure(FIG / "H3_3_phan_phoi_hoa_don.png", "Phân phối giá trị hoá đơn theo kênh")
    rep.p(f"Giá trị hoá đơn bán lẻ có phân phối lệch phải rất mạnh: trung bình {vn(t['aov_ban_le'])} đồng nhưng trung vị chỉ {vn(t['aov_ban_le_tv'])} đồng, "
          f"mỗi hoá đơn có {vn(t['so_dong_tb_hd'],1)} dòng hàng. Cửa hàng có {vn(dl['so_don'])} đơn lớn (trung bình {vn(dl['don_thang_tb'])} đơn/tháng), trung vị "
          f"{vn(dl['dt_tv'])} đồng và {vn(dl['sl_tv'])} sản phẩm mỗi đơn, đơn lớn nhất {vn(dl['dt_max']/1e6,1)} triệu đồng. Kênh này đóng góp "
          f"{pct(k['DON_LON']['ty_trong_dt'])} doanh thu với biên {pct(k['DON_LON']['bien_ln'])}, thấp hơn bán lẻ ({pct(k['BAN_LE']['bien_ln'])}). "
          "Đơn lớn xuất hiện không đều (Hình 3.1), nên cần được quản lý như một kênh riêng với chính sách giá và dự phòng hàng riêng.")
    # 4.3 giờ thứ
    rep.h2("3.3. Mẫu hình theo giờ và thứ trong tuần")
    rep.figure(FIG / "H3_4_gio_thu.png", "Số hoá đơn bán lẻ trung bình theo giờ và thứ trong tuần")
    rep.p(f"Cửa hàng đông khách nhất lúc {g['gio_dinh']}h với {vn(g['hd_gio_dinh'],1)} hoá đơn/giờ; khung 17h–21h chiếm {pct(g['ty_trong_17_21'])} tổng số hoá đơn bán lẻ. "
          f"Buổi sáng có đỉnh phụ lúc 8h và 11h. {g['thu_cao']} là ngày đông nhất ({vn(g['hd_thu_cao'])} hoá đơn), {g['thu_thap']} vắng nhất ({vn(g['hd_thu_thap'])} hoá đơn).")
    tai = rd("T3_tai_nhan_vien_theo_gio")
    tai = tai[tai.gio.between(7, 22)]
    rep.p(f"Kết hợp số hoá đơn với số nhân viên có giao dịch trong từng giờ, tải mỗi nhân viên cao nhất lúc {g['hd_moi_nv_max_gio']}h "
          f"({vn(g['hd_moi_nv_max'],1)} hoá đơn/nhân viên/giờ), gấp khoảng 1,5 lần khung 8h–15h ({vn(tai[tai.gio.between(8,15)]['hd_moi_nv'].mean(),1)}). "
          "Cửa hàng nên tăng thêm một người đứng quầy trong khung 16h–20h, và dùng khung 13h–15h để nhận hàng, kiểm kho, sắp xếp kệ.")
    # 4.4 ngành
    rep.h2("3.4. Cơ cấu ngành hàng")
    ng = rd("T3_nganh")
    ng2 = pd.DataFrame({"Ngành": ng["nganh"], "Số mã": ng["so_ma"], "Doanh thu (tr.đ)": ng["dt"].map(trieu), "Tỷ trọng": ng["ty_trong_dt"].map(pct),
                        "Lợi nhuận (tr.đ)": ng["ln"].map(trieu), "Biên LN": ng["bien"].map(pct)})
    rep.table(ng2, "Doanh thu và biên lợi nhuận theo ngành hàng (bán lẻ + đơn lớn)", font=10)
    nt = b["nganh_top"]
    rep.p(f"Đồ uống ({pct(nt['Đồ uống']['ty_trong_dt'])}) và bánh kẹo, snack ({pct(nt['Bánh, kẹo, snack']['ty_trong_dt'])}) là hai trụ cột doanh thu với biên quanh 12%. "
          "Hai ngành lớn tiếp theo – dầu ăn, gia vị và sữa – lại có biên rất thấp (dưới 5%), trong khi thực phẩm đông mát, nhà cửa đời sống và chăm sóc cá nhân "
          "có biên 13–16%. Thuốc lá chỉ có 17 mã nhưng chiếm 6,5% doanh thu và kéo khách vào cửa hàng (Mục 3.8).")
    # 4.5 biên
    rep.h2("3.5. Ma trận doanh thu × biên lợi nhuận và các nhóm hàng thua lỗ")
    rep.figure(FIG / "H3_5_ma_tran_bien.png", "Ma trận doanh thu × biên lợi nhuận của nhóm hàng cấp 2", width=15)
    o = rd("T3_o_ma_tran")
    o2 = pd.DataFrame({"Ô": o["o"], "Số nhóm": o["so_nhom"], "Doanh thu (tr.đ)": o["dt"].map(trieu), "Tỷ trọng DT": o["ty_trong_dt"].map(pct),
                       "Biên LN": o["bien"].map(pct)})
    rep.table(o2, "Phân nhóm hàng cấp 2 theo ma trận doanh thu × biên lợi nhuận",
              note=f"Đường chia: doanh thu trung vị giữa các nhóm ({trieu(b['dt_tv_nhom2'])} triệu đồng) và biên chung của cửa hàng ({pct(b['bien_chung'])}).")
    rep.p(f"{o.set_index('o').loc['Ngôi sao','so_nhom']} nhóm “ngôi sao” (nước ngọt, snack, bánh, kẹo, thực phẩm chế biến sẵn…) tạo "
          f"{pct(o.set_index('o').loc['Ngôi sao','ty_trong_dt'])} doanh thu với biên {pct(o.set_index('o').loc['Ngôi sao','bien'])} – đây là các nhóm tuyệt đối không được để hết hàng. "
          f"{o.set_index('o').loc['Lời mỏng – bán nhiều','so_nhom']} nhóm “lời mỏng” (thuốc lá, sữa nước, gia vị, giặt giũ, trà…) chiếm "
          f"{pct(o.set_index('o').loc['Lời mỏng – bán nhiều','ty_trong_dt'])} doanh thu nhưng biên chỉ {pct(o.set_index('o').loc['Lời mỏng – bán nhiều','bien'])}, cần rà lại giá bán. "
          f"Có {b['so_nhom_lo']} nhóm đang lỗ: " + "; ".join(f"{r['nhom2']} ({pct(r['bien'])}, lỗ {trieu(-r['ln'])} tr.đ)" for r in b["nhom_lo"]) + ".")
    tgv = rd("T3_tang_gia_von")
    tgv2 = pd.DataFrame({"Tỷ số giá vốn / giá bán thực": tgv["tang"], "Số dòng": tgv["so_dong"].map(vn), "Doanh thu (tr.đ)": tgv["dt"].map(trieu),
                         "Tỷ trọng DT": tgv["ty_trong_dt"].map(pct), "Lợi nhuận (tr.đ)": tgv["ln"].map(trieu)})
    rep.p("Khi xem chi tiết các mã lỗ, em nhận thấy phần lớn khoản lỗ không đến từ việc bán dưới giá vốn một chút (xả hàng cận hạn) mà từ các "
          "dòng có giá vốn **cao gấp 1,5–3 lần giá bán** – mức mà một cửa hàng tạp hoá gần như không bao giờ chủ động bán. " + rep.next_table() + " phân tầng toàn bộ "
          "dòng bán lẻ theo tỷ số này.")
    rep.table(tgv2, "Phân tầng dòng bán lẻ theo tỷ số giá vốn / giá bán thực", widths=[6.5, 2, 2.6, 2.2, 2.7])
    tg = fe["tang_gia_von"]
    lo = rd("T3_ma_hang_lo_nhieu_nhat", dtype={"ma_hang": str}).head(8)
    lo2 = pd.DataFrame({"Mã hàng": lo["ten_hang"].str.slice(0, 48), "Nhóm cấp 2": lo["nhom2"], "Doanh thu (tr.đ)": lo["dt"].map(lambda x: trieu(x, 2)),
                        "Lợi nhuận (tr.đ)": lo["ln"].map(lambda x: trieu(x, 2)), "Biên": lo["bien"].map(pct)})
    rep.table(lo2, "Tám mã hàng lỗ nhiều nhất trong kỳ", font=10)
    rep.p(f"Tầng 1,5–3,0 lần chỉ chiếm {pct(tg['bang']['1,5–3,0 (nghi sai giá vốn)']['ty_trong_dt'])} doanh thu nhưng gây lỗ {trieu(-tg['lo_nghi_sai'])} triệu đồng. "
          "Các ví dụ điển hình: dầu đậu nành HASUKOOK can 5L bán 200 nghìn đồng nhưng giá vốn ghi gần 280 nghìn đồng; Lipton Icetea chanh lỗ gần 90%; "
          "rong biển ăn liền, nước giặt Zesty Clean 3,2 kg lỗ 10–70%. Khả năng cao giá vốn bị ghi theo thùng/lốc hoặc giá nhập cũ chưa cập nhật. "
          f"Nếu loại tầng này, biên lợi nhuận gộp thực của cửa hàng là **{pct(tg['bien_neu_bo_nghi'])}** thay vì {pct(t['bien_ln'])}. Đây là việc cửa hàng "
          "có thể làm ngay: đối chiếu giá vốn của khoảng 40 mã này với hoá đơn nhập, sửa trên KiotViet và điều chỉnh giá bán nếu giá nhập thật đã tăng.")
    # 4.6 ABC-XYZ
    rep.h2("3.6. Phân loại ABC – XYZ theo mã hàng")
    rep.figure(FIG / "H3_6_abc_xyz.png", "Đường cong Pareto doanh thu bán lẻ và ma trận ABC – XYZ")
    ab = rd("T3_abc")
    ab2 = pd.DataFrame({"Nhóm": ab["abc"], "Số mã": ab["so_ma"].map(vn), "Tỷ trọng mã": ab["ty_trong_ma"].map(pct), "Doanh thu (tr.đ)": ab["dt"].map(trieu),
                        "Tỷ trọng DT": ab["ty_trong_dt"].map(pct), "Trung vị % ngày có bán": ab["ngay_tv"].map(pct)})
    rep.table(ab2, "Kết quả phân loại ABC theo doanh thu bán lẻ")
    rep.p(f"{vn(a['a']['A']['so_ma'])} mã nhóm A ({pct(a['a']['A']['ty_trong_ma'])} số mã) tạo 80% doanh thu bán lẻ, phù hợp nguyên lý Pareto. Nhưng ngay "
          f"cả nhóm A, trung vị mỗi mã chỉ có bán ở {pct(a['a']['A']['ngay_tv'])} số ngày; {pct(a['ty_le_ma_duoi_10pct_ngay'])} số mã có bán dưới 10% số ngày "
          f"và chỉ {a['so_ma_tren_50pct_ngay']} mã bán ở từ một nửa số ngày trở lên. Theo XYZ, chỉ {a['ax_so_ma']} mã thuộc ô AX (đều), còn "
          f"{vn(a['az_so_ma'])} mã AZ chiếm {pct(a['az_dt'])} doanh thu. Hệ quả: (i) dự báo từng mã sẽ có sai số rất lớn, nên kế hoạch nhập hàng nên "
          "lập ở cấp nhóm cấp 3 rồi phân bổ xuống mã; (ii) tồn kho an toàn của nhóm A phải đủ lớn để bù cho biến động, và mức phục vụ được đặt theo "
          "ABC (A 98%, B 95%, C 90%). Mười mã doanh thu cao nhất gồm " + ", ".join(a["top_ma"][:6]) + ".")
    # 4.7 lễ Tết
    rep.h2("3.7. Ảnh hưởng của Tết và các dịp lễ")
    rep.figure(FIG / "H3_7_tet.png", "Doanh thu bán lẻ theo ngày quanh Tết Bính Ngọ 2026")
    tn = rd("T3_he_so_tet_nganh")
    tn2 = pd.DataFrame({"Ngành": tn["nganh"], "Hệ số SL 14 ngày trước Tết": tn["hs_sl_truoc"].map(lambda x: vn(x, 2)),
                        "Hệ số DT 14 ngày trước Tết": tn["hs_dt_truoc"].map(lambda x: vn(x, 2)), "Hệ số SL 10 ngày sau mùng 1": tn["hs_sl_sau"].map(lambda x: vn(x, 2)),
                        "Tỷ trọng DT": tn["ty_trong_dt"].map(pct)})
    rep.table(tn2, "Hệ số Tết theo ngành hàng", font=10, note="Hệ số = TB mỗi ngày mở cửa trong giai đoạn ÷ TB ngày thường ngoài vùng −30/+20 ngày quanh Tết (mùng 1 là 17/02/2026).")
    rep.p(f"Trong 14 ngày trước Tết, doanh thu bán lẻ toàn cửa hàng tăng {vn(tet['hs_dt_truoc'],2)} lần nhưng số lượng chỉ tăng {vn(tet['hs_sl_truoc'],2)} lần: "
          "khách mua món giá trị cao hơn (thùng nước, hộp bánh kẹo, quà biếu) chứ không mua nhiều món hơn hẳn. Đồ uống, bánh kẹo và thực phẩm khô tăng "
          "mạnh nhất theo doanh thu (khoảng 1,6 lần). Sau mùng 1, số lượng còn {:} lần mức thường. Vì vậy, nếu nhập hàng Tết theo hệ số doanh thu, "
          "cửa hàng sẽ nhập dư khoảng 40% so với nhu cầu tính theo số lượng – lớp điều chỉnh lễ trong dự báo phải dùng hệ số số lượng.".format(vn(tet['hs_sl_sau'], 2)))
    rep.figure(FIG / "H3_8_he_so_le.png", "Hệ số bán lẻ trong cửa sổ các dịp lễ so với ngày thường")
    hs = rd("T3_he_so_le")
    rep.p(f"Áp dụng cách tính hệ số lễ có cửa sổ ảnh hưởng và co hệ số về 1 (Mục 1.6) cho {tet['so_dip']} dịp lễ Dương và Âm lịch trong kỳ dữ liệu "
          "cho kết quả khác với trực giác: phần lớn dịp lễ làm **giảm** lượng bán của cửa hàng (Rằm tháng Giêng, Tết Đoan Ngọ, Trung thu, Vu Lan giảm "
          "20–30%), có lẽ vì khách trong khu vực về quê hoặc mua đồ lễ ở chợ. Chỉ có ông Công ông Táo (×1,21), Giáng sinh (×1,18) và 8/3 (×1,09) làm "
          "tăng số lượng. Vì mỗi dịp mới thấy một lần, hệ số dùng cho dự báo được co về 1 một nửa (ví dụ Trung thu dùng ×0,89 thay vì ×0,78).")
    # 4.8 giỏ hàng
    gh = fe["gio_hang"]
    rep.h2("3.8. Phân tích giỏ hàng")
    lu = rd("T3_luat_ket_hop").head(12)
    lu2 = pd.DataFrame({"Tiền đề (A)": lu["A"], "Kết luận (B)": lu["B"], "Hỗ trợ": lu["support"].map(lambda x: pct(x, 2)),
                        "Tin cậy": lu["confidence"].map(pct), "Lift": lu["lift"].map(lambda x: vn(x, 2)), "Số HĐ": lu["so_hd"].map(vn)})
    rep.p(f"FP-Growth được chạy trên {vn(gh['so_hd'])} hoá đơn bán lẻ có từ hai nhóm cấp 3 trở lên ({pct(gh['ty_le_hd_nhieu_nhom'])} số hoá đơn bán lẻ), "
          f"với độ hỗ trợ tối thiểu 1% và lift tối thiểu 1,2; các dòng bán dưới 95% giá phổ biến bị loại để luật phản ánh thói quen tự nhiên thay vì "
          f"khuyến mãi. Kết quả có {gh['so_luat']} cặp luật (" + rep.next_table() + ").")
    rep.table(lu2, "Các luật kết hợp có lift cao nhất (nhóm hàng cấp 3)", font=10)
    rep.p("Kết quả cần đọc cẩn thận. Ba luật có lift cao nhất thực chất là cùng một loại hàng bị tách thành hai nhóm trên KiotViet (“Mì ăn liền” và "
          "“Mì, bún, phở, cháo ăn liền”; “Kẹo Tổng Hợp” và “Kẹo”; “Snack Bim bim” và “Snack các loại”) – bằng chứng nữa cho việc cần chuẩn hoá cây "
          "nhóm hàng. Các luật khác loại có ý nghĩa kinh doanh: **thuốc lá → nước giải khát** có độ hỗ trợ lớn nhất (4.368 hoá đơn, tin cậy 57%); "
          "**mì gói ↔ xúc xích, lạp xưởng ăn liền** (1.301 hoá đơn, lift 1,8); **cà phê lon → nước giải khát**; **sữa tươi → bánh** (863 hoá đơn). "
          "Khuyến nghị: đặt tủ nước gần quầy thuốc lá – thu ngân; trưng bày combo “bữa nhanh” mì + xúc xích; combo sữa + bánh cho bữa sáng.")
    # 4.9 hết hàng
    hh = fe["het_hang"]
    rep.h2("3.9. Dấu hiệu hết hàng")
    rep.p("Dữ liệu không có tồn kho, nên hết hàng được suy ra từ chuỗi ngày không bán bất thường. Với một mã có bán ở tỷ lệ p số ngày mở cửa (chỉ xét "
          "mã có p ≥ 15% và ít nhất 20 ngày có bán), xác suất ngẫu nhiên gặp L ngày liên tiếp không bán là (1 − p)^L. Một chuỗi từ 7 ngày trở lên có "
          "xác suất dưới 0,1% được đánh dấu là nghi hết hàng.")
    hht = rd("T3_nghi_het_hang", dtype={"ma_hang": str}).head(8)
    hht2 = pd.DataFrame({"Mã hàng": hht["ten"].str.slice(0, 42), "ABC": hht["abc"], "Từ ngày": pd.to_datetime(hht["tu"]).dt.strftime("%d/%m/%y"),
                         "Đến ngày": pd.to_datetime(hht["den"]).dt.strftime("%d/%m/%y"), "Số ngày": hht["so_ngay"], "% ngày có bán": hht["p_ngay_co_ban"].map(pct),
                         "DT mất ước tính (tr.đ)": hht["dt_mat_uoc_tinh"].map(lambda x: trieu(x, 1))})
    rep.table(hht2, "Các giai đoạn nghi hết hàng có doanh thu bị mất ước tính lớn nhất", font=10)
    rep.p(f"Trong {hh['so_ma_ban_deu']} mã bán đều, {hh['so_ma_co_giai_doan']} mã có ít nhất một giai đoạn nghi hết hàng ({vn(hh['so_giai_doan'])} giai đoạn), "
          f"trong đó {hh['so_ma_A_co_giai_doan']} mã nhóm A; {hh['so_ma_ngung_cuoi_ky']} mã không bán tới tận cuối kỳ (đang hết hàng hoặc đã ngừng kinh doanh). "
          f"Doanh thu bị mất ước tính (cận trên, giả định nhu cầu không chuyển sang mã khác) khoảng {trieu(hh['dt_mat_uoc_tinh'] / 1e3, 2)} tỷ đồng. "
          "Con số này là cận trên vì khách thường mua mã thay thế trong cùng nhóm, và hàng theo mùa (vải thiều, kem) hay hàng ngừng kinh doanh cũng có "
          "biểu hiện giống hệt. Danh sách được đưa vào bảng cảnh báo (Mục 4.8) để chủ cửa hàng xác nhận từng trường hợp.")
    # 4.10 kiểu nhu cầu
    rep.h2("3.10. Khám phá dữ liệu phục vụ mô hình dự báo")
    rep.figure(FIG / "H3_9_syntetos_boylan.png", "Phân loại kiểu nhu cầu Syntetos–Boylan của nhóm hàng cấp 3", width=13)
    kn3 = rd("T3_kieu_nhu_cau_nhom3"); knm = rd("T3_kieu_nhu_cau_ma_hang").set_index("kieu")
    kk = pd.DataFrame({"Kiểu nhu cầu": kn3["kieu"], "Số nhóm cấp 3": kn3["so"], "Tỷ trọng SL (nhóm)": kn3["ty_trong_sl"].map(pct),
                       "Số mã hàng": kn3["kieu"].map(knm["so"]).fillna(0).astype(int), "Tỷ trọng SL (mã)": kn3["kieu"].map(knm["ty_trong_sl"]).map(pct)})
    rep.table(kk, "Kết quả phân loại kiểu nhu cầu ở cấp nhóm hàng cấp 3 và cấp mã hàng")
    rep.p("Ở cấp mã hàng không có mã nào thuộc kiểu đều, và gần như toàn bộ sản lượng thuộc kiểu gián đoạn hoặc cục. Khi gộp lên nhóm cấp 3, 10 nhóm "
          "đều (nước giải khát, thuốc lá, bia…) chiếm hơn một nửa sản lượng, 29 nhóm thất thường chiếm khoảng 29%. Ba hệ quả cho thiết kế mô hình: "
          "(i) phải thử các phương pháp dành cho nhu cầu gián đoạn; (ii) sai số tổng phụ thuộc chủ yếu vào nhóm đều và thất thường; (iii) các chuỗi "
          "“chưa đủ dữ liệu” cần nhãn riêng để người dùng không tin nhầm vào dự báo.")
    # 4.11 mua sỉ
    ms = fe["mua_si"]
    rep.h2("3.11. Mặt hàng hay được mua sỉ")
    mm = rd("T3_mua_si_muc").set_index("muc").reindex(["Thường xuyên", "Thỉnh thoảng", "Một lần"]).reset_index()
    mm2 = pd.DataFrame({"Mức": mm["muc"], "Số mã": mm["so_ma"], "Số lần mua sỉ": mm["so_lan"].map(vn), "Doanh thu sỉ (tr.đ)": mm["dt"].map(trieu),
                        "Tỷ trọng DT sỉ": mm["ty_trong_dt_si"].map(pct)})
    rep.p(f"Mỗi mã hàng trong một đơn lớn được tính là một lần mua sỉ. Mã có đơn sỉ ở ít nhất một nửa số tháng ({int(np.ceil(ms['so_thang']/2))}/{ms['so_thang']} tháng) "
          "được xếp mức “thường xuyên”; từ hai lần trở lên là “thỉnh thoảng”; còn lại là “một lần”.")
    rep.table(mm2, "Phân mức các mã hàng được mua sỉ")
    si = rd("T3_mua_si", dtype={"ma_hang": str})
    si = si[si.muc == "Thường xuyên"].sort_values(["so_thang", "so_lan"], ascending=False).head(10)
    si2 = pd.DataFrame({"Mã hàng": si["ten"].str.slice(0, 44), "Số lần": si["so_lan"], "Số tháng": si["so_thang"], "SL trung vị/lần": si["sl_tv"].map(lambda x: vn(x, 0)),
                        "% SL qua sỉ": si["ty_le_qua_si"].map(pct), "Dự phòng": si["du_phong"].map(vn)})
    rep.table(si2, "Mười mã hàng được mua sỉ thường xuyên nhất", font=10)
    rep.p(f"Chỉ {ms['muc']['Thường xuyên']['so_ma']} mã được mua sỉ thường xuyên nhưng chiếm {pct(ms['muc']['Thường xuyên']['ty_trong_dt_si'])} doanh thu sỉ; "
          f"ở các mã này trung vị {pct(ms['ty_le_qua_si_tv_thuong_xuyen'])} số lượng bán ra đi qua kênh sỉ, nên nếu chỉ nhập theo dự báo bán lẻ thì rất dễ "
          f"thiếu hàng khi có đơn sỉ. Đề xuất giữ thêm lượng dự phòng bằng số lượng trung vị của một lần mua sỉ, cần khoảng "
          f"{trieu(ms['muc']['Thường xuyên']['von'], 1)} triệu đồng vốn. Kiểm chứng ngoài mẫu: chỉ dùng dữ liệu 07/2025–04/2026 để chọn mã, quy tắc chọn "
          f"{ms['oos_so_ma_chon']} mã ({trieu(ms['oos_von'],1)} triệu đồng dự phòng); trong 3 tháng sau, {ms['oos_so_ma_tai_phat']}/{ms['oos_so_ma_chon']} mã thật sự có "
          f"đơn sỉ trở lại, lượng dự phòng đáp ứng trọn {pct(ms['oos_ty_le_lan_du'])} số lần mua và {pct(ms['oos_ty_le_sl_du'])} số lượng sỉ của các mã này, "
          f"tương đương {pct(ms['oos_ty_trong_sl_si'])} tổng số lượng sỉ của giai đoạn kiểm chứng.")
    # 4.12 khuyến nghị
    rep.h2("3.12. Tổng hợp khuyến nghị kinh doanh")
    kn = pd.DataFrame([
        ("1", "Đối chiếu giá vốn ~40 mã có giá vốn 1,5–3 lần giá bán; sửa trên KiotViet", f"Lỗ {trieu(-tg['lo_nghi_sai'],0)} tr.đ; biên thực {pct(tg['bien_neu_bo_nghi'])}", "Rất cao"),
        ("2", "Rà giá bán nhóm dầu ăn, sữa chua, rong biển, nước giặt", "5 nhóm cấp 2 đang lỗ (Mục 3.5)", "Cao"),
        ("3", "Kiểm kho các mã nhóm A trong danh sách nghi hết hàng", f"{hh['so_ma_A_co_giai_doan']} mã A có giai đoạn nghi hết", "Cao"),
        ("4", "Áp dụng Min/Max cho mã A, B; giữ dự phòng cho mã hay mua sỉ", "Chương 4; Mục 3.11", "Cao"),
        ("5", "Tìm hiểu nguyên nhân lượng khách giảm; chương trình giữ chân khách quen", f"Hoá đơn/ngày {pct(-ck['Hoá đơn bán lẻ / ngày'])} so với cùng kỳ", "Trung bình"),
        ("6", "Tăng người đứng quầy 16h–20h; nhận hàng, kiểm kho 13h–15h", "Mục 3.3", "Trung bình"),
        ("7", "Bày tủ nước cạnh quầy thuốc lá; combo mì + xúc xích, sữa + bánh", "Mục 3.8", "Trung bình"),
        ("8", "Nhập hàng Tết theo hệ số số lượng, không theo doanh thu", f"SL ×{vn(tet['hs_sl_truoc'],2)} so với DT ×{vn(tet['hs_dt_truoc'],2)}", "Theo mùa"),
        ("9", "Chuẩn hoá cây nhóm hàng (gộp nhóm trùng, bổ sung cấp 3)", "Mục 2.4.3; 3.8", "Thấp")],
        columns=["STT", "Khuyến nghị", "Căn cứ", "Ưu tiên"])
    rep.table(kn, "Tổng hợp khuyến nghị cho cửa hàng", source="Nguồn: Em đề xuất dựa trên kết quả Chương 3.", widths=[1, 8, 5, 2], font=10, align_num=False)
    rep.h2("Tổng kết Chương 3")
    rep.p("Phân tích kinh doanh đã trả lời câu hỏi nghiên cứu thứ hai: doanh thu dựa vào hai kênh rất khác nhau; lượng khách bán lẻ đang giảm trong khi "
          "giá trị mỗi hoá đơn giữ vững; lợi nhuận bị bóp méo đáng kể bởi giá vốn sai; nhu cầu ở cấp mã hàng cực kỳ thưa và biến động, nhiều dịp lễ "
          "làm giảm chứ không tăng lượng bán; và một nhóm nhỏ mã hàng cần dự phòng cho khách sỉ. Các kết quả này là đầu vào trực tiếp cho Chương 4: "
          "kiểu nhu cầu, phân loại ABC để đặt mức phục vụ, lịch lễ và danh sách nghi hết hàng.")


# ============================== CHƯƠNG 5 ==============================
def chuong5(rep, fe, ff, fi, fs):
    n3, mh = ff["nhom3"], ff["ma_hang"]
    rep.h1("CHƯƠNG 4: MÔ HÌNH DỰ BÁO NHU CẦU, CHÍNH SÁCH TỒN KHO VÀ ỨNG DỤNG WEB")
    rep.h2("4.1. Thiết kế thực nghiệm")
    rep.h3("4.1.1. Đơn vị dự báo và biến mục tiêu")
    rep.p(f"Biến mục tiêu là **số lượng bán lẻ theo ngày** (đã loại đơn lớn, trả hàng, hàng tặng). Dự báo được thực hiện ở hai cấp: (i) {n3['so_chuoi']} nhóm "
          f"hàng cấp 3 – cấp lập kế hoạch nhập hàng; (ii) {vn(mh['so_chuoi'])} mã hàng nhóm A và B – cấp tính tồn kho an toàn. "
          "Chân trời dự báo 7 ngày (thứ Hai – Chủ nhật) khớp với chu kỳ nhập hàng hằng tuần. Ngày đóng cửa được "
          "để trống (không coi là bán 0) và không được chấm điểm.")
    rep.h3("4.1.2. Đặc trưng của LightGBM")
    rep.table(pd.DataFrame([
        ("Mức bán gần đây", "TB 7, 28, 56, 112 ngày; số bán ngày mốc cắt; TB cùng thứ 4 tuần", "Chỉ dữ liệu ≤ mốc cắt"),
        ("Độ thưa", "Tỷ lệ ngày có bán 28 ngày; số ngày từ lần bán cuối", "Nhận biết hàng gián đoạn, hàng đang hết"),
        ("Xu hướng", "TB7/TB56; lượng khách cửa hàng 7 ngày / 56 ngày", "Bắt được giai đoạn khách giảm"),
        ("Lịch", "Thứ trong tuần, ngày trong tháng, số ngày tới h, cờ cửa sổ lễ", "Lịch lễ Âm/Dương biết trước"),
        ("Định danh", "Mã chuỗi, ngành hàng, kiểu nhu cầu (biến phân loại)", "Mô hình toàn cục học chéo")],
        columns=["Nhóm đặc trưng", "Đặc trưng", "Ghi chú"]), "Các đặc trưng đầu vào của mô hình LightGBM", source="Nguồn: Em thiết kế.", align_num=False, font=10)
    rep.p("Mô hình được học lại ở mỗi mốc cắt với 450 cây, tốc độ học 0,04, 31 lá, lấy mẫu 80% dòng và 80% cột. Hai hàm mất mát được thử: Poisson "
          "(phù hợp dữ liệu đếm) và Tweedie với p = 1,3 (phù hợp dữ liệu nhiều số 0 có đuôi dài).")
    rep.h3("4.1.3. Thiết kế kiểm định")
    rep.figure(FIG / "H4_1_thiet_ke_kiem_dinh.png", "Thiết kế kiểm định trượt theo thời gian 12 tuần", source="Nguồn: Em thiết kế.")
    rep.p(f"Có 12 mốc cắt theo tuần, mốc đầu {pd.Timestamp(n3['goc_dau']):%d/%m/%Y}, mốc cuối {pd.Timestamp(n3['goc_cuoi']):%d/%m/%Y}. Bốn mốc đầu là giai đoạn "
          "**chọn mô hình**: ở cấp nhóm hàng, mô hình được chọn là mô hình có WAPE theo tuần thấp nhất trong các mô hình có |Bias| ≤ 10% "
          "(cấp mã hàng dùng RMSE ngày, giải thích ở Mục 4.4). Tám mốc sau là giai đoạn "
          "**chấm điểm**: kết quả ở đây không được dùng để chọn hay tinh chỉnh mô hình. Quy tắc chọn được cố định trước khi chạy để tránh "
          "thiên lệch do chọn mô hình sau khi đã biết kết quả.")
    # kết quả nhóm 3
    rep.h2("4.2. Kết quả so sánh mô hình ở cấp nhóm hàng cấp 3")
    d = pd.DataFrame(n3["diem"])
    def bang_diem(df, gd):
        x = df[df.giai_doan == gd].sort_values("WAPE_tuan")
        return pd.DataFrame({"Mô hình": x["mo_hinh"].map(TEN), "WAPE tuần": x["WAPE_tuan"].map(pct), "WAPE ngày": x["WAPE"].map(pct),
                             "MAE": x["MAE"].map(lambda v: vn(v, 2)), "RMSE": x["RMSE"].map(lambda v: vn(v, 2)), "MASE": x["MASE"].map(lambda v: vn(v, 3)),
                             "Bias": x["Bias"].map(pct), "R² tuần": x["R2_tuan"].map(lambda v: vn(v, 3))})
    rep.table(bang_diem(d, "chon"), "Sai số các mô hình ở giai đoạn chọn (4 tuần) – cấp nhóm hàng cấp 3", font=9.5)
    ch = n3["mo_hinh_chon"]; dc = d[d.giai_doan == "cham"].set_index("mo_hinh"); dch = d[d.giai_doan == "chon"].set_index("mo_hinh")
    rep.p(f"Ở giai đoạn chọn, {TEN(ch)} có WAPE theo tuần thấp nhất ({pct(dch.loc[ch,'WAPE_tuan'])}) với độ lệch {pct(dch.loc[ch,'Bias'])}, nên được chọn.")
    rep.table(bang_diem(d, "cham"), "Sai số các mô hình ở giai đoạn chấm điểm (8 tuần) – cấp nhóm hàng cấp 3", font=9.5)
    rep.figure(FIG / "H4_2_so_sanh_mo_hinh.png", "So sánh WAPE theo tuần của các mô hình trên 8 tuần chấm điểm")
    best = dc["WAPE_tuan"].idxmin()
    kd = n3["kiem_dinh_vs_MA28"]
    rep.p(f"Trên 8 tuần chấm điểm, mô hình được chọn đạt WAPE theo tuần {pct(dc.loc[ch,'WAPE_tuan'])}, thấp hơn cách nhẩm MA28 ({pct(dc.loc['MA28','WAPE_tuan'])}) "
          f"{vn((dc.loc['MA28','WAPE_tuan']-dc.loc[ch,'WAPE_tuan'])*100,1)} điểm phần trăm và có RMSE thấp hơn. Tuy nhiên, cần trình bày trung thực ba điểm: "
          f"(i) mô hình tốt nhất ở giai đoạn chấm điểm là {TEN(best)} ({pct(dc.loc[best,'WAPE_tuan'])}) chứ không phải mô hình được chọn – thứ hạng các mô hình "
          f"thay đổi giữa hai giai đoạn, nhắc rằng chênh lệch giữa các mô hình tốt là nhỏ; (ii) mọi mô hình đều dự báo cao hơn thực tế khoảng 4–10% vì "
          f"lượng khách giảm đúng trong giai đoạn chấm điểm (tháng 06–07/2026); (iii) kiểm định Wilcoxon trên {kd['so_chuoi']} nhóm hàng cho p = "
          f"{vn(kd['wilcoxon_p'],3)} và chỉ {pct(kd['ty_le_chuoi_tot_hon'])} số nhóm có sai số thấp hơn MA28; kiểm định Diebold–Mariano trên {kd['so_ngay_dm']} ngày "
          f"của tổng cửa hàng cho DM = {vn(kd['dm_stat'],2)}, p = {vn(kd['dm_p'],3)}. Nghĩa là ưu thế của mô hình đến chủ yếu từ một số nhóm bán nhiều và "
          "**chưa có ý nghĩa thống kê** ở mức 5%.")
    rep.figure(FIG / "H4_3_du_bao_tong.png", "Dự báo và thực tế tổng số lượng bán lẻ toàn cửa hàng trong 12 tuần kiểm định")
    # theo kiểu & cấp gộp
    rep.h2("4.3. Sai số theo kiểu nhu cầu và theo cấp gộp")
    tk = rd("T4_theo_kieu_nhom3")
    tk = tk.pivot_table(index="kieu", columns="mo_hinh", values="WAPE_tuan").reset_index()
    cols = [c for c in [ch, "LGBM_Poisson", "SES", "SBA", "MA28"] if c in tk.columns]
    tk2 = pd.DataFrame({"Kiểu nhu cầu": tk["kieu"]})
    for c in dict.fromkeys(cols):
        tk2[TEN(c)] = tk[c].map(pct)
    rep.table(tk2, "WAPE theo tuần trên 8 tuần chấm điểm, theo kiểu nhu cầu (cấp nhóm hàng cấp 3)", font=9.5)
    rep.p("Không có mô hình nào thắng ở mọi kiểu nhu cầu. Ở nhóm gián đoạn và cục, LightGBM và SES đều tốt hơn cách nhẩm 12–14 điểm phần trăm; "
          "SBA lại rất kém ở nhóm gián đoạn vì một số nhóm theo mùa (đồ thủ công Tết, trái cây theo mùa) đã ngừng bán nhưng Croston/SBA vẫn giữ "
          "mức dự báo cũ – đúng nhược điểm “lỗi thời” mà Teunter và cộng sự (2011) chỉ ra và TSB khắc phục. Ở nhóm đều và thất thường, SBA và SES "
          "lại tốt ngang hoặc hơn LightGBM. Điều này ủng hộ "
          "hướng định tuyến mô hình theo phân khúc (ví dụ dùng LightGBM cho nhóm gián đoạn/cục, SES cho nhóm đều), nhưng "
          "để tránh thiên lệch chọn mô hình, đề tài chỉ nêu đây là hướng cải tiến cần kiểm chứng trên dữ liệu mới.")
    cg = rd("T4_cap_gop").pivot_table(index="cap", columns="mo_hinh", values="WAPE_tuan").reindex(["Nhóm cấp 3", "Ngành hàng", "Toàn cửa hàng"]).reset_index()
    cg2 = pd.DataFrame({"Cấp gộp": cg["cap"]})
    for c in dict.fromkeys([ch, "LGBM_Poisson", "SBA", "MA28", "SMA_thu"]):
        if c in cg:
            cg2[TEN(c)] = cg[c].map(pct)
    rep.table(cg2, "WAPE theo tuần theo cấp gộp trên 8 tuần chấm điểm", font=9.5)
    rep.p("Sai số giảm mạnh khi gộp lên: từ khoảng 38% ở nhóm cấp 3 xuống khoảng 23% ở ngành và 11–16% ở toàn cửa hàng. Ở cấp toàn cửa hàng, các phương "
          "pháp đơn giản lại tốt ngang hoặc hơn LightGBM vì sai số của các nhóm triệt tiêu nhau, còn độ lệch dương chung của LightGBM thì cộng dồn. "
          "Do đó mô hình phù hợp nhất cho mục đích lập kế hoạch nhập hàng theo nhóm, không phải dự báo doanh thu tổng.")
    # mã hàng
    rep.h2("4.4. Kết quả ở cấp mã hàng nhóm A, B")
    dm = pd.DataFrame(mh["diem"])
    rep.table(bang_diem(dm, "cham"), "Sai số các mô hình ở giai đoạn chấm điểm – cấp mã hàng nhóm A, B", font=9.5)
    chm = mh["mo_hinh_chon"]; dmc = dm[dm.giai_doan == "cham"].set_index("mo_hinh")
    dmh = dm[dm.giai_doan == "chon"].set_index("mo_hinh")
    wape_pick = dmh[dmh.Bias.abs() <= C.NGUONG_BIAS_CHON]["WAPE_tuan"].idxmin()
    rep.p(f"Ở cấp mã hàng, mục đích của dự báo khác với cấp nhóm: nó cung cấp nhu cầu nền d và độ lệch chuẩn sai số ngày σ cho công thức tồn kho an "
          f"toàn. Vì vậy tiêu chí chọn ở cấp này là **RMSE theo ngày** (vẫn ràng buộc |Bias| ≤ 10% và chỉ dùng giai đoạn chọn). Cần nói rõ: nếu dùng "
          f"cùng tiêu chí WAPE theo tuần như cấp nhóm, mô hình được chọn sẽ là {TEN(wape_pick)}; mô hình này dự báo bằng 0 cho mọi mã không bán trong tuần "
          "trước, làm EOQ và nhu cầu nền bằng 0 ở nhiều mã nhóm B nên không dùng được cho chính sách tồn kho. Quyết định đổi tiêu chí được đưa ra sau "
          "khi thấy kết quả giai đoạn chọn nhưng không dựa vào giai đoạn chấm điểm.")
    rep.p(f"Sai số ở cấp mã hàng lớn hơn nhiều (WAPE theo tuần khoảng 75–80% với các mô hình tốt) – đúng như dự đoán từ phân tích ABC–XYZ. Mô hình được "
          f"chọn là {TEN(chm)} (WAPE tuần {pct(dmc.loc[chm,'WAPE_tuan'])}, RMSE {vn(dmc.loc[chm,'RMSE'],2)}, bias {pct(dmc.loc[chm,'Bias'])} ở giai đoạn chấm điểm). "
          "Các phương pháp Croston/SBA có độ lệch dương rõ ở cấp mã vì nhiều mã đang trong giai đoạn giảm bán; TSB khắc phục được một phần nhờ làm trơn "
          "xác suất có bán. Kết luận thực tiễn: dự báo cấp mã chỉ nên dùng để **ước lượng độ biến động (σ)** cho tồn kho an toàn và phân bổ kế hoạch "
          "nhóm xuống mã, không nên dùng như một con số chắc chắn.")
    # SHAP
    rep.h2("4.5. Giải thích mô hình")
    rep.figure(FIG / "H4_4_shap.png", "Mức ảnh hưởng trung bình của các đặc trưng trong LightGBM (|SHAP| trung bình)")
    vd = fs["vi_du"]
    rep.p("Ba đặc trưng ảnh hưởng mạnh nhất là trung bình 7 ngày gần nhất, mã nhóm hàng (mức bán riêng của từng nhóm) và số ngày kể từ lần bán cuối. "
          "Lượng khách 7 ngày so với 56 ngày cũng có đóng góp – mô hình đã “cảm nhận” được giai đoạn khách giảm. Các đặc trưng lịch (thứ, lễ) có ảnh "
          f"hưởng nhỏ hơn vì dữ liệu ngày đã được tính sẵn hệ số thứ. Ví dụ với nhóm {vd['nhom']} ngày {pd.Timestamp(vd['ngay']):%d/%m/%Y}, dự báo "
          f"{vn(vd['pred'],0)} sản phẩm chủ yếu do mức bán 7 ngày gần nhất (đóng góp {vn(list(vd['top'].values())[0],2)} trên thang log) và đặc tính riêng của nhóm.")
    # tồn kho
    rep.h2("4.6. Từ dự báo đến chính sách tồn kho")
    rep.h3("4.6.1. Tham số")
    rep.p(f"Chính sách được tính cho {vn(fi['so_ma'])} mã nhóm A, B với các tham số ở {rep.next_table()}. Vì dữ liệu không có thời gian giao hàng và chi phí đặt hàng "
          "thật, hai tham số này là giả định có ghi rõ và được phân tích độ nhạy.")
    rep.table(pd.DataFrame([("Nhu cầu ngày d", "Dự báo 7 ngày tới ÷ 7 (mô hình đã chọn, học lại trên toàn bộ dữ liệu)", "B06"),
                            ("σ", "Độ lệch chuẩn sai số dự báo ngày của từng mã trên 12 tuần kiểm định", "B05"),
                            ("Mức phục vụ / Z", "A: 98% (Z = 2,054); B: 95% (1,645); C: 90% (1,282)", "Silver và cộng sự (2017)"),
                            ("Thời gian chờ hàng L", f"{C.LEAD_TIME_MAC_DINH} ngày (độ nhạy 1 và 7 ngày)", "Giả định"),
                            ("Chi phí đặt hàng S", f"{vn(C.CHI_PHI_DAT_HANG)} đ/lần (độ nhạy 15.000 – 60.000 đ)", "Giả định"),
                            ("Chi phí lưu kho H", f"{pct(C.TY_LE_CHI_PHI_LUU,0)} giá vốn/năm", "Silver và cộng sự (2017)"),
                            ("Hàng tươi", "Sữa chua, rau củ, trái cây, thịt, trứng, đồ sơ chế, bánh mì: Max ≤ 7 ngày bán", "Hạn dùng ngắn")],
                           columns=["Tham số", "Giá trị", "Nguồn"]), "Tham số chính sách tồn kho", source="Nguồn: Em đề xuất.", align_num=False, font=10)
    rep.h3("4.6.2. Kết quả")
    tom = rd("T4_chinh_sach_tom_tat")
    tom2 = pd.DataFrame({"Nhóm": tom["abc"], "Số mã": tom["so_ma"], "Dự báo 7 ngày (SP)": tom["du_bao_7"].map(vn), "Vốn tồn an toàn (tr.đ)": tom["von_SS"].map(trieu),
                         "Vốn ở mức Max (tr.đ)": tom["von_Max"].map(trieu), "SS trung vị": tom["SS_tv"].map(vn), "EOQ trung vị": tom["EOQ_tv"].map(vn),
                         "Chu kỳ đặt TV (ngày)": tom["chu_ky_tv"].map(lambda x: vn(x, 0))})
    rep.table(tom2, "Tóm tắt chính sách tồn kho theo nhóm ABC", font=10)
    vd2 = rd("T4_chinh_sach_vi_du")
    vd3 = pd.DataFrame({"Mã hàng": vd2["ten"].str.slice(0, 40), "ABC": vd2["abc"], "Dự báo 7 ngày": vd2["du_bao_7_ngay"].map(lambda x: vn(x, 1)),
                        "σ ngày": vd2["sigma_ngay"].map(lambda x: vn(x, 2)), "SS": vd2["SS"].map(vn), "ROP=Min": vd2["ROP"].map(vn), "EOQ": vd2["EOQ"].map(vn),
                        "Max": vd2["Max"].map(vn)})
    rep.table(vd3, "Chính sách tồn kho của 12 mã có dự báo bán cao nhất", font=9.5)
    dnl = fi["do_nhay_L"]
    rep.p(f"Tổng vốn cho tồn kho an toàn của {vn(fi['so_ma'])} mã khoảng {trieu(fi['von_SS_tong'],1)} triệu đồng, vốn khi tất cả mã ở mức Max khoảng "
          f"{trieu(fi['von_Max_tong'],1)} triệu đồng. Độ nhạy theo thời gian chờ hàng: vốn tồn an toàn là {trieu(dnl[0]['von_SS'],1)}, {trieu(dnl[1]['von_SS'],1)} và "
          f"{trieu(dnl[2]['von_SS'],1)} triệu đồng khi L = 1, 3, 7 ngày – tăng theo √L, nên rút ngắn thời gian giao hàng của nhà cung cấp là cách giảm vốn tồn hiệu quả. "
          f"Chi phí đặt hàng S tăng 4 lần (15.000 → 60.000 đồng) làm EOQ trung vị tăng 2 lần (từ {vn(fi['do_nhay_S'][0]['EOQ_tv'])} lên {vn(fi['do_nhay_S'][2]['EOQ_tv'])} sản phẩm), "
          "đúng tính chất căn bậc hai của công thức EOQ.")
    rep.h2("4.7. Mức nhập theo phân vị và mô phỏng chính sách")
    rep.p("Chính sách Min/Max phù hợp với kiểm kê liên tục. Với cách nhập theo tuần, đề tài bổ sung cách nhập theo phân vị newsvendor: "
          "mức nhập lên tới S = dự báo tuần × hệ số phân vị, với τ = Cu/(Cu + Co); Cu là lãi gộp mỗi sản phẩm, Co là chi phí lưu kho một tuần "
          "(hàng thường) hoặc 50% giá vốn (hàng tươi, vì phần dư có thể phải huỷ). Hệ số phân vị lấy từ phân phối tỷ số thực tế/dự báo theo tuần ở "
          "**giai đoạn chọn**, theo từng kiểu nhu cầu – không dùng dữ liệu chấm điểm.")
    tau = rd("T4_tau")
    rep.p(f"Hàng thường có lãi gộp lớn hơn nhiều so với chi phí lưu kho một tuần nên τ bị chặn ở 0,95; {fi['so_hang_tuoi']} mã hàng tươi có τ trung vị "
          f"{vn(tau.loc[tau.hang_tuoi == True, 'tau_tv'].iloc[0] if (tau.hang_tuoi == True).any() else np.nan, 2)}, nghĩa là nên nhập sát dự báo hơn.")
    rep.p("Bốn cách nhập được mô phỏng trên 8 tuần chấm điểm, có chuyển tồn giữa các tuần: (1) cách nhẩm – nhập lên mức TB 28 ngày × 7; (2) nhập lên mức "
          "dự báo điểm; (3) dự báo + tồn kho an toàn Z·σ·√7; (4) dự báo × hệ số phân vị. Hàng tươi dư cuối tuần bị huỷ; hàng thường được chuyển sang "
          "tuần sau. Nhu cầu trong mô phỏng là số bán thực tế – một cận dưới của nhu cầu thật vì dữ liệu bị kiểm duyệt khi hết hàng.")
    sim = rd("T4_mo_phong")
    sim2 = pd.DataFrame({"Cách nhập": sim["chinh_sach"], "Fill rate": sim["fill_rate"].map(pct), "% tuần đủ hàng": sim["ty_le_tuan_du_hang"].map(pct),
                         "Hàng thiếu (SP)": sim["hang_thieu_sl"].map(vn), "LN mất (tr.đ)": sim["ln_mat_trieu"].map(lambda x: vn(x, 1)),
                         "Lưu kho (tr.đ)": sim["chi_phi_luu_trieu"].map(lambda x: vn(x, 1)), "Huỷ (tr.đ)": sim["hang_huy_trieu"].map(lambda x: vn(x, 1)),
                         "Tổng chi phí (tr.đ)": sim["tong_chi_phi_trieu"].map(lambda x: vn(x, 1)), "Tồn TB (tr.đ)": sim["ton_kho_tb_trieu"].map(lambda x: vn(x, 0))})
    rep.table(sim2, "Kết quả mô phỏng 8 tuần các cách nhập hàng cho mã nhóm A, B", font=9)
    rep.figure(FIG / "H4_5_mo_phong.png", "Chi phí và tỷ lệ đáp ứng nhu cầu của các cách nhập hàng")
    s = sim.set_index("chinh_sach")
    a0, a1, a2, a3, a4 = s.index
    rep.p(f"Ba kết quả nổi bật. Thứ nhất, nhập đúng bằng dự báo điểm chỉ nâng fill rate từ {pct(s.loc[a0,'fill_rate'])} lên {pct(s.loc[a1,'fill_rate'])}: "
          "dự báo tốt hơn nhưng nếu vẫn nhập bằng mức trung bình thì khoảng một nửa số tuần vẫn thiếu hàng – minh chứng rằng không nên nhập bằng dự báo "
          f"trung bình khi chi phí thiếu hàng lớn hơn chi phí thừa hàng. Thứ hai, thêm tồn kho an toàn theo ABC đưa fill rate lên {pct(s.loc[a2,'fill_rate'])} "
          f"nhưng làm huỷ {vn(s.loc[a2,'hang_huy_trieu'],1)} triệu đồng hàng tươi, vì SS cũng được giữ cho những mã chỉ có hạn dùng vài ngày; ngược lại, "
          f"nhập theo phân vị giảm huỷ hàng nhưng tồn kho bình quân tăng lên {vn(s.loc[a3,'ton_kho_tb_trieu'],0)} triệu đồng do hệ số phân vị ở cấp mã rất lớn. "
          f"Thứ ba, từ hai quan sát đó em đề xuất **chính sách kết hợp**: hàng thường giữ SS theo ABC, hàng tươi nhập theo phân vị τ (không giữ dự trữ "
          f"vượt hạn dùng). Chính sách này đạt fill rate {pct(s.loc[a4,'fill_rate'])}, giảm hàng thiếu {pct(1 - s.loc[a4,'hang_thieu_sl']/s.loc[a0,'hang_thieu_sl'])}, "
          f"lợi nhuận mất từ {vn(s.loc[a0,'ln_mat_trieu'],1)} xuống {vn(s.loc[a4,'ln_mat_trieu'],1)} triệu đồng và tổng chi phí từ {vn(s.loc[a0,'tong_chi_phi_trieu'],1)} "
          f"xuống {vn(s.loc[a4,'tong_chi_phi_trieu'],1)} triệu đồng trong 8 tuần. Cái giá là vốn nằm trong kho bình quân tăng từ {vn(s.loc[a0,'ton_kho_tb_trieu'],0)} lên "
          f"{vn(s.loc[a4,'ton_kho_tb_trieu'],0)} triệu đồng; với chi phí vốn 20%/năm, phần tăng thêm đã được tính vào chi phí lưu kho, nhưng cửa hàng cần "
          "cân nhắc khả năng xoay vốn thực tế. Lưu ý: chính sách kết hợp được thiết kế sau khi xem kết quả mô phỏng, và nhu cầu trong mô phỏng là số bán "
          "(cận dưới), nên các con số cần được kiểm chứng khi áp dụng thật.")
    # cảnh báo
    rep.h2("4.8. Bảng cảnh báo tồn kho")
    cb = rd("T4_canh_bao_tom_tat")
    ten_cb = {"NGHI_DANG_HET_HANG": "Nghi đang hết hàng (mã A, B không bán tới cuối kỳ)", "BAN_LO_30_NGAY": "Bán lỗ trong 30 ngày gần nhất",
              "DU_PHONG_DON_SI": "Cần dự phòng cho đơn sỉ", "DIP_LE_SAP_TOI": "Dịp lễ trong 35 ngày tới"}
    cb2 = pd.DataFrame({"Mức": cb["muc"], "Loại cảnh báo": cb["loai"].map(ten_cb), "Số cảnh báo": cb["so_canh_bao"]})
    rep.p("Đề tài xây dựng hai tầng cảnh báo tồn kho. Tầng thứ nhất dựa hoàn toàn vào dữ liệu bán hiện có "
          "(" + rep.next_table() + ") và được xuất ra tệp canh_bao.csv mỗi lần chạy lại.")
    rep.table(cb2, "Các cảnh báo sinh ra từ dữ liệu đến ngày 02/08/2026", font=10)
    rep.p("Dữ liệu bán hàng của cửa hàng không có số tồn kho, vì vậy đề tài không bắt chủ cửa hàng nhập tồn thủ công mà chuyển cảnh báo thành "
          "đề xuất nhập hàng dựa trên nhu cầu: với mỗi mã A, B, lượng hàng cần có cho 7 ngày tới = dự báo 7 ngày + tồn kho an toàn (SS). Khi đặt hàng, "
          "người phụ trách chỉ cần trừ phần hàng còn trên kệ và trong kho. Các đề xuất được xếp theo mức ưu tiên: (1) mã nghi đang hết hàng; "
          "(2) mã cần dự phòng đơn sỉ; (3) hàng tươi – đặt ngắn ngày; (4) các mã còn lại theo dự báo. Mỗi đề xuất có thể được duyệt hoặc bỏ qua "
          "kèm ghi chú, và được lưu thành lịch sử xử lý để đối chiếu về sau.")
    rep.h2("4.9. Ứng dụng web")
    rep.p("Ứng dụng web của đề tài gồm ba lớp: (1) script app/build_payload.py gom các "
          "bảng đã tổng hợp của pipeline (B04–B06) thành một tệp JSON; (2) giao diện app/daiphuc.html viết bằng HTML, CSS và JavaScript "
          "(thư viện biểu đồ Chart.js), có thanh điều hướng ngang một hàng với các menu con; (3) Streamlit làm lớp vỏ: đọc JSON, chèn vào trang HTML rồi nhúng "
          "toàn màn hình. Cách làm này cho giao diện linh hoạt như một trang web thật nhưng vẫn triển khai đơn giản bằng Streamlit. Ngoài ra, "
          "build_payload.py xuất thêm bản DaiPhuc_web.html chứa sẵn dữ liệu, mở trực tiếp bằng trình duyệt mà không cần máy chủ. Trang web chỉ "
          "chứa số liệu đã tổng hợp, không có tên nhân viên hay mã hoá đơn. Ngoài các màn hình của giao diện HTML, ứng dụng có thêm hai trang "
          "Streamlit cho vòng lặp tự đánh giá (Mục 4.10) và được triển khai công khai trên Streamlit Community Cloud để chủ cửa hàng và "
          "giảng viên truy cập qua đường link, không cần cài đặt.")
    rep.table(pd.DataFrame([
        ("Tổng quan", "Giới thiệu, ô tìm sản phẩm, ba tính năng nổi bật; thẻ KPI; doanh thu 7/30 ngày gần nhất; cảnh báo nhanh; doanh thu theo tháng, cùng kỳ, bản đồ nhiệt giờ × thứ"),
        ("Danh mục sản phẩm", "Tra cứu 1.581 mã A, B: bán 8 tuần, dự báo 7 ngày, σ, SS, ROP, EOQ, Min, Max; xem chi tiết từng mã; xuất CSV"),
        ("Phân tích kinh doanh (menu con)", "Ngành và ma trận biên; giá vốn bất thường; ABC–XYZ; lễ Tết; luật kết hợp; mua sỉ"),
        ("Dự báo AI › Tổng quan dự báo", "Kết quả kiểm định 12 tuần, dự báo 7 ngày tới, bảng xếp hạng 12 mô hình ở hai cấp, SHAP, sai số theo cấp gộp"),
        ("Dự báo AI › Theo sản phẩm", "Ba nhóm: top 50 mã theo dự báo; mã có nguy cơ hết hàng; mã dự báo tăng mạnh so với 4 tuần gần nhất; tìm kiếm, lọc phân khúc, xuất CSV"),
        ("Dự báo AI › Lịch sử dự báo", "Sai số các lần đối chiếu dự báo với thực tế, ngưỡng học lại, nhật ký các lần đánh giá"),
        ("Cảnh báo & nhập hàng › Cảnh báo tồn kho", "Danh sách cảnh báo sinh từ dữ liệu bán, lọc theo loại, chuyển nhanh sang đề xuất nhập"),
        ("Cảnh báo & nhập hàng › Đề xuất nhập hàng", "Lượng cần có 7 ngày = dự báo + SS, xếp theo mức ưu tiên; duyệt/bỏ qua kèm ghi chú; xuất đơn đề xuất"),
        ("Cảnh báo & nhập hàng › Lịch sử xử lý", "Các đề xuất đã duyệt hoặc bỏ qua: số lượng, giá trị, ngày, ghi chú"),
        ("Báo cáo cuối ngày", "Chọn ngày: doanh thu, số hoá đơn, số lượng, giá trị TB/đơn, đơn lớn, trả hàng, lợi nhuận; doanh thu theo khung giờ; tóm tắt tự động; top 5 sản phẩm"),
        ("Mô phỏng & phương pháp", "Kết quả mô phỏng 5 cách nhập hàng; quy trình dữ liệu B01–B07"),
        ("Nạp dữ liệu & học lại (trang Streamlit)", "Tải file KiotViet mới → làm sạch, tự đánh giá dự báo cũ, học lại mô hình, cập nhật bảng điều khiển (Mục 4.10)"),
        ("Lịch sử đánh giá (trang Streamlit)", "Sai số dự báo từng tuần, ngưỡng cảnh báo trôi, lý do học lại")],
        columns=["Màn hình", "Chức năng"]), "Các màn hình của ứng dụng web", source="Nguồn: Em xây dựng.", align_num=False)
    rep.p("Màn hình Tổng quan (" + rep.next_fig() + ") giúp chủ cửa hàng nắm nhanh tình hình kinh doanh và đi thẳng tới ba việc thường dùng: "
          "xem dự báo, duyệt đề xuất nhập hàng và xem báo cáo cuối ngày. Màn hình Danh mục sản phẩm cho biết mức Min/Max của từng mã; bấm vào "
          "một mã sẽ mở cửa sổ chi tiết gồm lượng bán 8 tuần gần nhất và dự báo 7 ngày tới.")
    rep.figure(C.DIR_FIG / "H5_web_overview.png", "Màn hình Tổng quan của ứng dụng web", width=15.5, source="Nguồn: Em xây dựng.")
    rep.figure(C.DIR_FIG / "H5_web_catalog.png", "Màn hình Danh mục sản phẩm và chính sách tồn kho", width=15.5, source="Nguồn: Em xây dựng.")
    rep.p("Nhóm màn hình Dự báo AI trình bày minh bạch kết quả kiểm định: đường dự báo và thực tế trong 12 tuần, có vạch chia giai đoạn chọn và "
          "giai đoạn chấm điểm, cùng bảng xếp hạng mô hình; trang Dự báo theo sản phẩm cho phép xem nhanh ba nhóm mã cần chú ý.")
    rep.figure(C.DIR_FIG / "H5_web_forecast.png", "Màn hình Tổng quan dự báo", width=15.5, source="Nguồn: Em xây dựng.")
    rep.figure(C.DIR_FIG / "H5_web_fcsku.png", "Màn hình Dự báo theo sản phẩm", width=15.5, source="Nguồn: Em xây dựng.")
    rep.p("Màn hình Đề xuất nhập hàng là nơi chủ cửa hàng dùng hằng tuần: các mã được xếp theo mức ưu tiên ở Mục 4.8, mỗi dòng có nút duyệt hoặc "
          "bỏ qua kèm ghi chú, và toàn bộ danh sách có thể xuất thành đơn đề xuất. Màn hình Báo cáo cuối ngày tóm tắt một ngày bán hàng bất kỳ, "
          "so sánh với cùng thứ của các tuần trước và chỉ ra khung giờ, sản phẩm bán chạy nhất.")
    rep.figure(C.DIR_FIG / "H5_web_order.png", "Màn hình Đề xuất nhập hàng", width=15.5, source="Nguồn: Em xây dựng.")
    rep.figure(C.DIR_FIG / "H5_web_daily.png", "Màn hình Báo cáo cuối ngày", width=15.5, source="Nguồn: Em xây dựng.")
    vong_lap(rep)
    rep.h2("4.11. Thảo luận")
    rep.p("Kết quả Chương 4 cho thấy với dữ liệu bán lẻ thưa, giá trị lớn nhất không nằm ở việc giảm thêm vài điểm phần trăm sai số mà ở việc chuyển "
          "dự báo thành quyết định có tính tới bất định: tồn kho an toàn theo σ của từng mã và mức nhập theo phân vị cải thiện tỷ lệ đáp ứng rõ rệt "
          "hơn so với việc thay mô hình. Mô hình LightGBM tốt hơn cách nhẩm ở cấp nhóm hàng, đặc biệt ở nhóm gián đoạn và cục, nhưng ưu thế chưa có ý "
          "nghĩa thống kê và đảo chiều ở cấp toàn cửa hàng. Điều này nhất quán với các nghiên cứu cho thấy phương pháp đơn giản rất khó bị đánh bại "
          "ở dữ liệu ngắn (Petropoulos và cộng sự, 2022), và là lý do đề tài giữ quy tắc chọn mô hình cố định, công bố đầy đủ cả kết quả bất lợi.")
    rep.h2("Tổng kết Chương 4")
    rep.p("Chương 4 đã trả lời câu hỏi nghiên cứu thứ ba và thứ tư: ở cấp nhóm hàng, mô hình được chọn giảm WAPE theo tuần so với cách nhẩm nhưng chưa "
          "có ý nghĩa thống kê; ở cấp mã hàng sai số lớn nên dự báo chủ yếu dùng để định lượng bất định. Chính sách tồn kho an toàn theo ABC cho hàng thường kết hợp mức nhập "
          "theo phân vị cho hàng tươi giảm đáng kể hàng thiếu và lợi nhuận bị mất, đổi lại tồn kho bình quân tăng – một đánh đổi có thể điều chỉnh qua mức phục vụ.")


def vong_lap(rep):
    """Mục 4.10 – vòng lặp tự đánh giá và học lại (số liệu từ lần chạy thử thật, outputs/facts_vong_lap.json)."""
    f = OUT / "facts_vong_lap.json"
    v = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    rep.h2("4.10. Vòng lặp tự đánh giá và học lại")
    rep.p("Hệ thống không dừng ở một lần huấn luyện mà có vòng lặp tự đánh giá và cải thiện. Mỗi lần chạy, dự báo "
          "7 ngày tới của từng mã A, B được lưu lại (snapshot). Khi cửa hàng nạp file KiotViet mới trên trang “Nạp dữ liệu & học lại”, "
          "hệ thống thực hiện bốn bước (" + rep.next_fig() + "):")
    rep.numbered(["Nạp và làm sạch file mới theo đúng quy trình B01–B03; file Excel gốc bị xoá ngay sau khi nạp vì có tên nhân viên.",
                  "Đối chiếu snapshot của lần chạy trước với số bán thực tế của đúng những ngày đó, tính WAPE ngày, WAPE tuần và độ lệch, "
                  "tách theo nhóm A và B.",
                  "Quyết định học lại khi có từ 7 ngày dữ liệu mới trở lên, hoặc WAPE tuần vượt 1,2 lần mức sai số lúc kiểm định "
                  "(dấu hiệu “trôi” – nhu cầu đã thay đổi), hoặc độ lệch vượt ±15%.",
                  "Nếu cần học lại: chạy lại kiểm định trượt 12 mô hình, chọn mô hình theo quy tắc đã cố định, tính lại SS, ROP, EOQ, "
                  "Min/Max và cảnh báo; kết quả đối chiếu được ghi vào trang “Lịch sử đánh giá”."])
    rep.p("Trên máy chủ web miễn phí, việc học lại chạy ở chế độ nhanh (ít mốc huấn luyện và ít cây hơn); mỗi lần nạp được xử lý trong "
          "một thư mục tạm riêng nên không ghi đè dữ liệu mẫu và không lẫn dữ liệu giữa các người dùng.")
    if v:
        dg = v["danh_gia"]
        rep.p(f"Để kiểm tra vòng lặp trên dữ liệu thật, em chạy hệ thống hai lần như cửa hàng sẽ dùng hằng tuần. Lần 1 chỉ nạp dữ liệu tới "
              f"26/07/2026; hệ thống học và lưu dự báo cho tuần 27/07 – 02/08/2026. Lần 2 nạp file đầy đủ tới 02/08/2026. Hệ thống tự đối "
              f"chiếu dự báo tuần trước với thực tế của {vn(dg['so_ma'])} mã trong {dg['so_ngay']} ngày: WAPE tuần {pct(dg['WAPE_tuan'])}, "
              f"WAPE ngày {pct(dg['WAPE_ngay'])}, độ lệch {pct(dg['Bias'])}"
              + (f" (nhóm A: {pct(dg['WAPE_tuan_A'])}, nhóm B: {pct(dg['WAPE_tuan_B'])})" if 'WAPE_tuan_A' in dg and 'WAPE_tuan_B' in dg else "")
              + f". So với mức tham chiếu lúc kiểm định ({pct(v['tham_chieu'])}), trạng thái là: “{v['quyet_dinh']['trang_thai']}” Hệ thống quyết "
              f"định học lại vì {'; '.join(v['quyet_dinh']['ly_do'])}; toàn bộ lần 2 mất khoảng {v['thoi_gian_phut']} phút trên máy tính cá nhân.")
        ls = pd.DataFrame(v["lich_su"])
        t = pd.DataFrame({"Tuần dự báo": ls["tu"].str[8:10] + "/" + ls["tu"].str[5:7] + " – " + ls["den"].str[8:10] + "/" + ls["den"].str[5:7],
                          "Nguồn": ls["nguon"], "WAPE tuần": ls["WAPE_tuan"].map(pct), "Độ lệch": ls["Bias"].map(pct)})
        rep.table(t, "Lịch sử sai số dự báo theo tuần trong vòng lặp tự đánh giá",
                  note="Các dòng “Kiểm định trượt (minh hoạ)” dựng từ 12 mốc kiểm định, mỗi mốc như một tuần vận hành; dòng “Dự báo thật” là "
                       "kết quả đối chiếu thật giữa lần chạy 1 và lần chạy 2.")
    for f_, ten in (("H5_web_nap.png", "Trang Nạp dữ liệu và học lại mô hình"), ("H5_web_lich_su.png", "Trang Lịch sử đánh giá của vòng lặp")):
        if (FIG / f_).exists():
            rep.figure(FIG / f_, ten, width=15.5, source="Nguồn: Em xây dựng.")


# ============================== CHƯƠNG 6 + KẾT LUẬN ==============================
def chuong6(rep, fe, ff, fi):
    tg = fe["tang_gia_von"]; n3 = ff["nhom3"]; d = {r["mo_hinh"]: r for r in n3["diem"] if r["giai_doan"] == "cham"}
    sim = {r["chinh_sach"]: r for r in fi["sim"]}; s0 = sim["Cách nhẩm (TB 28 ngày)"]; s3 = sim["Đề xuất: SS cho hàng thường, phân vị cho hàng tươi"]
    rep.h1("CHƯƠNG 5: ĐÁNH GIÁ KẾT QUẢ VÀ HƯỚNG PHÁT TRIỂN")
    rep.h2("5.1. Trả lời các câu hỏi nghiên cứu")
    rep.table(pd.DataFrame([
        ("1. Chất lượng dữ liệu", "14 nhóm vấn đề; giá vốn 0 và sai đơn vị, thuốc lá sai ngành, nhóm thiếu cấp; đối soát khớp tới 1 đồng/hoá đơn", "Chương 2"),
        ("2. Yếu tố kinh doanh", f"Khách giảm nhưng giá trị HĐ giữ vững; đơn lớn 15% DT, biên thấp; giá vốn sai kéo biên từ {pct(tg['bien_neu_bo_nghi'])} về {pct(fe['tong_quan']['bien_ln'])}; nhiều dịp lễ làm giảm bán", "Chương 3"),
        ("3. Mô hình dự báo", f"{TEN(n3['mo_hinh_chon'])}: WAPE tuần {pct(d[n3['mo_hinh_chon']]['WAPE_tuan'])} so với {pct(d['MA28']['WAPE_tuan'])} của cách nhẩm; chưa có ý nghĩa thống kê", "Mục 4.2–4.4"),
        ("4. Chính sách tồn kho", f"Fill rate {pct(s0['fill_rate'])} → {pct(s3['fill_rate'])}; LN mất {vn(s0['ln_mat_trieu'],1)} → {vn(s3['ln_mat_trieu'],1)} tr.đ; tồn kho TB tăng (chính sách kết hợp)", "Mục 4.6–4.7")],
        columns=["Câu hỏi", "Trả lời ngắn", "Chi tiết"]), "Trả lời các câu hỏi nghiên cứu", source="Nguồn: Em tổng hợp.", align_num=False, font=10)
    rep.h2("5.2. Đối chiếu với kế hoạch ban đầu")
    rep.p("Toàn bộ công việc trong thời gian thực tập được thực hiện theo kế hoạch đã thống nhất với công ty và giảng viên hướng dẫn. "
          "Kết quả từng giai đoạn được tổng hợp ở " + rep.next_table() + ".")
    ke_hoach(rep)
    rep.h2("5.3. Đóng góp của đề tài")
    rep.bullets(["**Cho cửa hàng:** danh sách việc cần làm ngay (rà giá vốn, mã lỗ, mã nghi hết hàng), bảng Min/Max cho từng mã A, B và công cụ chạy lại hằng tuần.",
                 "**Về phương pháp:** một quy trình hoàn chỉnh từ dữ liệu POS tới chính sách tồn kho cho cửa hàng nhỏ, có kiểm soát rò rỉ dữ liệu, thiên lệch chọn mô hình và kiểm định thống kê đúng giả định.",
                 "**Cho đơn vị thực tập:** kho mã có thể tái sử dụng cho các khách hàng khác dùng KiotViet chỉ bằng cách thay tệp dữ liệu."])
    rep.h2("5.4. Hạn chế")
    rep.table(pd.DataFrame([
        ("Không có dữ liệu tồn kho, đơn nhập", "Nhu cầu bị kiểm duyệt khi hết hàng; hết hàng chỉ suy đoán", "Kết nối API tồn kho KiotViet"),
        ("Lead time, chi phí đặt hàng là giả định", "SS, EOQ có thể lệch thực tế", "Thu thập từ nhà cung cấp; phân tích độ nhạy đã làm"),
        ("Mỗi dịp lễ chỉ quan sát một lần", "Hệ số lễ còn nhiễu", "Co hệ số về 1, cập nhật khi có thêm năm"),
        ("Giai đoạn chấm điểm có khách giảm", "Mọi mô hình lệch dương", "Thêm biến ngoài (thời tiết, đối thủ), theo dõi vòng lặp"),
        ("Không có mã khách hàng", "Không phân tích RFM, giữ chân khách", "Khuyến khích thẻ thành viên"),
        ("Giá vốn nghi sai chưa xác nhận", "Biên thực chưa chắc chắn", "Đối chiếu hoá đơn nhập cùng chủ cửa hàng")],
        columns=["Hạn chế", "Ảnh hưởng", "Hướng khắc phục"]), "Các hạn chế của đề tài", source="Nguồn: Em tổng hợp.", align_num=False, font=10)
    rep.h2("5.5. Khó khăn và bài học kinh nghiệm")
    rep.bullets(["Kiểm tra dữ liệu bằng đối soát với tổng có sẵn trước khi phân tích giúp phát hiện sớm lỗi nạp và lỗi phân bổ giảm giá.",
                 "Một con số bất thường (biên tháng 3 chỉ 5%) thường dẫn tới phát hiện có giá trị nhất – trong đề tài này là giá vốn sai.",
                 "Cố định quy tắc chọn mô hình trước khi chạy, và công bố cả kết quả không có ý nghĩa thống kê, quan trọng hơn việc tìm mô hình “thắng”.",
                 "Phải kiểm tra lại cách cài đặt thuật toán: khởi tạo Croston sai từng khiến SBA dự báo thừa hơn 100% ở chuỗi thưa."])
    rep.h2("5.6. Hướng phát triển")
    rep.bullets(["Kết nối trực tiếp API KiotViet để lấy tồn kho, đơn nhập và cập nhật tự động hằng ngày (GitHub Actions hoặc lịch chạy trên máy cửa hàng).",
                 "Định tuyến mô hình theo kiểu nhu cầu và ABC, kiểm chứng trên dữ liệu mới.",
                 "Dự báo phân cấp (hierarchical reconciliation) để dự báo mã, nhóm và cửa hàng nhất quán với nhau.",
                 "Mô hình hoá nhu cầu bị kiểm duyệt khi có dữ liệu tồn kho; tối ưu đặt hàng gộp theo nhà cung cấp."])
    rep.h2("Tổng kết Chương 5")
    rep.p("Chương 5 đã trả lời bốn câu hỏi nghiên cứu, đối chiếu kết quả với kế hoạch thực tập, nêu đóng góp, "
          "các hạn chế còn lại và hướng phát triển. Hạn chế lớn nhất là thiếu dữ liệu tồn kho và đơn nhập; khi bổ sung được, hệ thống có thể "
          "khép kín vòng lặp từ dự báo tới đặt hàng thực tế.")



def ket_luan(rep, fe, ff, fi):
    t = fe["tong_quan"]; tg = fe["tang_gia_von"]
    rep.h1("KẾT LUẬN", number=False)
    rep.p(f"Đề tài đã xây dựng một hệ thống hoàn chỉnh từ dữ liệu giao dịch KiotViet tới quyết định nhập hàng cho cửa hàng BHS Đại Phúc. Với "
          f"{vn(t['so_dong'])} dòng giao dịch hơn 12 tháng, quy trình bảy bước đã làm sạch và đối soát dữ liệu khớp tới từng hoá đơn, tách đơn lớn khỏi "
          "bán lẻ và chuẩn hoá cây nhóm hàng.")
    rep.p(f"Phân tích kinh doanh chỉ ra lượng khách bán lẻ đang giảm trong khi giá trị mỗi hoá đơn tăng, đơn lớn ngày càng quan trọng nhưng biên thấp, "
          f"và đặc biệt là sai lệch giá vốn đang che lấp lợi nhuận thật của cửa hàng (biên thực có thể là {pct(tg['bien_neu_bo_nghi'])} thay vì {pct(t['bien_ln'])}). "
          "Nhu cầu ở cấp mã hàng cực kỳ thưa và biến động, nhiều dịp lễ làm giảm thay vì tăng lượng bán.")
    rep.p("Trong 12 mô hình dự báo, mô hình được chọn theo quy tắc cố định tốt hơn cách nhẩm của chủ cửa hàng ở cấp nhóm hàng nhưng chưa có ý nghĩa thống "
          "kê; giá trị thực tiễn lớn nhất đến từ việc chuyển dự báo và độ bất định của nó thành chính sách tồn kho theo ABC và mức nhập theo phân vị, "
          "giúp giảm rõ rệt hàng thiếu và lợi nhuận bị mất. Kết quả được đóng gói thành kho mã nguồn DaiPhuc, báo cáo tự động và ứng dụng web để cửa "
          "hàng sử dụng và cập nhật hằng tuần. Hướng tiếp theo quan trọng nhất là bổ sung dữ liệu tồn kho và đơn nhập để khép kín vòng lặp từ dự báo "
          "tới đặt hàng thực tế.")


def tai_lieu(rep):
    rep.h1("TÀI LIỆU THAM KHẢO", number=False)
    refs = [
        "Agrawal, R., & Srikant, R. (1994). Fast algorithms for mining association rules. In *Proceedings of the 20th International Conference on Very Large Data Bases* (pp. 487–499).",
        "Arrow, K. J., Harris, T., & Marschak, J. (1951). Optimal inventory policy. *Econometrica, 19*(3), 250–272.",
        "Croston, J. D. (1972). Forecasting and stock control for intermittent demands. *Operational Research Quarterly, 23*(3), 289–303.",
        "Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics, 13*(3), 253–263.",
        "Fildes, R., Ma, S., & Kolassa, S. (2022). Retail forecasting: Research and practice. *International Journal of Forecasting, 38*(4), 1283–1318.",
        "Gneiting, T. (2011). Quantiles as optimal point forecasts. *International Journal of Forecasting, 27*(2), 197–207.",
        "Han, J., Pei, J., & Yin, Y. (2000). Mining frequent patterns without candidate generation. *ACM SIGMOD Record, 29*(2), 1–12.",
        "Harris, F. W. (1913). How many parts to make at once. *Factory, The Magazine of Management, 10*(2), 135–136.",
        "Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and practice* (3rd ed.). OTexts. https://otexts.com/fpp3/",
        "Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679–688.",
        "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. In *Advances in Neural Information Processing Systems 30* (pp. 3146–3154).",
        "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. In *Advances in Neural Information Processing Systems 30* (pp. 4765–4774).",
        "Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. *International Journal of Forecasting, 38*(4), 1346–1364.",
        "Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica, 55*(3), 703–708.",
        "Petropoulos, F., Apiletti, D., Assimakopoulos, V., Babai, M. Z., Barrow, D. K., Ben Taieb, S., … Ziel, F. (2022). Forecasting: Theory and practice. *International Journal of Forecasting, 38*(3), 705–871.",
        "Petropoulos, F., & Kourentzes, N. (2015). Forecast combinations for intermittent demand. *Journal of the Operational Research Society, 66*(6), 914–924.",
        "Scholz-Reiter, B., Heger, J., Meinecke, C., & Bergmann, J. (2012). Integration of demand forecasts in ABC-XYZ analysis: Practical investigation at an industrial company. *International Journal of Productivity and Performance Management, 61*(4), 445–451.",
        "Silver, E. A., Pyke, D. F., & Thomas, D. J. (2017). *Inventory and production management in supply chains* (4th ed.). CRC Press.",
        "Syntetos, A. A., & Boylan, J. E. (2005). The accuracy of intermittent demand estimates. *International Journal of Forecasting, 21*(2), 303–314.",
        "Syntetos, A. A., Boylan, J. E., & Croston, J. D. (2005). On the categorization of demand patterns. *Journal of the Operational Research Society, 56*(5), 495–503.",
        "Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting, 16*(4), 437–450.",
        "Teunter, R. H., Syntetos, A. A., & Babai, M. Z. (2011). Intermittent demand: Linking forecasting to inventory obsolescence. *European Journal of Operational Research, 214*(3), 606–615.",
        "Trường Đại học Kinh tế – Đại học Đà Nẵng. (2019). *Quy định hình thức trình bày khoá luận tốt nghiệp*. Đà Nẵng.",
        "Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin, 1*(6), 80–83."]
    for r_ in refs:
        rep.ref(r_)


def phu_luc(rep):
    rep.h1("PHỤ LỤC", number=False)
    rep.chuong = 0; rep.n_bang = 0; rep.n_hinh = 0
    rep.h2("Phụ lục 1. Ánh xạ cột dữ liệu KiotViet")
    mp = pd.DataFrame(list(C.COLUMN_MAP.items()), columns=["Cột KiotViet", "Tên chuẩn"])
    rep.table(mp, "Ánh xạ tên cột KiotViet sang tên cột chuẩn", source=False, align_num=False, font=10)
    rep.h2("Phụ lục 2. Các bảng dữ liệu trong hệ thống")
    rep.table(pd.DataFrame([
        ("raw_sales", "RAW", "Một dòng / dòng hàng KiotViet, đã ẩn danh người bán", "202.742"),
        ("stg_sales", "STAGING", "Thêm cờ chất lượng, nhóm hàng chuẩn, giá vốn sạch, doanh thu thực, kênh", "202.742"),
        ("mart_hoa_don", "MART", "Một dòng / hoá đơn", "67.502"),
        ("mart_ngay_cua_hang", "MART", "Ngày × kênh (doanh thu, lợi nhuận, số hoá đơn)", "384"),
        ("mart_ngay_ma_hang", "MART", "Lưới đủ ngày × mã hàng, kênh bán lẻ", "945.792"),
        ("mart_ngay_nhom3", "MART", "Lưới đủ ngày × nhóm cấp 3, kênh bán lẻ", "72.960"),
        ("lich_le / lich_le_cua_so", "MART", "Dịp lễ Âm/Dương đổi ra ngày dương và cửa sổ ảnh hưởng", "51"),
        ("abc_xyz", "KẾT QUẢ", "Phân loại ABC–XYZ từng mã", "2.463"),
        ("backtest_nhom3 / backtest_ma_hang", "KẾT QUẢ", "Dự báo 12 mô hình × 12 mốc", "—"),
        ("chinh_sach_ton_kho", "KẾT QUẢ", "SS, ROP, EOQ, Min, Max từng mã A, B", "—"),
        ("canh_bao", "KẾT QUẢ", "Danh sách cảnh báo", "—")],
        columns=["Bảng", "Tầng", "Nội dung", "Số dòng"]), "Các bảng dữ liệu theo tầng", source=False, align_num=False, font=10)
    rep.h2("Phụ lục 3. Cấu trúc kho mã nguồn DaiPhuc")
    rep.table(pd.DataFrame([
        ("src/config.py", "Toàn bộ tham số nghiệp vụ (ngưỡng, mức phục vụ, chi phí, lịch lễ)"), ("src/b01_ingest.py … b06_inventory.py", "Các bước B01–B06"),
        ("src/b05b_shap.py", "Giải thích mô hình bằng SHAP"), ("src/b07_report.py, report_*.py, docx_helpers.py", "Tổng hợp bảng, hình cho báo cáo"),
        ("src/run_all.py", "Chạy toàn bộ quy trình"), ("app/build_payload.py, app/daiphuc.html, app/app.py", "Ứng dụng web: gom dữ liệu JSON, giao diện 11 màn hình, lớp vỏ Streamlit"),
        ("reports/figures, reports/tables", "Hình và bảng kết quả"), ("outputs/", "Chính sách tồn kho, cảnh báo, facts_*.json")],
        columns=["Đường dẫn", "Nội dung"]), "Cấu trúc kho mã nguồn", source=False, align_num=False, font=10)
    rep.h2("Phụ lục 4. Chính sách tồn kho chi tiết (trích 30 mã nhóm A)")
    cs = pd.read_csv(OUT / "chinh_sach_ton_kho.csv", dtype={"ma_hang": str})
    cs = cs[cs.abc == "A"].head(30)
    rep.table(pd.DataFrame({"Mã": cs["ma_hang"], "Tên hàng": cs["ten"].str.slice(0, 38), "SS": cs["SS"].map(vn), "ROP": cs["ROP"].map(vn),
                            "EOQ": cs["EOQ"].map(vn), "Min": cs["Min"].map(vn), "Max": cs["Max"].map(vn)}),
              "Chính sách tồn kho của 30 mã nhóm A có dự báo cao nhất", source=False, font=9)
    rep.h2("Phụ lục 5. Khai báo sử dụng AI")
    rep.p("Theo Điều 5 Quy chế sử dụng trí tuệ nhân tạo của Khoa Thương mại điện tử, em khai báo việc sử dụng công cụ AI trong báo cáo như sau. "
          "Em là người cung cấp dữ liệu, xác định yêu cầu và quy tắc nghiệp vụ, chạy lại toàn bộ quy trình trên máy cá nhân, kiểm tra từng kết quả "
          "và chịu trách nhiệm giải thích mọi nội dung trong báo cáo.")
    rep.table(pd.DataFrame([
        ("Chương 2–4: mã nguồn quy trình dữ liệu B01–B07, mô hình dự báo, chính sách tồn kho, kiểm thử", "Claude Code (Anthropic)",
         "Viết và sửa lỗi mã nguồn theo yêu cầu, quy tắc nghiệp vụ và dữ liệu do em cung cấp; em chạy lại và kiểm tra kết quả", "11/2026", "Nhật ký phiên làm việc (đính kèm)"),
        ("Mục 4.9–4.10: ứng dụng web, trang nạp dữ liệu và học lại", "Claude Code (Anthropic)",
         "Xây dựng giao diện và chức năng web theo yêu cầu của em", "11/2026", "Nhật ký phiên làm việc (đính kèm)"),
        ("Nội dung văn bản các chương, bảng và hình", "Claude Code (Anthropic)",
         "Soạn bản nháp văn bản từ kết quả tính toán; em rà soát, chỉnh sửa và đối chiếu số liệu", "11–12/2026", "Nhật ký phiên làm việc (đính kèm)"),
        ("Toàn bài: định dạng, tham chiếu bảng/hình", "Claude Code (Anthropic)",
         "Kiểm tra định dạng theo mẫu, tham chiếu bảng/hình và tính nhất quán số liệu", "12/2026", "Nhật ký phiên làm việc (đính kèm)")],
        columns=["Phần mục trong bài có sử dụng AI", "Tên công cụ AI", "Mục đích sử dụng AI", "Thời điểm sử dụng", "Minh chứng (prompt/link)"]),
        "Khai báo sử dụng AI", source=False, align_num=False)
