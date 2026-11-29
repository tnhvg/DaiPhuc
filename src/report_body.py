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
    rep.p(f"Dữ liệu là báo cáo “Bán hàng theo lợi nhuận” xuất từ KiotViet ({meta['so_dong']:,} dòng × {meta['so_cot']} cột)".replace(",", ".") +
          ". Mỗi dòng là một mặt hàng trên một hoá đơn; tổng theo tháng và theo hoá đơn có sẵn trong tệp được dùng để đối soát (Phụ lục 1). "
          + rep.next_table() + " tóm tắt quy mô dữ liệu.")
    rep.table(pd.read_csv(TAB / "T2_tong_quan.csv"), "Tổng quan dữ liệu bán hàng của cửa hàng BHS Đại Phúc", widths=[10, 6], align_num=False)
    rep.h2("2.3. Kiến trúc hệ thống")
    rep.p("Quy trình phân tích được chia thành bảy bước B01–B07, "
          "mỗi bước đọc đầu vào từ bước trước và ghi kết quả ra bảng trung gian (" + rep.next_table() + "). Cách tổ chức này giúp kiểm tra "
          "kết quả ở từng bước và bảo đảm mọi con số đều tính lại được từ dữ liệu gốc.")
    rep.table(pd.DataFrame([
        ("B01", "RAW", "Nạp Excel, đổi tên cột, ép kiểu, ẩn danh người bán, băm SHA-256 tệp", "raw_sales.parquet"),
        ("B02", "STAGING", "14 quy tắc chất lượng, cờ is_*, chuẩn hoá cây nhóm hàng, sửa giá vốn, phân bổ giảm giá, tách 4 kênh, đối soát", "stg_sales.parquet"),
        ("B03", "MART", "Bảng hoá đơn; ngày × kênh; lưới đủ ngày × mã hàng và ngày × nhóm cấp 3 (bán lẻ); lịch lễ Âm/Dương", "mart_*.parquet, lich_le"),
        ("B04", "PHÂN TÍCH", "Xu hướng, cùng kỳ, giờ × thứ, ngành, ABC–XYZ, lễ Tết, giỏ hàng, hết hàng, kiểu nhu cầu, mua sỉ", "H3_*, T3_*, facts_eda"),
        ("B05", "DỰ BÁO", "12 mô hình × 2 cấp, kiểm định trượt 12 tuần, Wilcoxon, DM, SHAP", "backtest_*, T4_*, facts_forecast"),
        ("B06", "TỒN KHO", "Dự báo 7 ngày, SS/ROP/EOQ/Min/Max, newsvendor, mô phỏng, cảnh báo", "chinh_sach_ton_kho, canh_bao"),
        ("B07", "TỔNG HỢP", "Tổng hợp bảng, hình kết quả; gom kết quả phân tích, dự báo, cảnh báo thành dữ liệu cho ứng dụng web", "reports/, app/")],
        columns=["Bước", "Tầng", "Việc làm", "Kết quả"]), "Các bước của quy trình dữ liệu", source="Nguồn: Em thiết kế.", widths=[1.3, 2.3, 8.5, 4], align_num=False)
    rep.h2("2.4. Làm sạch và kiểm soát chất lượng dữ liệu")
    rep.h3("2.4.1. Nguyên tắc chung")
    rep.p("Dữ liệu gốc được giữ nguyên; các quy tắc làm sạch **không xoá dòng** mà gắn cột cờ để có thể lần lại và đo ảnh hưởng. "
          + rep.next_table() + " tổng hợp 14 nhóm vấn đề.")
    qa = rd("T2_chat_luong_du_lieu")
    so_gv0 = int(qa.loc[qa["Vấn đề"] == "Giá vốn bằng 0", "Số dòng / ngày"].iloc[0])
    qa["Tỷ lệ"] = qa["Tỷ lệ"].map(lambda x: pct(x, 2) if pd.notna(x) else "–")
    qa["Số dòng / ngày"] = qa["Số dòng / ngày"].map(vn)
    qa.insert(0, "STT", range(1, len(qa) + 1))
    rep.table(qa[["STT", "Vấn đề", "Số dòng / ngày", "Tỷ lệ", "Cách xử lý"]], "Các vấn đề chất lượng dữ liệu và cách xử lý", widths=[1, 5, 2, 1.7, 6.3], font=10)
    rep.h3("2.4.2. Giá vốn bằng 0 và sai đơn vị")
    tg = fe["tang_gia_von"]; b = fe["bien"]
    rep.p(f"Có {vn(so_gv0)} dòng giá vốn bằng 0 ({trieu(b['dt_dong_gv0'])} triệu đồng doanh thu bị tính trọn là lãi) và {vn(b['so_dong_sai'])} dòng "
          f"giá vốn lớn hơn 3 lần giá bán, thường do ghi theo thùng/lốc thay vì đơn vị bán (ví dụ kẹo mút bán 1.000 đ/que nhưng giá vốn ghi theo cả túi), "
          f"tạo khoản “lỗ giả” {trieu(-b['lo_gia_sai_don_vi'])} triệu đồng. Cả hai được thay bằng trung vị giá vốn hợp lệ của chính mã đó (hoặc tỷ lệ "
          f"giá vốn/giá bán của nhóm cấp 3). Biên lợi nhuận gộp chuyển từ {pct(b['bien_goc_chua_sua'])} (số liệu thô) về {pct(fe['tong_quan']['bien_ln'])}.")
    rep.h3("2.4.3. Chuẩn hoá cây nhóm hàng")
    rep.p("Cây nhóm hàng có nhóm sai cấp hoặc đã xoá, 13.041 dòng thiếu cấp, 14.849 dòng thuốc lá nằm trong ngành “Chăm sóc cá nhân” và một số "
          "nhóm trùng nghĩa (“Mì ăn liền” và “Mì, bún, phở, cháo ăn liền”). Các lỗi được sửa bằng bảng ánh xạ; thuốc lá được tách thành ngành riêng.")
    rep.h3("2.4.4. Phân bổ giảm giá hoá đơn")
    rep.p("Giảm giá cấp hoá đơn (1.327 dòng) được phân bổ xuống từng dòng theo tỷ trọng tiền hàng để có doanh thu thực của mỗi mặt hàng.")
    rep.h3("2.4.5. Đối soát doanh thu")
    ds = rd("T2_doi_soat_thang")
    ds2 = pd.DataFrame({"Tháng": ds["thang_kv"], "Doanh thu KiotViet (đ)": ds["dt_kiotviet"].map(vn), "Doanh thu tính lại (đ)": ds["dt_tinh_lai"].map(vn),
                        "Chênh lệch (đ)": ds["chenh_lech_dt"].map(lambda x: vn(x, 1)), "Chênh lệch giá vốn gốc (đ)": ds["chenh_lech_gv"].map(lambda x: vn(x, 1))})
    rep.p("Doanh thu tính lại được cộng lên theo tháng và so với KiotViet (" + rep.next_table() + "): chênh lệch dưới 20 đồng/tháng do làm tròn, "
          "100% hoá đơn khớp trong phạm vi 1 đồng – việc làm sạch không làm mất hay nhân đôi dòng nào.")
    rep.table(ds2, "Đối soát doanh thu theo tháng giữa KiotViet và dữ liệu đã làm sạch", font=10, note="Tháng 07/2025 bắt đầu từ ngày 15; tháng 08/2026 chỉ có 2 ngày.")
    rep.h3("2.4.6. Phân loại kênh giao dịch")
    k = rd("T2_kenh_ban", index_col=0)
    rep.p("Cột ghi chú của KiotViet trống, nên kênh được xác định bằng quy tắc: (1) **Trả hàng** – mã phiếu TH hoặc số lượng âm; "
          "(2) **Khuyến mại 0 đồng** – giá bán bằng 0 hoặc thuộc nhóm “Hàng khuyến mại khai trương”; "
          f"(3) **Đơn lớn** – hoá đơn từ {C.NGUONG_DON_LON_HD_SL} sản phẩm hoặc {vn(C.NGUONG_DON_LON_HD_TIEN)} đồng trở lên, hoặc một dòng "
          f"từ {C.NGUONG_DON_LON_SL_DONG} sản phẩm và gấp {vn(C.HE_SO_DIEN_HINH)} lần mức mua thường của mã đó; (4) **Bán lẻ** – còn lại.")
    k2 = pd.DataFrame({"Kênh": ["Bán lẻ", "Đơn lớn", "Khuyến mại 0 đồng", "Trả hàng"],
                       "Số hoá đơn": [vn(k.loc[i, "so_hd"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Tỷ trọng HĐ": [pct(k.loc[i, "ty_trong_hd"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Số lượng": [vn(k.loc[i, "so_luong"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Doanh thu (tr.đ)": [trieu(k.loc[i, "doanh_thu"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Tỷ trọng DT": [pct(k.loc[i, "ty_trong_dt"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]],
                       "Biên LN": [pct(k.loc[i, "bien_ln"]) for i in ["BAN_LE", "DON_LON", "KHUYEN_MAI_0D", "TRA_HANG"]]})
    rep.table(k2, "Phân loại kênh giao dịch", font=10, note="Một hoá đơn có thể chứa dòng thuộc hai kênh (ví dụ dòng hàng tặng trong hoá đơn bán lẻ).")
    rep.p(f"Đơn lớn chỉ chiếm {pct(k.loc['DON_LON','ty_trong_hd'])} số hoá đơn nhưng tới "
          f"{pct(k.loc['DON_LON','so_luong'] / k.loc[['BAN_LE','DON_LON'],'so_luong'].sum())} số lượng bán ra; để chung sẽ tạo đỉnh giả, "
          "nên mô hình dự báo chỉ dùng kênh bán lẻ.")
    rep.h3("2.4.7. Bảo mật và tính tái lập")
    rep.p("Tên 11 nhân viên được thay bằng mã NV01–NV11 ngay khi nạp dữ liệu; tệp gốc không chia sẻ ra ngoài, ứng dụng web chỉ dùng số liệu "
          "tổng hợp. Hạt giống ngẫu nhiên được cố định nên chạy lại luôn cho cùng kết quả.")
    rep.h2("2.5. Tổng kết Chương 2")
    rep.p("Chương 2 đã xử lý 14 nhóm lỗi dữ liệu (nổi bật là giá vốn sai và thuốc lá sai ngành), đối soát khớp với KiotViet và tách bốn kênh "
          "giao dịch – trả lời câu hỏi nghiên cứu thứ nhất.")


# ============================== CHƯƠNG 4 ==============================
def chuong4(rep, fe):
    t = fe["tong_quan"]; ck = fe["cung_ky"]; pr = fe["phan_ra"]; g = fe["gio_thu"]; b = fe["bien"]; a = fe["abc"]; tet = fe["tet"]
    rep.h1("CHƯƠNG 3: KẾT QUẢ PHÂN TÍCH KINH DOANH")
    rep.p("Các chỉ số theo thời gian được tính trên **số ngày mở cửa**, vì tháng 07/2025, 02/2026 (nghỉ Tết) và 08/2026 không đủ ngày.")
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
    rep.p(f"Doanh thu bán lẻ tăng từ tháng 11/2025, đạt đỉnh {vn(th['dt_le_ngay_max']/1e6,1)} triệu đồng/ngày vào tháng 02/2026 (Tết) rồi giảm còn "
          f"khoảng 14,5 triệu đồng/ngày vào tháng 07/2026. Biên bán lẻ dao động từ {pct(th['bien_le_min'])} (tháng {pd.Period(th['bien_le_min_thang']).strftime('%m/%Y')}) "
          f"đến {pct(th['bien_le_max'])} (tháng {pd.Period(th['bien_le_max_thang']).strftime('%m/%Y')}); biên tụt trong tháng 01–04/2026 một phần do giá vốn sai (Mục 3.5).")
    rep.figure(FIG / "H3_2_khach_aov_tuan.png", "Lượng khách bán lẻ và giá trị mỗi hoá đơn theo tuần")
    rep.p(f"Phân rã doanh thu = số hoá đơn × giá trị mỗi hoá đơn: so 08–12/2025 với 03–07/2026, số hoá đơn bán lẻ giảm từ {vn(pr['hd_h1'])} xuống "
          f"{vn(pr['hd_h2'])}/ngày ({pct(pr['hd_h2']/pr['hd_h1']-1)}) trong khi giá trị mỗi hoá đơn gần như không đổi ({vn(pr['aov_h1']/1e3,1)} và "
          f"{vn(pr['aov_h2']/1e3,1)} nghìn đồng). Như vậy **doanh thu giảm vì ít khách hơn chứ không phải khách mua ít đi**; sụt giảm có ở mọi khung "
          "giờ, cần chủ cửa hàng xác nhận nguyên nhân (đối thủ mới, dân cư thay đổi).")
    cky = rd("T3_cung_ky")
    tdoi = [f"{vn(r.iloc[2] - r.iloc[1], 1)} điểm %" if "Biên" in r.iloc[0] else pct(r["Thay đổi"]) for _, r in cky.iterrows()]
    cky2 = pd.DataFrame({"Chỉ tiêu": cky["Chỉ tiêu"], cky.columns[1]: cky.iloc[:, 1].map(lambda x: vn(x, 1)),
                         cky.columns[2]: cky.iloc[:, 2].map(lambda x: vn(x, 1)), "Thay đổi": tdoi})
    rep.p("So sánh **cùng kỳ** trên cùng khoảng ngày của hai năm (" + rep.next_table() + ") giúp loại bỏ ảnh hưởng mùa vụ.", indent=True)
    rep.table(cky2, f"So sánh cùng kỳ {cky.columns[1]} và {cky.columns[2]}", widths=[7, 3, 3, 2.5])
    rep.p(f"Số hoá đơn bán lẻ giảm {pct(-ck['Hoá đơn bán lẻ / ngày'])} nhưng giá trị mỗi hoá đơn tăng {pct(ck['Giá trị mỗi hoá đơn bán lẻ (nghìn đ)'])}, "
          f"nên doanh thu bán lẻ chỉ giảm {pct(-ck['Doanh thu bán lẻ / ngày (triệu đ)'])}; doanh thu đơn lớn tăng {pct(ck['Doanh thu đơn lớn / ngày (triệu đ)'])}.")
    # 4.2 kênh
    k = fe["kenh"]; dl = fe["don_lon"]
    rep.h2("3.2. Hai kênh bán: bán lẻ và đơn lớn")
    rep.figure(FIG / "H3_3_phan_phoi_hoa_don.png", "Phân phối giá trị hoá đơn theo kênh")
    rep.p(f"Hoá đơn bán lẻ có trung vị {vn(t['aov_ban_le_tv'])} đồng (trung bình {vn(t['aov_ban_le'])} đồng). Cửa hàng có {vn(dl['so_don'])} đơn lớn "
          f"(khoảng {vn(dl['don_thang_tb'])} đơn/tháng, trung vị {vn(dl['dt_tv'])} đồng), đóng góp {pct(k['DON_LON']['ty_trong_dt'])} doanh thu với biên "
          f"{pct(k['DON_LON']['bien_ln'])}, thấp hơn bán lẻ ({pct(k['BAN_LE']['bien_ln'])}). Đơn lớn xuất hiện không đều nên cần quản lý như một kênh riêng.")
    # 4.3 giờ thứ
    rep.h2("3.3. Mẫu hình theo giờ và thứ trong tuần")
    rep.figure(FIG / "H3_4_gio_thu.png", "Số hoá đơn bán lẻ trung bình theo giờ và thứ trong tuần")
    rep.p(f"Cửa hàng đông nhất lúc {g['gio_dinh']}h ({vn(g['hd_gio_dinh'],1)} hoá đơn/giờ); khung 17h–21h chiếm {pct(g['ty_trong_17_21'])} số hoá đơn bán lẻ. "
          f"{g['thu_cao']} đông nhất, {g['thu_thap']} vắng nhất.")
    tai = rd("T3_tai_nhan_vien_theo_gio")
    tai = tai[tai.gio.between(7, 22)]
    rep.p(f"Tải mỗi nhân viên cao nhất lúc {g['hd_moi_nv_max_gio']}h ({vn(g['hd_moi_nv_max'],1)} hoá đơn/người/giờ), gấp khoảng 1,5 lần khung "
          "8h–15h, nên cần thêm người đứng quầy 16h–20h và dùng khung 13h–15h để nhận hàng, kiểm kho.")
    # 4.4 ngành
    rep.h2("3.4. Cơ cấu ngành hàng")
    ng = rd("T3_nganh")
    ng2 = pd.DataFrame({"Ngành": ng["nganh"], "Số mã": ng["so_ma"], "Doanh thu (tr.đ)": ng["dt"].map(trieu), "Tỷ trọng": ng["ty_trong_dt"].map(pct),
                        "Lợi nhuận (tr.đ)": ng["ln"].map(trieu), "Biên LN": ng["bien"].map(pct)})
    rep.table(ng2, "Doanh thu và biên lợi nhuận theo ngành hàng (bán lẻ + đơn lớn)", font=10)
    nt = b["nganh_top"]
    rep.p(f"Đồ uống ({pct(nt['Đồ uống']['ty_trong_dt'])}) và bánh kẹo, snack ({pct(nt['Bánh, kẹo, snack']['ty_trong_dt'])}) là hai trụ cột doanh thu "
          "(biên khoảng 12%); dầu ăn, gia vị và sữa có biên dưới 5%. Thuốc lá chỉ có 17 mã nhưng chiếm 6,5% doanh thu và kéo khách vào cửa hàng.")
    # 4.5 biên
    rep.h2("3.5. Ma trận doanh thu × biên lợi nhuận và các nhóm hàng thua lỗ")
    rep.figure(FIG / "H3_5_ma_tran_bien.png", "Ma trận doanh thu × biên lợi nhuận của nhóm hàng cấp 2", width=15)
    o = rd("T3_o_ma_tran")
    o2 = pd.DataFrame({"Ô": o["o"], "Số nhóm": o["so_nhom"], "Doanh thu (tr.đ)": o["dt"].map(trieu), "Tỷ trọng DT": o["ty_trong_dt"].map(pct),
                       "Biên LN": o["bien"].map(pct)})
    rep.table(o2, "Phân nhóm hàng cấp 2 theo ma trận doanh thu × biên lợi nhuận",
              note=f"Đường chia: doanh thu trung vị giữa các nhóm ({trieu(b['dt_tv_nhom2'])} triệu đồng) và biên chung của cửa hàng ({pct(b['bien_chung'])}).")
    rep.p(f"Nhóm “ngôi sao” ({o.set_index('o').loc['Ngôi sao','so_nhom']} nhóm: nước ngọt, snack, bánh, kẹo…) tạo "
          f"{pct(o.set_index('o').loc['Ngôi sao','ty_trong_dt'])} doanh thu với biên {pct(o.set_index('o').loc['Ngôi sao','bien'])} – không được để hết hàng. "
          f"Nhóm “lời mỏng” (thuốc lá, sữa nước, gia vị…) chiếm {pct(o.set_index('o').loc['Lời mỏng – bán nhiều','ty_trong_dt'])} doanh thu nhưng biên "
          f"chỉ {pct(o.set_index('o').loc['Lời mỏng – bán nhiều','bien'])}, cần rà giá bán. "
          f"Có {b['so_nhom_lo']} nhóm đang lỗ: " + "; ".join(f"{r['nhom2']} ({pct(r['bien'])})" for r in b["nhom_lo"]) + ".")
    tgv = rd("T3_tang_gia_von")
    tgv2 = pd.DataFrame({"Tỷ số giá vốn / giá bán thực": tgv["tang"], "Số dòng": tgv["so_dong"].map(vn), "Doanh thu (tr.đ)": tgv["dt"].map(trieu),
                         "Tỷ trọng DT": tgv["ty_trong_dt"].map(pct), "Lợi nhuận (tr.đ)": tgv["ln"].map(trieu)})
    rep.p("Phần lớn khoản lỗ đến từ các dòng có giá vốn **cao gấp 1,5–3 lần giá bán** – mức cửa hàng gần như không bao giờ chủ động bán ("
          + rep.next_table() + ").")
    rep.table(tgv2, "Phân tầng dòng bán (bán lẻ và đơn lớn) theo tỷ số giá vốn / giá bán thực", widths=[6.5, 2, 2.6, 2.2, 2.7])
    tg = fe["tang_gia_von"]
    lo = rd("T3_ma_hang_lo_nhieu_nhat", dtype={"ma_hang": str}).head(8)
    lo2 = pd.DataFrame({"Mã hàng": lo["ten_hang"].str.slice(0, 48), "Nhóm cấp 2": lo["nhom2"], "Doanh thu (tr.đ)": lo["dt"].map(lambda x: trieu(x, 2)),
                        "Lợi nhuận (tr.đ)": lo["ln"].map(lambda x: trieu(x, 2)), "Biên": lo["bien"].map(pct)})
    rep.table(lo2, "Tám mã hàng lỗ nhiều nhất trong kỳ", font=10)
    rep.p(f"Tầng này chỉ chiếm {pct(tg['bang']['1,5–3,0 (nghi sai giá vốn)']['ty_trong_dt'])} doanh thu nhưng gây lỗ {trieu(-tg['lo_nghi_sai'])} triệu đồng "
          "(ví dụ một số dòng dầu đậu nành can 5L bán khoảng 200 nghìn đồng nhưng giá vốn ghi 280 nghìn đồng) – nhiều khả năng giá vốn ghi theo "
          f"thùng/lốc hoặc giá nhập cũ. Nếu loại tầng này, biên thực của cửa hàng là **{pct(tg['bien_neu_bo_nghi'])}** thay vì {pct(t['bien_ln'])}. "
          f"Tầng này gồm {vn(tg['so_ma_nghi'])} mã, nhưng chỉ {vn(tg['so_ma_80_lo'])} mã đã chiếm 80% khoản lỗ – cửa hàng nên ưu tiên đối chiếu giá "
          "vốn của các mã này với hoá đơn nhập.")
    # 4.6 ABC-XYZ
    rep.h2("3.6. Phân loại ABC – XYZ theo mã hàng")
    rep.figure(FIG / "H3_6_abc_xyz.png", "Đường cong Pareto doanh thu bán lẻ và ma trận ABC – XYZ")
    ab = rd("T3_abc")
    ab2 = pd.DataFrame({"Nhóm": ab["abc"], "Số mã": ab["so_ma"].map(vn), "Tỷ trọng mã": ab["ty_trong_ma"].map(pct), "Doanh thu (tr.đ)": ab["dt"].map(trieu),
                        "Tỷ trọng DT": ab["ty_trong_dt"].map(pct), "Trung vị % ngày có bán": ab["ngay_tv"].map(pct)})
    rep.table(ab2, "Kết quả phân loại ABC theo doanh thu bán lẻ")
    rep.p(f"{vn(a['a']['A']['so_ma'])} mã nhóm A ({pct(a['a']['A']['ty_trong_ma'])} số mã) tạo 80% doanh thu, nhưng trung vị mỗi mã A chỉ có bán ở "
          f"{pct(a['a']['A']['ngay_tv'])} số ngày; chỉ {a['ax_so_ma']} mã thuộc ô AX (đều), còn {vn(a['az_so_ma'])} mã AZ chiếm {pct(a['az_dt'])} doanh thu. "
          "Vì vậy dự báo từng mã sẽ có sai số lớn: kế hoạch nhập nên lập ở cấp nhóm cấp 3, và tồn kho an toàn đặt theo mức phục vụ ABC (A 98%, B 95%, C 90%).")
    # 4.7 lễ Tết
    rep.h2("3.7. Ảnh hưởng của Tết và các dịp lễ")
    rep.figure(FIG / "H3_7_tet.png", "Doanh thu bán lẻ theo ngày quanh Tết Bính Ngọ 2026")
    tn = rd("T3_he_so_tet_nganh")
    tn2 = pd.DataFrame({"Ngành": tn["nganh"], "Hệ số SL 14 ngày trước Tết": tn["hs_sl_truoc"].map(lambda x: vn(x, 2)),
                        "Hệ số DT 14 ngày trước Tết": tn["hs_dt_truoc"].map(lambda x: vn(x, 2)), "Hệ số SL 10 ngày sau mùng 1": tn["hs_sl_sau"].map(lambda x: vn(x, 2)),
                        "Tỷ trọng DT": tn["ty_trong_dt"].map(pct)})
    rep.table(tn2, "Hệ số Tết theo ngành hàng", font=10, note="Hệ số = TB mỗi ngày mở cửa trong giai đoạn ÷ TB ngày thường ngoài vùng −30/+20 ngày quanh Tết (mùng 1 là 17/02/2026).")
    rep.p(f"Trong 14 ngày trước Tết, doanh thu tăng {vn(tet['hs_dt_truoc'],2)} lần nhưng số lượng chỉ tăng {vn(tet['hs_sl_truoc'],2)} lần: khách mua "
          "món giá trị cao hơn chứ không mua nhiều hơn hẳn. Vì vậy nhập hàng Tết phải theo hệ số số lượng; theo hệ số doanh thu sẽ nhập dư khoảng 40%.")
    rep.figure(FIG / "H3_8_he_so_le.png", "Hệ số bán lẻ trong cửa sổ các dịp lễ so với ngày thường")
    hs = rd("T3_he_so_le")
    hs_tang = hs[hs.he_so_sl > 1].sort_values("he_so_sl", ascending=False)
    rep.p(f"Trong {len(hs)} dịp lễ có dữ liệu, {int((hs.he_so_sl < 1).sum())} dịp làm **giảm** lượng bán (mạnh nhất 20–30% ở Rằm tháng Giêng, "
          "Đoan Ngọ, Trung thu, Vu Lan), có lẽ vì khách về quê hoặc mua đồ lễ ở chợ; chỉ "
          + ", ".join(f"{r.ten_dip} (×{vn(r.he_so_sl, 2)})" for r in hs_tang.itertuples()) + " làm tăng. Hệ số dùng cho dự báo được "
          "co về 1 (ví dụ Trung thu ×0,89 thay vì ×0,78).")
    # 4.8 giỏ hàng
    gh = fe["gio_hang"]
    rep.h2("3.8. Phân tích giỏ hàng")
    lu = rd("T3_luat_ket_hop").head(12)
    lu2 = pd.DataFrame({"Tiền đề (A)": lu["A"], "Kết luận (B)": lu["B"], "Hỗ trợ": lu["support"].map(lambda x: pct(x, 2)),
                        "Tin cậy": lu["confidence"].map(pct), "Lift": lu["lift"].map(lambda x: vn(x, 2)), "Số HĐ": lu["so_hd"].map(vn)})
    rep.p(f"FP-Growth chạy trên {vn(gh['so_hd'])} hoá đơn bán lẻ có từ hai nhóm hàng trở lên (độ hỗ trợ ≥ 1%, lift ≥ 1,2), cho {gh['so_luat']} luật ("
          + rep.next_table() + ").")
    rep.table(lu2, "Các luật kết hợp có lift cao nhất (nhóm hàng cấp 3)", font=10)
    rep.p("Một số luật lift cao thực chất là cùng loại hàng bị tách thành hai nhóm trên KiotViet (“Mì ăn liền” và “Mì, bún, phở, cháo ăn liền”). "
          "Các luật có ý nghĩa kinh doanh: **thuốc lá → nước giải khát** (4.368 hoá đơn, tin cậy 57%), **mì gói ↔ xúc xích** (lift 1,8), **sữa tươi → bánh**. "
          "Khuyến nghị: đặt tủ nước gần quầy thu ngân – thuốc lá; trưng bày combo mì + xúc xích, sữa + bánh.")
    # 4.9 hết hàng
    hh = fe["het_hang"]
    rep.h2("3.9. Dấu hiệu hết hàng")
    rep.p("Dữ liệu không có tồn kho, nên hết hàng được suy ra từ chuỗi ngày không bán bất thường: với mã có bán ở tỷ lệ p số ngày, xác suất gặp "
          "L ngày liền không bán là (1 − p)^L; chuỗi từ 7 ngày trở lên có xác suất dưới 0,1% được đánh dấu nghi hết hàng.")
    hht = rd("T3_nghi_het_hang", dtype={"ma_hang": str}).head(8)
    hht2 = pd.DataFrame({"Mã hàng": hht["ten"].str.slice(0, 42).str.replace("/", " / "), "ABC": hht["abc"],
                         "Giai đoạn": pd.to_datetime(hht["tu"]).dt.strftime("%d/%m/%y") + " – " + pd.to_datetime(hht["den"]).dt.strftime("%d/%m/%y"),
                         "Số ngày": hht["so_ngay"], "% ngày có bán": hht["p_ngay_co_ban"].map(pct),
                         "DT mất (tr.đ)": hht["dt_mat_uoc_tinh"].map(lambda x: trieu(x, 1))})
    rep.table(hht2, "Các giai đoạn nghi hết hàng có doanh thu bị mất ước tính lớn nhất", font=10)
    rep.p(f"{hh['so_ma_co_giai_doan']} mã có ít nhất một giai đoạn nghi hết hàng (trong đó {hh['so_ma_A_co_giai_doan']} mã nhóm A); "
          f"{hh['so_ma_ngung_cuoi_ky']} mã không bán tới cuối kỳ. Doanh thu mất ước tính tối đa khoảng {trieu(hh['dt_mat_uoc_tinh'] / 1e3, 2)} tỷ đồng "
          "(cận trên, vì khách có thể mua mã thay thế). Danh sách được đưa vào bảng cảnh báo (Mục 4.8) để chủ cửa hàng xác nhận.")
    # 4.10 kiểu nhu cầu
    rep.h2("3.10. Khám phá dữ liệu phục vụ mô hình dự báo")
    rep.figure(FIG / "H3_9_syntetos_boylan.png", "Phân loại kiểu nhu cầu Syntetos–Boylan của nhóm hàng cấp 3", width=13)
    kn3 = rd("T3_kieu_nhu_cau_nhom3"); knm = rd("T3_kieu_nhu_cau_ma_hang").set_index("kieu")
    kk = pd.DataFrame({"Kiểu nhu cầu": kn3["kieu"], "Số nhóm cấp 3": kn3["so"], "Tỷ trọng SL (nhóm)": kn3["ty_trong_sl"].map(pct),
                       "Số mã hàng": kn3["kieu"].map(knm["so"]).fillna(0).astype(int), "Tỷ trọng SL (mã)": kn3["kieu"].map(knm["ty_trong_sl"]).map(pct)})
    rep.table(kk, "Kết quả phân loại kiểu nhu cầu ở cấp nhóm hàng cấp 3 và cấp mã hàng")
    gd_cuc = knm.reindex(["Intermittent (gián đoạn)", "Lumpy (cục)"])["ty_trong_sl"].sum()
    rep.p(f"Ở cấp mã hàng không có mã nào thuộc kiểu đều; {pct(gd_cuc)} sản lượng thuộc kiểu gián đoạn hoặc cục. Gộp lên nhóm cấp 3 thì 10 nhóm đều "
          "chiếm hơn nửa sản lượng. Do đó cần thử các phương pháp cho nhu cầu gián đoạn và lập kế hoạch ở cấp nhóm.")
    # 4.11 mua sỉ
    ms = fe["mua_si"]
    rep.h2("3.11. Mặt hàng hay được mua sỉ")
    mm = rd("T3_mua_si_muc").set_index("muc").reindex(["Thường xuyên", "Thỉnh thoảng", "Một lần"]).reset_index()
    mm2 = pd.DataFrame({"Mức": mm["muc"], "Số mã": mm["so_ma"], "Số lần mua sỉ": mm["so_lan"].map(vn), "Doanh thu sỉ (tr.đ)": mm["dt"].map(trieu),
                        "Tỷ trọng DT sỉ": mm["ty_trong_dt_si"].map(pct)})
    rep.p(f"Mã có đơn sỉ ở ít nhất {int(np.ceil(ms['so_thang']/2))}/{ms['so_thang']} tháng được xếp “thường xuyên”; từ hai lần trở lên là "
          "“thỉnh thoảng”; còn lại là “một lần”.")
    rep.table(mm2, "Phân mức các mã hàng được mua sỉ")
    si = rd("T3_mua_si", dtype={"ma_hang": str})
    si = si[si.muc == "Thường xuyên"].sort_values(["so_thang", "so_lan"], ascending=False).head(10)
    si2 = pd.DataFrame({"Mã hàng": si["ten"].str.slice(0, 44), "Số lần": si["so_lan"], "Số tháng": si["so_thang"], "SL trung vị/lần": si["sl_tv"].map(lambda x: vn(x, 0)),
                        "% SL qua sỉ": si["ty_le_qua_si"].map(pct), "Dự phòng": si["du_phong"].map(vn)})
    rep.table(si2, "Mười mã hàng được mua sỉ thường xuyên nhất", font=10)
    rep.p(f"Chỉ {ms['muc']['Thường xuyên']['so_ma']} mã được mua sỉ thường xuyên nhưng chiếm {pct(ms['muc']['Thường xuyên']['ty_trong_dt_si'])} doanh thu sỉ; "
          f"ở các mã này trung vị {pct(ms['ty_le_qua_si_tv_thuong_xuyen'])} số lượng đi qua kênh sỉ. Đề xuất giữ thêm dự phòng bằng lượng trung vị của "
          f"một lần mua sỉ (khoảng {trieu(ms['muc']['Thường xuyên']['von'], 1)} triệu đồng vốn). Kiểm chứng: chọn mã bằng dữ liệu đến 04/2026 thì trong "
          f"3 tháng sau {ms['oos_so_ma_tai_phat']}/{ms['oos_so_ma_chon']} mã thật sự có đơn sỉ trở lại và lượng dự phòng đáp ứng trọn "
          f"{pct(ms['oos_ty_le_lan_du'])} số lần mua.")
    # 4.12 khuyến nghị
    rep.h2("3.12. Tổng hợp khuyến nghị kinh doanh")
    rep.p("Các khuyến nghị rút ra từ phân tích được tổng hợp ở " + rep.next_table() + ", xếp theo mức ưu tiên.")
    kn = pd.DataFrame([
        ("1", f"Đối chiếu giá vốn {vn(tg['so_ma_80_lo'])} mã chiếm 80% khoản lỗ ở tầng giá vốn 1,5–3 lần giá bán; sửa trên KiotViet", f"Lỗ {trieu(-tg['lo_nghi_sai'],0)} tr.đ; biên thực {pct(tg['bien_neu_bo_nghi'])}", "Rất cao"),
        ("2", "Rà giá bán các nhóm đang lỗ: " + ", ".join(r["nhom2"] for r in fe["bien"]["nhom_lo"]), f"{fe['bien']['so_nhom_lo']} nhóm cấp 2 đang lỗ (Mục 3.5)", "Cao"),
        ("3", "Kiểm kho các mã nhóm A trong danh sách nghi hết hàng", f"{hh['so_ma_A_co_giai_doan']} mã A có giai đoạn nghi hết", "Cao"),
        ("4", "Áp dụng Min/Max cho mã A, B; giữ dự phòng cho mã hay mua sỉ", "Chương 4; Mục 3.11", "Cao"),
        ("5", "Tìm hiểu nguyên nhân lượng khách giảm; chương trình giữ chân khách quen", f"Hoá đơn/ngày giảm {pct(-ck['Hoá đơn bán lẻ / ngày'])} so với cùng kỳ", "Trung bình"),
        ("6", "Tăng người đứng quầy 16h–20h; nhận hàng, kiểm kho 13h–15h", "Mục 3.3", "Trung bình"),
        ("7", "Bày tủ nước cạnh quầy thuốc lá; combo mì + xúc xích, sữa + bánh", "Mục 3.8", "Trung bình"),
        ("8", "Nhập hàng Tết theo hệ số số lượng, không theo doanh thu", f"SL ×{vn(tet['hs_sl_truoc'],2)} so với DT ×{vn(tet['hs_dt_truoc'],2)}", "Theo mùa"),
        ("9", "Chuẩn hoá cây nhóm hàng (gộp nhóm trùng, bổ sung cấp 3)", "Mục 2.4.3; 3.8", "Thấp")],
        columns=["STT", "Khuyến nghị", "Căn cứ", "Ưu tiên"])
    rep.table(kn, "Tổng hợp khuyến nghị cho cửa hàng", source="Nguồn: Em đề xuất dựa trên kết quả Chương 3.", widths=[1, 8, 5, 2], font=10, align_num=False)
    rep.h2("3.13. Tổng kết Chương 3")
    rep.p("Chương 3 trả lời câu hỏi nghiên cứu thứ hai: lượng khách bán lẻ giảm trong khi giá trị hoá đơn giữ vững; đơn lớn quan trọng nhưng "
          "biên thấp; giá vốn sai làm méo lợi nhuận; nhu cầu cấp mã rất thưa; một nhóm nhỏ mã cần dự phòng cho khách sỉ. Đây là đầu vào cho Chương 4.")


# ============================== CHƯƠNG 5 ==============================
def chuong5(rep, fe, ff, fi, fs):
    n3, mh = ff["nhom3"], ff["ma_hang"]
    rep.h1("CHƯƠNG 4: MÔ HÌNH DỰ BÁO NHU CẦU, CHÍNH SÁCH TỒN KHO VÀ ỨNG DỤNG WEB")
    rep.h2("4.1. Thiết kế thực nghiệm")
    rep.h3("4.1.1. Đơn vị dự báo và biến mục tiêu")
    rep.p(f"Biến mục tiêu là **số lượng bán lẻ theo ngày**, dự báo ở hai cấp: {n3['so_chuoi']} nhóm hàng cấp 3 (lập kế hoạch nhập) và "
          f"{vn(mh['so_chuoi'])} mã hàng nhóm A, B (tính tồn kho an toàn). Chân trời 7 ngày khớp chu kỳ nhập hàng hằng tuần; ngày đóng cửa không được chấm điểm.")
    rep.h3("4.1.2. Đặc trưng của LightGBM")
    rep.table(pd.DataFrame([
        ("Mức bán gần đây", "TB 7, 28, 56, 112 ngày; số bán ngày mốc cắt; TB cùng thứ 4 tuần", "Chỉ dữ liệu ≤ mốc cắt"),
        ("Độ thưa", "Tỷ lệ ngày có bán 28 ngày; số ngày từ lần bán cuối", "Nhận biết hàng gián đoạn, hàng đang hết"),
        ("Xu hướng", "TB7/TB56; lượng khách cửa hàng 7 ngày / 56 ngày", "Bắt được giai đoạn khách giảm"),
        ("Lịch", "Thứ trong tuần, ngày trong tháng, số ngày tới h, cờ cửa sổ lễ", "Lịch lễ Âm/Dương biết trước"),
        ("Định danh", "Mã chuỗi, ngành hàng, kiểu nhu cầu (biến phân loại)", "Mô hình toàn cục học chéo")],
        columns=["Nhóm đặc trưng", "Đặc trưng", "Ghi chú"]), "Các đặc trưng đầu vào của mô hình LightGBM", source="Nguồn: Em thiết kế.", align_num=False, font=10)
    rep.p("LightGBM dùng 450 cây, tốc độ học 0,04, với hai hàm mất mát Poisson và Tweedie (p = 1,3).")
    rep.h3("4.1.3. Thiết kế kiểm định")
    rep.figure(FIG / "H4_1_thiet_ke_kiem_dinh.png", "Thiết kế kiểm định trượt theo thời gian 12 tuần", source="Nguồn: Em thiết kế.")
    rep.p(f"Có 12 mốc cắt theo tuần ({pd.Timestamp(n3['goc_dau']):%d/%m/%Y} – {pd.Timestamp(n3['goc_cuoi']):%d/%m/%Y}): 4 mốc đầu để **chọn mô hình** "
          "(cấp nhóm: WAPE tuần thấp nhất với |Bias| ≤ 10%; cấp mã: RMSE ngày, Mục 4.4), 8 mốc sau chỉ để **chấm điểm**. Quy tắc chọn được cố định trước khi chạy.")
    # kết quả nhóm 3
    rep.h2("4.2. Kết quả so sánh mô hình ở cấp nhóm hàng cấp 3")
    d = pd.DataFrame(n3["diem"])
    def bang_diem(df, gd):
        x = df[df.giai_doan == gd].sort_values("WAPE_tuan")
        return pd.DataFrame({"Mô hình": x["mo_hinh"].map(TEN), "WAPE tuần": x["WAPE_tuan"].map(pct), "WAPE ngày": x["WAPE"].map(pct),
                             "MAE": x["MAE"].map(lambda v: vn(v, 2)), "RMSE": x["RMSE"].map(lambda v: vn(v, 2)), "MASE": x["MASE"].map(lambda v: vn(v, 3)),
                             "Bias": x["Bias"].map(pct)})
    rep.table(bang_diem(d, "chon"), "Sai số các mô hình ở giai đoạn chọn (4 tuần) – cấp nhóm hàng cấp 3", font=9.5)
    ch = n3["mo_hinh_chon"]; dc = d[d.giai_doan == "cham"].set_index("mo_hinh"); dch = d[d.giai_doan == "chon"].set_index("mo_hinh")
    rep.p(f"Ở giai đoạn chọn, {TEN(ch)} có WAPE theo tuần thấp nhất ({pct(dch.loc[ch,'WAPE_tuan'])}) với độ lệch {pct(dch.loc[ch,'Bias'])}, nên được chọn.")
    rep.table(bang_diem(d, "cham"), "Sai số các mô hình ở giai đoạn chấm điểm (8 tuần) – cấp nhóm hàng cấp 3", font=9.5)
    rep.figure(FIG / "H4_2_so_sanh_mo_hinh.png", "So sánh WAPE theo tuần của các mô hình trên 8 tuần chấm điểm")
    best = dc["WAPE_tuan"].idxmin()
    kd = n3["kiem_dinh_vs_MA28"]
    rep.p(f"Trên 8 tuần chấm điểm, mô hình được chọn đạt WAPE tuần {pct(dc.loc[ch,'WAPE_tuan'])}, thấp hơn cách nhẩm MA28 ({pct(dc.loc['MA28','WAPE_tuan'])}) "
          f"{vn((dc.loc['MA28','WAPE_tuan']-dc.loc[ch,'WAPE_tuan'])*100,1)} điểm phần trăm. Tuy nhiên: (i) mô hình tốt nhất ở giai đoạn này là {TEN(best)} "
          f"({pct(dc.loc[best,'WAPE_tuan'])}), cho thấy chênh lệch giữa các mô hình tốt là nhỏ; (ii) mọi mô hình đều dự báo cao hơn thực tế ({rep.next_fig()}), có thể do lượng "
          f"khách giảm trong tháng 06–07/2026; (iii) kiểm định hai phía Wilcoxon (p = {vn(kd['wilcoxon_p'],3)}) và Diebold–Mariano có hiệu chỉnh mẫu nhỏ "
          f"(p = {vn(kd['dm_p'],3)}) cho thấy chênh lệch so với MA28 **chưa có ý nghĩa thống kê** ở mức 5%.")
    rep.figure(FIG / "H4_3_du_bao_tong.png", "Dự báo và thực tế tổng số lượng bán lẻ toàn cửa hàng trong 12 tuần kiểm định")
    # theo kiểu & cấp gộp
    rep.h2("4.3. Sai số theo kiểu nhu cầu và theo cấp gộp")
    tk = rd("T4_theo_kieu_nhom3")
    tk = tk.pivot_table(index="kieu", columns="mo_hinh", values="WAPE_tuan").reset_index()
    cols = [c for c in [ch, "LGBM_Poisson", "SES", "SBA", "MA28"] if c in tk.columns]
    tk2 = pd.DataFrame({"Kiểu nhu cầu": tk["kieu"]})
    for c in dict.fromkeys(cols):
        tk2[{"LGBM_Tweedie": "LightGBM Tweedie", "LGBM_Poisson": "LightGBM Poisson", "MA28": "MA28 (cách nhẩm)"}.get(c, c)] = tk[c].map(pct)
    rep.table(tk2, "WAPE theo tuần trên 8 tuần chấm điểm, theo kiểu nhu cầu (cấp nhóm hàng cấp 3)", font=9.5)
    tki = tk.set_index("kieu").reindex(["Intermittent (gián đoạn)", "Lumpy (cục)"])
    dl_ = ((tki["MA28"] - tki[ch]) * 100).round(1); ds_ = ((tki["MA28"] - tki["SES"]) * 100).round(1)
    rg = lambda s: vn(s.min(), 1) if s.min() == s.max() else f"{vn(s.min(), 1)}–{vn(s.max(), 1)}"
    rep.p(f"Không có mô hình nào thắng ở mọi kiểu nhu cầu: ở nhóm gián đoạn và cục, {TEN(ch)} tốt hơn cách nhẩm {rg(dl_)} điểm phần trăm và "
          f"SES tốt hơn {rg(ds_)} điểm phần trăm; ở nhóm "
          "đều, SBA và SES tốt ngang LightGBM. SBA kém ở các nhóm theo mùa đã ngừng bán – nhược điểm mà TSB khắc phục (Teunter và cộng sự, 2011).")
    cg = rd("T4_cap_gop").pivot_table(index="cap", columns="mo_hinh", values="WAPE_tuan").reindex(["Nhóm cấp 3", "Ngành hàng", "Toàn cửa hàng"]).reset_index()
    cg2 = pd.DataFrame({"Cấp gộp": cg["cap"]})
    for c in dict.fromkeys([ch, "LGBM_Poisson", "SBA", "MA28", "SMA_thu"]):
        if c in cg:
            cg2[TEN(c)] = cg[c].map(pct)
    rep.table(cg2, "WAPE theo tuần theo cấp gộp trên 8 tuần chấm điểm", font=9.5)
    tch = cg.set_index("cap").loc["Toàn cửa hàng"]
    don_gian = [c for c in ["SBA", "MA28", "SMA_thu"] if c in tch.index and tch[c] < tch[ch]]
    rep.p(f"Sai số giảm mạnh khi gộp lên: {pct(cg.set_index('cap').loc['Nhóm cấp 3', ch], 0)} ở nhóm cấp 3, "
          f"{pct(cg.set_index('cap').loc['Ngành hàng', ch], 0)} ở ngành và {pct(tch[ch])} ở toàn cửa hàng. Ở cấp toàn cửa hàng, "
          + (f"phương pháp đơn giản còn tốt hơn LightGBM (" + ", ".join(f"{TEN(c)} {pct(tch[c])}" for c in don_gian) + "), " if don_gian else "")
          + "nên LightGBM chỉ nên dùng để lập kế hoạch nhập theo nhóm hàng, không dùng để dự báo tổng cửa hàng.")
    # mã hàng
    rep.h2("4.4. Kết quả ở cấp mã hàng nhóm A, B")
    dm = pd.DataFrame(mh["diem"])
    rep.table(bang_diem(dm, "cham"), "Sai số các mô hình ở giai đoạn chấm điểm – cấp mã hàng nhóm A, B", font=9.5)
    chm = mh["mo_hinh_chon"]; dmc = dm[dm.giai_doan == "cham"].set_index("mo_hinh")
    dmh = dm[dm.giai_doan == "chon"].set_index("mo_hinh")
    wape_pick = dmh[dmh.Bias.abs() <= C.NGUONG_BIAS_CHON]["WAPE_tuan"].idxmin()
    rep.p(f"Ở cấp mã, dự báo cung cấp nhu cầu nền d và độ lệch σ cho tồn kho an toàn, nên tiêu chí chọn là **RMSE ngày** (vẫn |Bias| ≤ 10%). "
          f"Nếu dùng WAPE tuần, mô hình được chọn sẽ là {TEN(wape_pick)} – dự báo bằng 0 cho mọi mã không bán tuần trước nên không dùng được cho tồn kho.")
    rep.p(f"Sai số cấp mã lớn hơn nhiều (WAPE tuần 75–80%), đúng như dự đoán từ ABC–XYZ. Mô hình được chọn là {TEN(chm)} (WAPE tuần "
          f"{pct(dmc.loc[chm,'WAPE_tuan'])}, RMSE {vn(dmc.loc[chm,'RMSE'],2)}, bias {pct(dmc.loc[chm,'Bias'])}). Dự báo cấp mã chủ yếu dùng để "
          "**ước lượng độ biến động (σ)**, không nên coi là con số chắc chắn.")
    # SHAP
    rep.h2("4.5. Giải thích mô hình")
    rep.figure(FIG / "H4_4_shap.png", "Mức ảnh hưởng trung bình của các đặc trưng trong LightGBM (|SHAP| trung bình)")
    vd = fs["vi_du"]
    rep.p("Ba yếu tố ảnh hưởng mạnh nhất là trung bình 7 ngày gần nhất, đặc tính riêng của nhóm hàng và số ngày kể từ lần bán cuối; các đặc trưng lịch "
          f"và lượng khách có ảnh hưởng nhỏ hơn nhiều. Ví dụ nhóm {vd['nhom']} ngày {pd.Timestamp(vd['ngay']):%d/%m/%Y} được dự báo "
          f"{vn(vd['pred'],0)} sản phẩm, chủ yếu do mức bán 7 ngày gần nhất.")
    # tồn kho
    rep.h2("4.6. Từ dự báo đến chính sách tồn kho")
    rep.h3("4.6.1. Tham số")
    rep.p(f"Chính sách được tính cho {vn(fi['so_ma'])} mã nhóm A, B với tham số ở {rep.next_table()}; thời gian chờ hàng và chi phí đặt hàng là giả "
          "định nên có phân tích độ nhạy.")
    rep.table(pd.DataFrame([("Nhu cầu ngày d", "Dự báo 7 ngày tới ÷ 7 (mô hình đã chọn, học lại trên toàn bộ dữ liệu)", "B06"),
                            ("σ", "Độ lệch chuẩn sai số dự báo ngày của từng mã trên 12 tuần kiểm định", "B05"),
                            ("Mức phục vụ / Z", "A: 98% (Z = 2,054); B: 95% (1,645); C: 90% (1,282)", "Silver và cộng sự (2017)"),
                            ("Thời gian chờ hàng L", f"{C.LEAD_TIME_MAC_DINH} ngày (độ nhạy 1 và 7 ngày)", "Giả định"),
                            ("Chi phí đặt hàng S", f"{vn(C.CHI_PHI_DAT_HANG)} đ/lần (độ nhạy 15.000 – 60.000 đ)", "Giả định"),
                            ("Chi phí lưu kho H", f"{pct(C.TY_LE_CHI_PHI_LUU,0)} giá vốn/năm", "Silver và cộng sự (2017)"),
                            ("Hàng tươi", "Sữa chua, rau củ, trái cây, thịt, trứng, đồ sơ chế, bánh mì: EOQ ≤ 7 ngày bán", "Hạn dùng ngắn")],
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
    rep.p(f"Tổng vốn tồn kho an toàn khoảng {trieu(fi['von_SS_tong'],1)} triệu đồng, vốn khi mọi mã ở mức Max khoảng {trieu(fi['von_Max_tong'],1)} "
          f"triệu đồng. Vốn tồn an toàn là {trieu(dnl[0]['von_SS'],1)}, {trieu(dnl[1]['von_SS'],1)} và {trieu(dnl[2]['von_SS'],1)} triệu đồng khi L = 1, 3, 7 "
          "ngày (tăng gần theo √L; lệch một chút do làm tròn lên ở từng mã), nên rút ngắn thời gian giao hàng là cách giảm vốn hiệu quả.")
    rep.p(f"Với chi phí đặt hàng giả định 30.000 đồng/lần và giá trị mỗi mã nhỏ, EOQ của nhiều mã lớn so với nhu cầu (chu kỳ đặt trung vị "
          f"{vn(tom.set_index('abc').loc['A','chu_ky_tv'],0)} ngày ở nhóm A). Trên thực tế cửa hàng nhập hàng hằng tuần và gộp nhiều mã trong một lần "
          "đặt, nên mức Max chỉ là trần tham khảo; lượng nhập mỗi tuần dùng đề xuất theo nhu cầu ở Mục 4.8.")
    rep.h2("4.7. Mức nhập theo phân vị và mô phỏng chính sách")
    rep.p("Với cách nhập theo tuần, đề tài bổ sung mức nhập theo phân vị newsvendor: mức nhập = dự báo tuần × hệ số phân vị τ = Cu/(Cu + Co), "
          "với Cu là lãi gộp mỗi sản phẩm, Co là chi phí lưu kho một tuần (hàng thường) hoặc 50% giá vốn (hàng tươi). Hệ số lấy từ giai đoạn chọn.")
    tau = rd("T4_tau")
    rep.p(f"Hàng thường có τ bị chặn ở 0,95; {fi['so_hang_tuoi']} mã hàng tươi có τ trung vị "
          f"{vn(tau.loc[tau.hang_tuoi == True, 'tau_tv'].iloc[0] if (tau.hang_tuoi == True).any() else np.nan, 2)}, nghĩa là nên nhập sát dự báo hơn.")
    rep.p("Năm cách nhập được mô phỏng trên 8 tuần chấm điểm, có chuyển tồn giữa các tuần; hàng tươi dư cuối tuần bị huỷ. Vì mỗi tuần nhập một "
          "lần, tồn kho an toàn trong mô phỏng tính cho 7 ngày (Z·σ·√7), với σ ước lượng chỉ từ giai đoạn chọn để không nhìn trước kết quả chấm điểm. "
          "Nhu cầu trong mô phỏng là số bán thực tế – cận dưới của nhu cầu thật.")
    sim = rd("T4_mo_phong")
    sim2 = pd.DataFrame({"Cách nhập": sim["chinh_sach"].str.replace(r" \(Z·σ·√7\)", "", regex=True), "Fill rate": sim["fill_rate"].map(pct),
                         "LN mất": sim["ln_mat_trieu"].map(lambda x: vn(x, 1)), "Lưu kho": sim["chi_phi_luu_trieu"].map(lambda x: vn(x, 1)),
                         "Huỷ": sim["hang_huy_trieu"].map(lambda x: vn(x, 1)), "Tổng chi phí": sim["tong_chi_phi_trieu"].map(lambda x: vn(x, 1)),
                         "Tồn TB": sim["ton_kho_tb_trieu"].map(lambda x: vn(x, 0))})
    rep.table(sim2, "Kết quả mô phỏng 8 tuần các cách nhập hàng cho mã nhóm A, B (chi phí và tồn kho: triệu đồng)",
              note="LN mất: lợi nhuận mất do thiếu hàng; Tồn TB: giá trị tồn kho bình quân theo giá vốn.")
    rep.figure(FIG / "H4_5_mo_phong.png", "Chi phí và tỷ lệ đáp ứng nhu cầu của các cách nhập hàng")
    s = sim.set_index("chinh_sach")
    a0, a1, a2, a3, a4 = s.index
    rep.p(f"Nhập đúng bằng dự báo điểm chỉ nâng fill rate từ {pct(s.loc[a0,'fill_rate'])} lên {pct(s.loc[a1,'fill_rate'])}. Thêm SS đưa fill rate "
          f"lên {pct(s.loc[a2,'fill_rate'])} nhưng huỷ {vn(s.loc[a2,'hang_huy_trieu'],1)} triệu đồng hàng tươi. Nhập theo phân vị cho fill rate cao nhất "
          f"({pct(s.loc[a3,'fill_rate'])}) và tổng chi phí thấp nhất ({vn(s.loc[a3,'tong_chi_phi_trieu'],1)} triệu đồng), nhưng tồn kho bình quân lên tới "
          f"{vn(s.loc[a3,'ton_kho_tb_trieu'],0)} triệu đồng – gấp {vn(s.loc[a3,'ton_kho_tb_trieu']/s.loc[a0,'ton_kho_tb_trieu'],1)} lần cách nhẩm, vượt "
          "khả năng xoay vốn của một cửa hàng nhỏ. Vì vậy em đề xuất **chính sách kết hợp**: hàng thường giữ SS theo ABC, hàng tươi nhập theo phân vị. "
          f"Chính sách này đạt fill rate {pct(s.loc[a4,'fill_rate'])}, giảm hàng thiếu {pct(1 - s.loc[a4,'hang_thieu_sl']/s.loc[a0,'hang_thieu_sl'])} và "
          f"tổng chi phí 8 tuần từ {vn(s.loc[a0,'tong_chi_phi_trieu'],1)} xuống {vn(s.loc[a4,'tong_chi_phi_trieu'],1)} triệu đồng so với cách nhẩm, với tồn "
          f"kho bình quân {vn(s.loc[a4,'ton_kho_tb_trieu'],0)} triệu đồng (cách nhẩm: {vn(s.loc[a0,'ton_kho_tb_trieu'],0)} triệu đồng). Nếu có thêm vốn, "
          "cửa hàng có thể chuyển dần sang nhập theo phân vị để tăng tỷ lệ đáp ứng. Chính sách kết hợp được thiết kế sau khi xem kết quả mô phỏng "
          "nên cần kiểm chứng khi áp dụng thật.")
    # cảnh báo
    rep.h2("4.8. Bảng cảnh báo tồn kho")
    cb = rd("T4_canh_bao_tom_tat")
    ten_cb = {"NGHI_DANG_HET_HANG": "Nghi đang hết hàng (mã A, B không bán tới cuối kỳ)", "BAN_LO_30_NGAY": "Bán lỗ trong 30 ngày gần nhất",
              "DU_PHONG_DON_SI": "Cần dự phòng cho đơn sỉ", "DIP_LE_SAP_TOI": "Dịp lễ trong 35 ngày tới"}
    cb2 = pd.DataFrame({"Mức": cb["muc"], "Loại cảnh báo": cb["loai"].map(ten_cb), "Số cảnh báo": cb["so_canh_bao"]})
    rep.p("Các cảnh báo được sinh tự động từ dữ liệu bán (" + rep.next_table() + ").")
    rep.table(cb2, "Các cảnh báo sinh ra từ dữ liệu đến ngày 02/08/2026", font=10)
    rep.p("Do dữ liệu không có số tồn kho, cảnh báo được chuyển thành đề xuất nhập hàng theo nhu cầu: lượng cần có 7 ngày = dự báo 7 ngày + SS (cộng thêm lượng dự phòng với mã hay được mua sỉ); "
          "người nhập hàng trừ đi phần còn trên kệ. Đề xuất xếp theo ưu tiên: (1) nghi hết hàng; (2) dự phòng đơn sỉ; (3) hàng tươi; (4) còn lại; "
          "mỗi đề xuất có thể duyệt hoặc bỏ qua kèm ghi chú.")
    rep.h2("4.9. Ứng dụng web")
    rep.p("Ứng dụng web gồm giao diện HTML, CSS, JavaScript (biểu đồ Chart.js) nhúng trong Streamlit, đọc số liệu đã tổng hợp từ quy trình "
          "phân tích; trang web không chứa tên nhân viên hay mã hoá đơn. Ứng dụng được triển khai công khai tại https://daiphuc.streamlit.app để "
          "chủ cửa hàng và giảng viên truy cập mà không cần cài đặt. Các màn hình được liệt kê ở " + rep.next_table() + ".")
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
        columns=["Màn hình", "Chức năng"]), "Các màn hình của ứng dụng web", source="Nguồn: Em xây dựng.", align_num=False, co_chu_toi_da=11)
    rep.p("Màn hình Tổng quan (" + rep.next_fig() + ") cho cái nhìn nhanh về kinh doanh và dẫn tới ba việc thường dùng; Danh mục sản phẩm "
          f"(Hình {rep.chuong}.{rep.n_hinh + 2}) cho biết Min/Max và dự báo của từng mã.")
    rep.figure(C.DIR_FIG / "H5_web_overview.png", "Màn hình Tổng quan của ứng dụng web", width=15.5, source="Nguồn: Em xây dựng.")
    rep.figure(C.DIR_FIG / "H5_web_catalog.png", "Màn hình Danh mục sản phẩm và chính sách tồn kho", width=15.5, source="Nguồn: Em xây dựng.")
    rep.p(f"Nhóm Dự báo AI ({rep.next_fig()}; Hình {rep.chuong}.{rep.n_hinh + 2}) hiển thị dự báo và thực tế trong 12 tuần kiểm định cùng bảng xếp hạng mô hình; trang Theo sản phẩm nêu ba nhóm mã cần chú ý.")
    rep.figure(C.DIR_FIG / "H5_web_forecast.png", "Màn hình Tổng quan dự báo", width=15.5, source="Nguồn: Em xây dựng.")
    rep.figure(C.DIR_FIG / "H5_web_fcsku.png", "Màn hình Dự báo theo sản phẩm", width=15.5, source="Nguồn: Em xây dựng.")
    rep.p(f"Màn hình Đề xuất nhập hàng ({rep.next_fig()}) được dùng hằng tuần; Báo cáo cuối ngày (Hình {rep.chuong}.{rep.n_hinh + 2}) tóm tắt một ngày bán và so với cùng thứ tuần trước.")
    rep.figure(C.DIR_FIG / "H5_web_order.png", "Màn hình Đề xuất nhập hàng", width=15.5, source="Nguồn: Em xây dựng.")
    rep.figure(C.DIR_FIG / "H5_web_daily.png", "Màn hình Báo cáo cuối ngày", width=15.5, source="Nguồn: Em xây dựng.")
    vong_lap(rep)
    rep.h2("4.11. Thảo luận")
    rep.p("Với dữ liệu bán lẻ thưa, giá trị lớn nhất không nằm ở việc giảm thêm vài điểm sai số mà ở việc dùng độ bất định của dự báo để đặt "
          "tồn kho an toàn và mức nhập. LightGBM tốt hơn cách nhẩm ở cấp nhóm nhưng chưa có ý nghĩa thống kê – nhất quán với nhận định phương pháp "
          "đơn giản khó bị đánh bại ở dữ liệu ngắn (Petropoulos và cộng sự, 2022).")
    rep.h2("4.12. Tổng kết Chương 4")
    rep.p("Chương 4 trả lời câu hỏi nghiên cứu thứ ba và thứ tư: mô hình được chọn giảm sai số so với cách nhẩm nhưng chưa có ý nghĩa thống "
          "kê; chính sách kết hợp (SS cho hàng thường, phân vị cho hàng tươi) giảm rõ hàng thiếu và chi phí, đổi lại tồn kho bình quân tăng.")


def vong_lap(rep):
    """Mục 4.10 – vòng lặp tự đánh giá và học lại (số liệu từ lần chạy thử thật, outputs/facts_vong_lap.json)."""
    f = OUT / "facts_vong_lap.json"
    v = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    rep.h2("4.10. Vòng lặp tự đánh giá và học lại")
    rep.p("Mỗi lần chạy, dự báo 7 ngày của từng mã A, B được lưu lại. Khi nạp file KiotViet mới, hệ thống thực hiện bốn bước ("
          + rep.next_fig() + "):")
    rep.numbered(["Làm sạch file mới theo quy trình B01–B03.",
                  "Đối chiếu dự báo đã lưu với số bán thực tế, tính WAPE và độ lệch.",
                  "Học lại khi có từ 7 ngày dữ liệu mới, hoặc WAPE tuần vượt 1,2 lần mức kiểm định, hoặc độ lệch vượt ±15%.",
                  "Khi học lại: chạy lại kiểm định 12 mô hình, chọn theo quy tắc cố định, tính lại SS, ROP, EOQ, Min/Max và cảnh báo."])
    if v:
        dg = v["danh_gia"]
        rep.p(f"Để thử vòng lặp, em mô phỏng hai lần vận hành trên dữ liệu thật: lần 1 chỉ cho hệ thống thấy dữ liệu tới 26/07/2026 (hệ thống học "
              f"lại, chọn mô hình và lưu dự báo tuần 27/07–02/08); lần 2 nạp đủ dữ liệu tới 02/08/2026. Đối chiếu {vn(dg['so_ma'])} mã A, B của lần 1 "
              f"trong {dg['so_ngay']} ngày cho WAPE tuần {pct(dg['WAPE_tuan'])} và độ lệch {pct(dg['Bias'])}, so với mức tham chiếu {pct(v['tham_chieu'])} "
              f"(sai số kiểm định của lần 1). Hệ thống tự học lại vì đã có đủ 7 ngày dữ liệu mới"
              + (f" và độ lệch vượt ngưỡng ±15%" if abs(dg['Bias']) > 0.15 else "") + f"; lần 2 mất khoảng {v['thoi_gian_phut']} phút. Sai số các tuần được lưu ở {rep.next_table()} và hiển thị trên màn hình Lịch sử dự báo "
              f"(Hình {rep.chuong}.{rep.n_hinh + 2}).")
        ls = pd.DataFrame(v["lich_su"])
        t = pd.DataFrame({"Tuần dự báo": ls["tu"].str[8:10] + "/" + ls["tu"].str[5:7] + " – " + ls["den"].str[8:10] + "/" + ls["den"].str[5:7],
                          "Nguồn": ls["nguon"], "WAPE tuần": ls["WAPE_tuan"].map(pct), "Độ lệch": ls["Bias"].map(pct)})
        rep.table(t, "Lịch sử sai số dự báo theo tuần trong vòng lặp tự đánh giá",
                  note="Các dòng “Kiểm định trượt (minh hoạ)” dựng từ 12 mốc kiểm định của lần chạy 1, mỗi mốc như một tuần vận hành; dòng cuối là "
                       "kết quả đối chiếu dự báo lần 1 với số bán thực tế khi nạp dữ liệu lần 2.")
    for f_, ten in (("H5_web_nap.png", "Trang Nạp dữ liệu và học lại mô hình"), ("H5_web_lich_su.png", "Màn hình Lịch sử dự báo của vòng lặp tự đánh giá")):
        if (FIG / f_).exists():
            rep.figure(FIG / f_, ten, width=15.5, source="Nguồn: Em xây dựng.")


# ============================== CHƯƠNG 6 + KẾT LUẬN ==============================
def chuong6(rep, fe, ff, fi):
    tg = fe["tang_gia_von"]; n3 = ff["nhom3"]; d = {r["mo_hinh"]: r for r in n3["diem"] if r["giai_doan"] == "cham"}
    sim = {r["chinh_sach"]: r for r in fi["sim"]}; s0 = sim["Cách nhẩm (TB 28 ngày)"]; s3 = sim["Đề xuất: SS cho hàng thường, phân vị cho hàng tươi"]
    rep.h1("CHƯƠNG 5: ĐÁNH GIÁ KẾT QUẢ VÀ HƯỚNG PHÁT TRIỂN")
    rep.h2("5.1. Trả lời các câu hỏi nghiên cứu")
    rep.p(rep.next_table() + " tóm tắt câu trả lời cho bốn câu hỏi nghiên cứu nêu ở phần Mở đầu.")
    rep.table(pd.DataFrame([
        ("1. Chất lượng dữ liệu", "14 nhóm vấn đề; giá vốn 0 và sai đơn vị, thuốc lá sai ngành, nhóm thiếu cấp; đối soát khớp tới 1 đồng/hoá đơn", "Chương 2"),
        ("2. Yếu tố kinh doanh", f"Khách giảm nhưng giá trị HĐ giữ vững; đơn lớn 15% DT, biên thấp; giá vốn sai kéo biên từ {pct(tg['bien_neu_bo_nghi'])} về {pct(fe['tong_quan']['bien_ln'])}; nhiều dịp lễ làm giảm bán", "Chương 3"),
        ("3. Mô hình dự báo", f"Mô hình chọn theo quy tắc cố định là {TEN(n3['mo_hinh_chon'])}: WAPE tuần {pct(d[n3['mo_hinh_chon']]['WAPE_tuan'])} so với {pct(d['MA28']['WAPE_tuan'])} của cách nhẩm, chưa có ý nghĩa thống kê; ở giai đoạn chấm điểm, mô hình tốt nhất là {TEN(min(d, key=lambda m: d[m]['WAPE_tuan']))} ({pct(min(r['WAPE_tuan'] for r in d.values()))}) – không có mô hình vượt trội rõ rệt", "Mục 4.2–4.4"),
        ("4. Chính sách tồn kho", f"Fill rate {pct(s0['fill_rate'])} → {pct(s3['fill_rate'])}; LN mất {vn(s0['ln_mat_trieu'],1)} → {vn(s3['ln_mat_trieu'],1)} tr.đ; tồn kho TB tăng (chính sách kết hợp)", "Mục 4.6–4.7")],
        columns=["Câu hỏi", "Trả lời ngắn", "Chi tiết"]), "Trả lời các câu hỏi nghiên cứu", source="Nguồn: Em tổng hợp.", align_num=False, font=10)
    rep.h2("5.2. Đối chiếu với kế hoạch ban đầu")
    rep.p("Công việc được thực hiện theo kế hoạch đã thống nhất với công ty và giảng viên hướng dẫn (" + rep.next_table() + ").")
    ke_hoach(rep)
    rep.h2("5.3. Đóng góp của đề tài")
    rep.bullets(["**Cho cửa hàng:** danh sách việc cần làm (rà giá vốn, mã lỗ, mã nghi hết hàng), Min/Max cho từng mã A, B và công cụ dùng hằng tuần.",
                 "**Về phương pháp:** quy trình từ dữ liệu bán hàng tới chính sách tồn kho cho cửa hàng nhỏ, có kiểm định chặt chẽ.",
                 "**Cho đơn vị thực tập:** quy trình có thể dùng lại cho các khách hàng khác dùng KiotViet."])
    rep.h2("5.4. Hạn chế")
    rep.p("Các hạn chế chính của đề tài và hướng khắc phục được nêu ở " + rep.next_table() + ".")
    rep.table(pd.DataFrame([
        ("Không có dữ liệu tồn kho, đơn nhập", "Nhu cầu bị kiểm duyệt khi hết hàng; hết hàng chỉ suy đoán", "Kết nối API tồn kho KiotViet"),
        ("Lead time, chi phí đặt hàng là giả định", "SS, EOQ có thể lệch thực tế", "Thu thập từ nhà cung cấp; phân tích độ nhạy đã làm"),
        ("Phân loại ABC và kiểu nhu cầu tính trên toàn kỳ dữ liệu", "Danh sách mã được chấm điểm và đặc trưng kiểu nhu cầu có dùng thông tin của giai đoạn chấm điểm", "Tính lại phân loại chỉ với dữ liệu trước mốc kiểm định"),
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
    rep.bullets(["Kết nối API KiotViet để lấy tồn kho, đơn nhập và cập nhật tự động hằng ngày.",
                 "Chọn mô hình riêng theo kiểu nhu cầu và nhóm ABC.",
                 "Dự báo phân cấp để dự báo mã, nhóm và cửa hàng nhất quán với nhau.",
                 "Ước lượng nhu cầu bị mất khi hết hàng; tối ưu đặt hàng gộp theo nhà cung cấp."])
    rep.h2("5.7. Tổng kết Chương 5")
    rep.p("Hạn chế lớn nhất là thiếu dữ liệu tồn kho và đơn nhập; khi bổ sung được, hệ thống có thể khép kín từ dự báo tới đặt hàng thực tế.")



def ket_luan(rep, fe, ff, fi):
    t = fe["tong_quan"]; tg = fe["tang_gia_von"]
    rep.h1("KẾT LUẬN", number=False)
    rep.p(f"Đề tài đã xây dựng hệ thống từ dữ liệu giao dịch KiotViet tới quyết định nhập hàng cho cửa hàng BHS Đại Phúc. {vn(t['so_dong'])} dòng "
          "giao dịch hơn 12 tháng được làm sạch, đối soát khớp tới từng hoá đơn và tách đơn lớn khỏi bán lẻ. Phân tích cho thấy lượng khách giảm trong "
          f"khi giá trị hoá đơn giữ vững, và giá vốn sai đang che lợi nhuận thật (biên thực có thể là {pct(tg['bien_neu_bo_nghi'])} thay vì {pct(t['bien_ln'])}).")
    rep.p("Mô hình dự báo được chọn tốt hơn cách nhẩm ở cấp nhóm hàng nhưng chưa có ý nghĩa thống kê; giá trị thực tiễn lớn nhất đến từ việc "
          "chuyển dự báo và độ bất định của nó thành chính sách tồn kho, giúp giảm rõ hàng thiếu. Kết quả được đưa vào ứng dụng web để cửa hàng dùng "
          "hằng tuần. Hướng tiếp theo là bổ sung dữ liệu tồn kho và đơn nhập.")


def tai_lieu(rep):
    rep.h1("TÀI LIỆU THAM KHẢO", number=False)
    refs = [
        "Agrawal, R., & Srikant, R. (1994). Fast algorithms for mining association rules. In *Proceedings of the 20th International Conference on Very Large Data Bases* (pp. 487–499). San Francisco, CA: Morgan Kaufmann.",
        "Arrow, K. J., Harris, T., & Marschak, J. (1951). Optimal inventory policy. *Econometrica, 19*(3), 250–272.",
        "Croston, J. D. (1972). Forecasting and stock control for intermittent demands. *Operational Research Quarterly, 23*(3), 289–303.",
        "Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics, 13*(3), 253–263.",
        "Fildes, R., Ma, S., & Kolassa, S. (2022). Retail forecasting: Research and practice. *International Journal of Forecasting, 38*(4), 1283–1318.",
        "Gneiting, T. (2011). Quantiles as optimal point forecasts. *International Journal of Forecasting, 27*(2), 197–207.",
        "Han, J., Pei, J., & Yin, Y. (2000). Mining frequent patterns without candidate generation. *ACM SIGMOD Record, 29*(2), 1–12.",
        "Harris, F. W. (1913). How many parts to make at once. *Factory, The Magazine of Management, 10*(2), 135–136.",
        "Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and practice* (3rd ed.). Melbourne, Australia: OTexts. Truy xuất từ https://otexts.com/fpp3/",
        "Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679–688.",
        "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. In *Advances in Neural Information Processing Systems 30* (pp. 3146–3154). Red Hook, NY: Curran Associates.",
        "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. In *Advances in Neural Information Processing Systems 30* (pp. 4765–4774). Red Hook, NY: Curran Associates.",
        "Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. *International Journal of Forecasting, 38*(4), 1346–1364.",
        "Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica, 55*(3), 703–708.",
        "Petropoulos, F., Apiletti, D., Assimakopoulos, V., Babai, M. Z., Barrow, D. K., Ben Taieb, S., … Ziel, F. (2022). Forecasting: Theory and practice. *International Journal of Forecasting, 38*(3), 705–871.",
        "Petropoulos, F., & Kourentzes, N. (2015). Forecast combinations for intermittent demand. *Journal of the Operational Research Society, 66*(6), 914–924.",
        "Scholz-Reiter, B., Heger, J., Meinecke, C., & Bergmann, J. (2012). Integration of demand forecasts in ABC-XYZ analysis: Practical investigation at an industrial company. *International Journal of Productivity and Performance Management, 61*(4), 445–451.",
        "Silver, E. A., Pyke, D. F., & Thomas, D. J. (2017). *Inventory and production management in supply chains* (4th ed.). Boca Raton, FL: CRC Press.",
        "Syntetos, A. A., & Boylan, J. E. (2005). The accuracy of intermittent demand estimates. *International Journal of Forecasting, 21*(2), 303–314.",
        "Syntetos, A. A., Boylan, J. E., & Croston, J. D. (2005). On the categorization of demand patterns. *Journal of the Operational Research Society, 56*(5), 495–503.",
        "Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting, 16*(4), 437–450.",
        "Teunter, R. H., Syntetos, A. A., & Babai, M. Z. (2011). Intermittent demand: Linking forecasting to inventory obsolescence. *European Journal of Operational Research, 214*(3), 606–615.",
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
    rep.h2("Phụ lục 3. Cấu trúc mã nguồn phân tích")
    rep.table(pd.DataFrame([
        ("src/config.py", "Toàn bộ tham số nghiệp vụ (ngưỡng, mức phục vụ, chi phí, lịch lễ)"), ("src/b01_ingest.py … b06_inventory.py", "Các bước B01–B06"),
        ("src/b05b_shap.py", "Giải thích mô hình bằng SHAP"),
        ("src/vong_lap.py, src/hoc_lai.py", "Vòng lặp tự đánh giá dự báo và học lại khi nạp dữ liệu mới"),
        ("src/b07_report.py", "Tổng hợp bảng, hình kết quả"),
        ("src/run_all.py", "Chạy toàn bộ quy trình"), ("app/build_payload.py, app/daiphuc.html, app/app.py", "Ứng dụng web: gom dữ liệu JSON, giao diện 11 màn hình và 2 trang Streamlit"),
        ("outputs/", "Chính sách tồn kho, cảnh báo, facts_*.json")],
        columns=["Đường dẫn", "Nội dung"]), "Cấu trúc mã nguồn phân tích", source=False, align_num=False, font=10)
    rep.h2("Phụ lục 4. Chính sách tồn kho chi tiết (trích 25 mã nhóm A)")
    cs = pd.read_csv(OUT / "chinh_sach_ton_kho.csv", dtype={"ma_hang": str})
    cs = cs[cs.abc == "A"].head(25)
    rep.table(pd.DataFrame({"Mã": cs["ma_hang"], "Tên hàng": cs["ten"].str.slice(0, 38), "SS": cs["SS"].map(vn), "ROP": cs["ROP"].map(vn),
                            "EOQ": cs["EOQ"].map(vn), "Min": cs["Min"].map(vn), "Max": cs["Max"].map(vn)}),
              "Chính sách tồn kho của 25 mã nhóm A có dự báo cao nhất", source=False, co_chu_toi_da=11)
    rep.h2("Phụ lục 5. Khai báo sử dụng AI")
    rep.p("Theo Điều 5 Quy chế sử dụng trí tuệ nhân tạo của Khoa Thương mại điện tử, em khai báo việc sử dụng công cụ AI trong báo cáo như sau; "
          "mức độ sử dụng được xác định theo Điều 4 của Quy chế. Em là người thu thập dữ liệu, xác định yêu cầu và quy tắc nghiệp vụ, chạy toàn bộ "
          "quy trình phân tích, kiểm tra từng kết quả và chịu trách nhiệm giải thích mọi nội dung trong báo cáo.")
    rep.table(pd.DataFrame([
        ("Chương 1, 4: cơ sở lý thuyết, phương pháp dự báo và tồn kho", "Claude, ChatGPT",
         "Mức 2 – giải thích khái niệm, định nghĩa và cách hoạt động của các thuật toán (Croston, SBA, TSB, LightGBM, SHAP, newsvendor, kiểm định Wilcoxon, Diebold – Mariano)", "7/2026 – 12/2026", "[Em điền: link chia sẻ hội thoại]"),
        ("Chương 2–4, Mục 4.9 và 4.10: mã nguồn xử lý dữ liệu, mô hình, ứng dụng web", "Claude, ChatGPT",
         "Mức 3 – viết và sửa lỗi mã nguồn theo yêu cầu, quy tắc nghiệp vụ và dữ liệu do em cung cấp; em chạy, kiểm chứng và chỉnh sửa kết quả", "7/2026 – 12/2026", "[Em điền: link chia sẻ hội thoại]"),
        ("Toàn bài: nội dung văn bản", "Claude, ChatGPT",
         "Mức 3 – soạn thảo một số đoạn văn từ kết quả tính toán; kiểm tra văn phong, chính tả và tính nhất quán số liệu; em biên tập, kiểm chứng và kết nối nội dung", "7/2026 – 12/2026", "[Em điền: link chia sẻ hội thoại]")],
        columns=["Phần mục trong bài có sử dụng AI", "Tên công cụ AI", "Mục đích sử dụng AI", "Thời điểm sử dụng", "Minh chứng (prompt/link)"]),
        "Khai báo sử dụng AI", source=False, align_num=False)
    rep.p("Giải trình đối với các phần ở Mức 3 (Điều 4 của Quy chế): [Em điền: tỷ lệ đóng góp của AI và của em ở phần mã nguồn và phần văn bản; "
          "thời điểm, hình thức giảng viên hướng dẫn đồng ý cho sử dụng AI ở Mức 3].")
