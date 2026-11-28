"""Chạy toàn bộ quy trình B01 → B07."""
import importlib
import time

BUOC = ["b01_ingest", "b02_clean", "b03_marts", "b04_eda", "b05_forecast", "b05b_shap", "b06_inventory", "b07_report"]

if __name__ == "__main__":
    for b in BUOC:
        t0 = time.time()
        print(f"===== {b} =====", flush=True)
        importlib.import_module(b).main()
        print(f"----- xong {b} sau {time.time() - t0:.0f}s", flush=True)
