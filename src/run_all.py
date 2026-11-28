"""Chạy toàn bộ quy trình B01 → B07, dựng dữ liệu web, rồi cập nhật mục lục/PDF bằng Word (nếu có)."""
import importlib
import runpy
import subprocess
import time
from pathlib import Path

BUOC = ["b01_ingest", "b02_clean", "b03_marts", "b04_eda", "b05_forecast", "b05b_shap", "b06_inventory", "b07_report"]
ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    for b in BUOC:
        t0 = time.time()
        print(f"===== {b} =====", flush=True)
        importlib.import_module(b).main()
        print(f"----- xong {b} sau {time.time() - t0:.0f}s", flush=True)
    print("===== web: app/build_payload.py =====", flush=True)
    runpy.run_path(str(ROOT / "app" / "build_payload.py"), run_name="__main__")
    print("===== Word: cập nhật mục lục, số trang, xuất PDF =====", flush=True)
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "src" / "update_word.ps1")], check=False)
