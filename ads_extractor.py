import csv
import requests
import json
import re
import time
import os
from datetime import datetime
from serpapi import GoogleSearch
import pytesseract
from PIL import Image
from io import BytesIO

# ==========================================
# CONFIGURATION
# ==========================================
import os
from dotenv import load_dotenv
load_dotenv()
API_KEY = os.getenv("API_KEY")

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# 1. NEW BRAND LIST
ADVERTISER_IDS = {
    "nike": "AR16735076323512287233",
    "adidas": "AR14017378248766259201",
    "allbirds": "AR01371945870127267841",
    "hoka": "AR03278927567347777537",
    "gucci": "AR08565199153787830273",
    "payless": "AR13371992144764469249",
    "salomon": "AR08279150208705626113",
    "vans": "AR16342415896322506753",
    "puma": "AR05488375017764814849",
    "reebok": "AR11997264501628993537"
}

# 2. UPDATED LIMITS
MAX_ADS_PER_BRAND = 1000  # Stopped at 1000 per brand
ADS_PER_PAGE = 100


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def extract_text_from_image_url(image_url):
    try:
        response = requests.get(image_url, timeout=10)
        if response.status_code != 200: return ""
        img = Image.open(BytesIO(response.content))
        extracted_text = pytesseract.image_to_string(img)
        return " ".join(extracted_text.split())
    except Exception:
        return ""


def get_recursive_text(data, gathered_text=None):
    if gathered_text is None: gathered_text = []
    ignored_keys = {"id", "format", "last_shown_date", "creative_id", "ad_creative_id", "type", "advertiser_id", "name",
                    "advertiser_name"}
    if isinstance(data, dict):
        for key, value in data.items():
            if key in ignored_keys: continue
            get_recursive_text(value, gathered_text)
    elif isinstance(data, list):
        for item in data: get_recursive_text(item, gathered_text)
    elif isinstance(data, str):
        clean_val = data.strip()
        if len(clean_val) > 2 and not clean_val.startswith("http"):
            gathered_text.append(clean_val)
    return gathered_text


def get_smart_id(ad_obj, image_url):
    if "ad_creative_id" in ad_obj: return ad_obj["ad_creative_id"]
    if "creative_id" in ad_obj: return ad_obj["creative_id"]
    if "id" in ad_obj: return ad_obj["id"]
    if "simgad/" in image_url:
        match = re.search(r'simgad/(\d+)', image_url)
        if match: return match.group(1)
    return "N/A"


# ==========================================
# MAIN EXECUTION
# ==========================================

def main():
    # 3. OUTPUT FOLDER SETUP
    folder_name = "ads_data"
    os.makedirs(folder_name, exist_ok=True)  # Creates folder if missing

    filename = f"multi_brand_ads_{datetime.now().strftime('%Y%m%d')}.csv"
    full_path = os.path.join(folder_name, filename)

    # Track IDs to enforce uniqueness
    seen_ids = set()

    # Resume Logic: Read existing file to populate seen_ids
    file_mode = 'w'
    write_header = True

    if os.path.exists(full_path):
        print(f"[*] Found existing file: {full_path}. Scanning for duplicates...")
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header:
                    for row in reader:
                        if len(row) > 4:
                            seen_ids.add(row[4])  # Ad ID column

            if len(seen_ids) > 0:
                print(f"[*] Resuming! Identified {len(seen_ids)} existing unique ads.")
                file_mode = 'a'
                write_header = False
        except Exception:
            pass

    # 4. INSTANT SAVE (buffering=1 writes to disk immediately)
    with open(full_path, mode=file_mode, newline='', encoding='utf-8', buffering=1) as file:
        writer = csv.writer(file)

        if write_header:
            writer.writerow(["Domain", "Advertiser ID", "Date", "Format", "Ad ID", "Image URL", "Extracted Text"])

        print(f"[*] Starting Extraction to folder: {folder_name}\\")
        print(f"[*] Max ads per brand: {MAX_ADS_PER_BRAND}\n")

        for brand_name, adv_id in ADVERTISER_IDS.items():
            print(f"--- Processing {brand_name} ---")

            # Count only *newly* extracted ads for this session's limit
            # (or you can count total in CSV. Here we count total unique captured)
            current_brand_count = 0
            next_page_token = None

            # Continue until we have enough ads for this brand
            while current_brand_count < MAX_ADS_PER_BRAND:

                search_params = {
                    "engine": "google_ads_transparency_center",
                    "api_key": API_KEY,
                    "advertiser_id": adv_id,

                    # 5. REMOVED Region and Date filters (Defaults to Latest / Global)
                    # "region": "2840",
                    # "start_date": ...,

                    "format": "text",
                    "num": ADS_PER_PAGE
                }

                if next_page_token:
                    search_params["next_page_token"] = next_page_token

                try:
                    search = GoogleSearch(search_params)
                    results = search.get_dict()
                except Exception as e:
                    print(f"    -> API Error: {e}")
                    time.sleep(5)
                    continue

                if "ad_creatives" not in results:
                    print("    -> No more ads found.")
                    break

                # Process batch
                new_ads_saved = 0

                for ad in results["ad_creatives"]:
                    # Stop if we hit 1000 limit mid-batch
                    if current_brand_count >= MAX_ADS_PER_BRAND:
                        break

                    image_url = "N/A"
                    if "image" in ad:
                        image_url = ad["image"]
                    elif "image_url" in ad:
                        image_url = ad["image_url"]
                    elif "preview_link" in ad:
                        image_url = ad["preview_link"]
                    elif "original_image_url" in ad:
                        image_url = ad["original_image_url"]

                    ad_id = get_smart_id(ad, image_url)

                    # 6. UNIQUE ID CHECK
                    if ad_id in seen_ids:
                        continue

                    seen_ids.add(ad_id)

                    date_seen = ad.get("last_shown_date") or ad.get("date") or ad.get("last_shown") or "N/A"
                    ad_format = ad.get("format", "N/A")

                    text_content = ""
                    if image_url != "N/A":
                        text_content = extract_text_from_image_url(image_url)

                    if not text_content:
                        all_strings = get_recursive_text(ad)
                        text_content = " | ".join(all_strings)

                    writer.writerow([brand_name, adv_id, date_seen, ad_format, ad_id, image_url, text_content])

                    current_brand_count += 1
                    new_ads_saved += 1

                print(f"    -> Saved {new_ads_saved} new ads. (Brand Total: {current_brand_count}/{MAX_ADS_PER_BRAND})")

                if current_brand_count >= MAX_ADS_PER_BRAND:
                    print(f"    -> Limit reached for {brand_name}.")
                    break

                if "serpapi_pagination" in results and "next_page_token" in results["serpapi_pagination"]:
                    next_page_token = results["serpapi_pagination"]["next_page_token"]
                    time.sleep(1)
                else:
                    print(f"    -> End of results reached for {brand_name}.")
                    break

    print(f"\n[Done] All data saved to {full_path}")


if __name__ == "__main__":
    main()