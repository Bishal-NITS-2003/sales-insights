# download_data.py
# Downloads the real Zepto product catalog scraped from Zepto's app.
# Source: github.com/Odongi-s-data-science-projects/Zepto-dataset-SQL
# Run: python scripts/download_data.py

import os
import requests

SCRIPT_DIR = os.path.dirname(__file__)
DATA_DIR   = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "data"))
os.makedirs(DATA_DIR, exist_ok=True)

OUT_PATH = os.path.join(DATA_DIR, "zepto_products.csv")
URL = (
    "https://raw.githubusercontent.com/"
    "Odongi-s-data-science-projects/Zepto-dataset-SQL/main/zepto_v2.csv"
)

if os.path.exists(OUT_PATH):
    print(f"Already exists: {OUT_PATH}  (delete to re-download)")
else:
    print(f"Downloading Zepto product catalog from GitHub ...")
    r = requests.get(URL, timeout=60)
    r.raise_for_status()
    with open(OUT_PATH, "wb") as f:
        f.write(r.content)
    kb = os.path.getsize(OUT_PATH) / 1024
    print(f"Download complete: {kb:.0f} KB saved to {OUT_PATH}")

print("Done. Run: python scripts/preprocess.py")
