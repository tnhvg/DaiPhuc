"""Đại Phúc – Smart Retail (Streamlit + giao diện HTML/JS tự thiết kế).

Kiến trúc học theo nhóm tham khảo (ShelfSense): Streamlit chỉ làm "vỏ":
  1) đọc dữ liệu đã tổng hợp (app/data/payload.json, sinh bởi app/build_payload.py từ kết quả pipeline B04–B06);
  2) chèn JSON vào trang app/daiphuc.html (thanh menu trái, 7 trang: Tổng quan, Phân tích, Danh mục & chính sách,
     Dự báo AI, Kiểm kho & nhập hàng, Cảnh báo, Mô phỏng & phương pháp);
  3) nhúng trang đó toàn màn hình.

Chạy:  .venv\\Scripts\\streamlit run app\\app.py
Thêm ?refresh=1 vào địa chỉ để đọc lại dữ liệu ngay (xoá bộ nhớ đệm).
"""
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

APP = Path(__file__).resolve().parent
HTML_FILE = APP / "daiphuc.html"
PAYLOAD = APP / "data" / "payload.json"


@st.cache_data(show_spinner="Đang tải dữ liệu…")
def build_page(mtime_html: float, mtime_data: float) -> str:
    html = HTML_FILE.read_text(encoding="utf-8")
    data = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")   # không để chuỗi "</script>" làm vỡ trang
    return html.replace("__PAYLOAD__", js)


st.set_page_config(page_title="Đại Phúc – Smart Retail", page_icon="🛒", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
header, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important}
.block-container {padding:0 !important; max-width:100% !important}
iframe {height:100vh !important; width:100% !important; border:0 !important; display:block}
</style>""", unsafe_allow_html=True)

if st.query_params.get("refresh") == "1":
    st.cache_data.clear()

if not PAYLOAD.exists():
    st.error("Chưa có app/data/payload.json. Hãy chạy pipeline (src/run_all.py) rồi app/build_payload.py.")
    st.stop()

components.html(build_page(HTML_FILE.stat().st_mtime, PAYLOAD.stat().st_mtime), height=900, scrolling=True)
