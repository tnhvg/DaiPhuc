"""Đại Phúc – Smart Retail (Streamlit + giao diện HTML/JS tự thiết kế).

Kiến trúc: Python chuẩn bị dữ liệu, giao diện HTML/JS tự thiết kế, Streamlit làm lớp vỏ; kèm vòng lặp tự đánh giá:
  • Bảng điều khiển : Streamlit chèn dữ liệu JSON (payload) vào app/daiphuc.html và nhúng toàn màn hình.
  • Nạp dữ liệu & học lại : tải file KiotViet mới → chạy src/hoc_lai.py trong tiến trình riêng
      (làm sạch → đối chiếu dự báo cũ với thực tế mới → học lại 12 mô hình → chính sách tồn kho) → payload mới.
  • Lịch sử đánh giá : sai số dự báo theo từng lần chạy, cảnh báo "trôi" khi sai số tăng.
Dữ liệu người dùng nạp chỉ nằm trong phiên làm việc của họ (thư mục tạm riêng), không ghi đè dữ liệu mẫu.

Chạy:  .venv\\Scripts\\streamlit run app\\app.py
"""
import json
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

APP = Path(__file__).resolve().parent
ROOT = APP.parent
HTML_FILE = APP / "daiphuc.html"
PAYLOAD_MAU = APP / "data" / "payload.json"
sys.path.insert(0, str(ROOT / "src"))
from config import COLUMN_MAP  # noqa: E402  – đủ mọi cột mà bước B01 cần
COT_BAT_BUOC = list(COLUMN_MAP)
THOI_GIAN_TOI_DA = 30 * 60  # giây; tránh tiến trình học lại chạy treo trên máy chủ

st.set_page_config(page_title="Đại Phúc – Smart Retail", page_icon="🛒", layout="wide")


def payload_path() -> Path:
    p = st.session_state.get("payload_path")
    return Path(p) if p and Path(p).exists() else PAYLOAD_MAU


@st.cache_data(show_spinner="Đang tải dữ liệu…")
def doc_payload(path: str, mtime: float) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_data
def trang_html(path: str, mtime: float, mtime_html: float) -> str:
    js = Path(path).read_text(encoding="utf-8").replace("</", "<\\/")
    return HTML_FILE.read_text(encoding="utf-8").replace("__PAYLOAD__", js)


def nguon_du_lieu():
    p = payload_path(); d = doc_payload(str(p), p.stat().st_mtime)
    ten = "Dữ liệu bạn vừa nạp" if p != PAYLOAD_MAU else "Dữ liệu mẫu BHS Đại Phúc"
    return p, d, f"{ten} · {d['meta']['tu']} → {d['meta']['den']} · chạy lúc {d['meta'].get('ngay_chay', '–')}"


# ======================= Trang 1: bảng điều khiển =======================
def trang_bang_dieu_khien():
    p, _, nhan = nguon_du_lieu()
    st.markdown("""<style>.block-container{padding:0.4rem 0 0 0 !important;max-width:100% !important}
      iframe{height:calc(100vh - 70px) !important;width:100% !important;border:0 !important;display:block}</style>""", unsafe_allow_html=True)
    st.caption("  " + nhan)
    html = trang_html(str(p), p.stat().st_mtime, HTML_FILE.stat().st_mtime)
    if hasattr(st, "iframe"):        # Streamlit mới: st.iframe thay cho components.html
        st.iframe(html, height=900)
    else:
        components.html(html, height=900, scrolling=True)


# ======================= Trang 2: nạp dữ liệu & học lại =======================
def chay_hoc_lai(xlsx_bytes: bytes, payload_cu: str, nhanh: bool, luon: bool, cb=print):
    """Chạy src/hoc_lai.py trong tiến trình riêng, thư mục tạm riêng. Trả về (thành công, kết quả, nhật ký)."""
    work = Path(tempfile.mkdtemp(prefix="daiphuc_"))
    xlsx = work / "upload.xlsx"; xlsx.write_bytes(xlsx_bytes)
    cmd = [sys.executable, "-X", "utf8", "-W", "ignore", str(ROOT / "src" / "hoc_lai.py"), str(xlsx), str(work),
           "--payload-cu", payload_cu] + (["--nhanh"] if nhanh else []) + (["--luon-hoc-lai"] if luon else [])
    nhat_ky = []
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT))
    for line in proc.stdout:
        line = line.rstrip()
        if not line:
            continue
        nhat_ky.append(line)
        if line.startswith("["):
            cb(line)
    try:
        proc.wait(timeout=THOI_GIAN_TOI_DA)
    except subprocess.TimeoutExpired:
        proc.kill(); nhat_ky.append("Quá thời gian xử lý cho phép – đã dừng.")
    finally:
        xlsx.unlink(missing_ok=True)  # file gốc có tên nhân viên: luôn xoá, kể cả khi lỗi
        # chỉ giữ payload.json và ket_qua.json; xoá dữ liệu giao dịch trung gian trên máy chủ
        for x in work.iterdir():
            if x.name not in ("payload.json", "ket_qua.json"):
                shutil.rmtree(x, ignore_errors=True) if x.is_dir() else x.unlink(missing_ok=True)
    kq_file = work / "ket_qua.json"
    if proc.returncode != 0 or not kq_file.exists():
        shutil.rmtree(work, ignore_errors=True)
        return False, None, nhat_ky
    return True, json.loads(kq_file.read_text(encoding="utf-8")), nhat_ky


def trang_nap():
    st.title("Nạp dữ liệu & học lại mô hình")
    _, d, nhan = nguon_du_lieu()
    st.caption("Đang dùng: " + nhan)
    st.markdown(
        "Tải lên file **Báo cáo bán hàng theo lợi nhuận** xuất từ KiotViet (`.xlsx`) – file nên chứa **toàn bộ lịch sử** "
        "từ đầu kỳ tới hiện tại (giống file gốc). Hệ thống sẽ:\n"
        "1. làm sạch, ẩn danh nhân viên, tách kênh, đối soát (B01–B03); **file gốc bị xoá ngay sau khi nạp**;\n"
        "2. **tự đánh giá**: lấy dự báo 7 ngày đã lưu của lần chạy trước, đối chiếu với số bán thực tế của đúng các ngày đó;\n"
        "3. **học lại** nếu có ≥ 7 ngày dữ liệu mới, hoặc sai số tuần vượt 1,2 lần mức lúc kiểm định, hoặc độ lệch vượt ±15%: "
        "chạy lại kiểm định trượt 12 mô hình, chọn mô hình theo quy tắc cố định, tính lại SS/ROP/EOQ/Min/Max và cảnh báo;\n"
        "4. cập nhật bảng điều khiển và ghi kết quả vào **Lịch sử đánh giá**.")
    f = st.file_uploader("Chọn file KiotViet (.xlsx)", type=["xlsx"])
    c1, c2 = st.columns(2)
    nhanh = c1.toggle("Chế độ nhanh (khuyên dùng trên máy chủ web)", value=True,
                      help="Ít mốc huấn luyện và ít cây hơn: nhanh gấp ~2–3 lần, sai số gần như không đổi.")
    luon = c2.toggle("Luôn học lại kể cả khi chưa đủ dữ liệu mới", value=False)
    if f is None:
        st.info("Chưa có file. Bảng điều khiển đang hiển thị dữ liệu hiện tại.")
        return
    try:
        cols = pd.read_excel(f, nrows=0).columns.tolist(); f.seek(0)
    except Exception as e:  # noqa: BLE001
        st.error(f"Không đọc được file: {e}"); return
    thieu = [c for c in COT_BAT_BUOC if c not in cols]
    if thieu:
        st.error("File thiếu cột bắt buộc của báo cáo KiotViet: " + ", ".join(thieu)); return
    st.success(f"Đã nhận file **{f.name}** ({f.size/1e6:.1f} MB, {len(cols)} cột, đủ cột bắt buộc).")
    if not st.button("Xử lý và học lại", type="primary"):
        return
    with st.status("Đang xử lý… (khoảng 3–10 phút tuỳ máy chủ)", expanded=True) as status:
        dong = st.empty(); hien = []

        def cb(line):
            hien.append(line); dong.code("\n".join(hien[-14:]))
        ok, kq, nhat_ky = chay_hoc_lai(bytes(f.getbuffer()), str(payload_path()), nhanh, luon, cb)
        if not ok:
            status.update(label="Lỗi khi xử lý", state="error")
            st.code("\n".join(nhat_ky[-30:])); return
        status.update(label="Xong", state="complete")
    st.session_state["payload_path"] = kq["payload"]
    qd, dg = kq["quyet_dinh"], kq.get("danh_gia")
    (st.success if kq["hoc_lai"] else st.info)(("Đã học lại mô hình. " if kq["hoc_lai"] else "Không cần học lại. ") + qd["trang_thai"])
    if dg:
        m = st.columns(4)
        m[0].metric("Ngày đối chiếu", f"{dg['so_ngay']}/7"); m[1].metric("Số mã", f"{dg['so_ma']:,}".replace(",", "."))
        m[2].metric("WAPE tuần của dự báo cũ", f"{dg['WAPE_tuan']*100:.1f}%".replace(".", ",")); m[3].metric("Độ lệch", f"{dg['Bias']*100:+.1f}%".replace(".", ","))
    st.download_button("Tải payload mới (để lưu lại / cập nhật bản công khai)", Path(kq["payload"]).read_bytes(), "payload.json", "application/json")
    st.page_link(PAGES[0], label="Mở bảng điều khiển với dữ liệu mới", icon="📊")


# ======================= Trang 3: lịch sử đánh giá =======================
def trang_lich_su():
    st.title("Lịch sử đánh giá – vòng lặp tự cải thiện")
    _, d, nhan = nguon_du_lieu()
    st.caption(nhan)
    ls = pd.DataFrame(d.get("lich_su", []))
    if ls.empty:
        st.info("Chưa có lần chạy nào."); return
    st.markdown("Mỗi lần chạy, dự báo 7 ngày tới được lưu lại. Khi có dữ liệu mới, dự báo đó được **đối chiếu với thực tế**. "
                "12 dòng đầu được dựng từ 12 mốc kiểm định trượt (minh hoạ đúng cơ chế, mỗi mốc như một tuần vận hành); "
                "các dòng *Dự báo thật* xuất hiện khi nạp dữ liệu của tuần tiếp theo.")
    ref = next((r["WAPE_tuan"] for r in d["diem_ma_hang"] if r["giai_doan"] == "cham" and r["ten"] == d["meta"]["mo_hinh_ma_hang"]), None)
    ch = ls[["tu", "WAPE_tuan"]].copy(); ch["Ngưỡng cảnh báo (1,2 × mức kiểm định)"] = (ref or 0) * 1.2
    ch = ch.rename(columns={"WAPE_tuan": "WAPE tuần"}).set_index("tu")
    st.line_chart(ch * 100, y_label="Sai số (%)", x_label="Tuần dự báo bắt đầu", color=["#1d6fd8", "#d64545"])
    hien = ls.rename(columns={"lan_chay": "Lần chạy", "nguon": "Nguồn", "tu": "Từ", "den": "Đến", "so_ngay": "Số ngày", "so_ma": "Số mã",
                              "WAPE_tuan": "WAPE tuần", "WAPE_ngay": "WAPE ngày", "Bias": "Độ lệch", "hoc_lai": "Học lại", "ly_do": "Lý do", "trang_thai": "Trạng thái"})
    for c in ("WAPE tuần", "WAPE ngày", "Độ lệch"):
        hien[c] = (hien[c] * 100).round(1)
    for c in ("Lý do", "Trạng thái"):
        if c in hien:
            hien[c] = hien[c].fillna("")
    st.dataframe(hien[[c for c in ["Lần chạy", "Nguồn", "Từ", "Đến", "Số ngày", "Số mã", "WAPE tuần", "WAPE ngày", "Độ lệch", "Học lại", "Lý do", "Trạng thái"] if c in hien]],
                 hide_index=True, width="stretch")
    st.caption(f"Mức tham chiếu: WAPE tuần {ref*100:.1f}% của mô hình {d['meta']['mo_hinh_ma_hang']} ở 8 tuần chấm điểm (cấp mã hàng A, B)." if ref else "")


PAGES = [st.Page(trang_bang_dieu_khien, title="Bảng điều khiển", icon="📊", default=True),
         st.Page(trang_nap, title="Nạp dữ liệu & học lại", icon="⬆️", url_path="nap-du-lieu"),
         st.Page(trang_lich_su, title="Lịch sử đánh giá", icon="🔁", url_path="lich-su")]
st.navigation(PAGES, position="top").run()
