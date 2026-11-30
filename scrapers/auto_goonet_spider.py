import csv
import os
import random
import re
import time
from urllib.parse import quote_plus
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

ALLOWED_YEARS = [2019, 2020, 2021]

SEARCH_MODELS = [
    ("TOYOTA", "HARRIER"),
    ("TOYOTA", "LAND CRUISER PRADO"),
    ("TOYOTA", "RAV4"),
    ("TOYOTA", "VITZ"),
    ("TOYOTA", "YARIS"),
    ("TOYOTA", "C-HR"),
    ("TOYOTA", "COROLLA FIELDER"),
    ("TOYOTA", "PREMIO"),
    ("TOYOTA", "AQUA"),
    ("TOYOTA", "PRIUS"),
    ("TOYOTA", "NOAH"),
    ("TOYOTA", "VOXY"),
    ("TOYOTA", "CROWN"),
    ("MAZDA", "CX-5"),
    ("MAZDA", "CX-3"),
    ("MAZDA", "DEMIO"),
    ("MAZDA", "AXELA"),
    ("MAZDA", "ATENZA"),
    ("NISSAN", "NOTE"),
    ("NISSAN", "X-TRAIL"),
    ("NISSAN", "SERENA"),
    ("HONDA", "FIT"),
    ("HONDA", "SHUTTLE"),
    ("HONDA", "VEZEL"),
    ("HONDA", "CR-V"),
    ("SUBARU", "FORESTER"),
    ("SUBARU", "IMPREZA"),
    ("SUBARU", "XV"),
    ("VOLKSWAGEN", "GOLF"),
    ("VOLKSWAGEN", "POLO"),
    ("VOLKSWAGEN", "TIGUAN"),
    ("BMW", "3 SERIES"),
    ("BMW", "X1"),
    ("BMW", "X3"),
    ("MERCEDES-BENZ", "C-CLASS"),
    ("MERCEDES-BENZ", "E-CLASS"),
    ("AUDI", "A4"),
    ("AUDI", "Q5"),
    ("PEUGEOT", "3008"),
]

OUTPUT_DIR = "data"
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "goonet_automated_stock.csv")
TARGET_COUNT = 50
MAX_INSPECT_PER_MODEL = 10


def build_search_url(make, model):
    mk = quote_plus(make)
    md = quote_plus(model)
    return f"https://www.goo-net-exchange.com/usedcars/{mk}/{md}/"


def harvest_listing_urls(make, model):
    search_url = build_search_url(make, model)
    print(f"Scouting Goo-net search page: {make} {model}")
    try:
        res = requests.get(search_url, headers=HEADERS, timeout=15)
    except requests.RequestException:
        return []

    if res.status_code != 200:
        return []

    candidate_links = []
    soup = BeautifulSoup(res.text, "html.parser")
    for a in soup.select("a[href*='/usedcars/']"):
        href = a.get("href", "")
        if re.search(r"/usedcars/[^/]+/[^/]+/\d{10,}/", href):
            full_url = (
                href
                if href.startswith("http")
                else f"https://www.goo-net-exchange.com{href}"
            )
            full_url = full_url.split("?")[0]
            if full_url not in candidate_links:
                candidate_links.append(full_url)

    random.shuffle(candidate_links)
    print(
        f"Harvested {len(candidate_links)} URLs. Inspecting up to {MAX_INSPECT_PER_MODEL}."
    )
    return candidate_links[:MAX_INSPECT_PER_MODEL]


def extract_spec(soup, label):
    for th in soup.find_all(["th", "dt"]):
        if label.lower() in th.get_text(" ", strip=True).lower():
            td = th.find_next_sibling(["td", "dd"])
            if td:
                val = td.get_text(" ", strip=True)
                if val and val not in ["-", "--", "N/A"]:
                    return val
    return "Blank"


def parse_vehicle(url):
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
    except requests.RequestException:
        return None

    if res.status_code != 200:
        return None

    soup = BeautifulSoup(res.text, "html.parser")
    page_text = soup.get_text(separator=" ")

    if re.search(r"sold\s*out|inquiry\s*closed", page_text, re.IGNORECASE):
        return None

    # Price filter (JPY)
    price_match = re.search(r"([\d,]+)\s*yen", page_text, re.IGNORECASE)
    if not price_match:
        return None
    price_jpy = int(price_match.group(1).replace(",", ""))
    if price_jpy < 300000 or price_jpy > 12000000:
        return None

    # Year validation
    reg_year = extract_spec(soup, "Year")
    year_match = re.search(r"\b(20\d{2})\b", reg_year)
    year = int(year_match.group(1)) if year_match else 0
    if year not in ALLOWED_YEARS:
        return None

    # Repair history check
    repair = extract_spec(soup, "Repair")
    if repair.lower() in ["yes", "repaired"]:
        return None

    # Title fallback from URL & H1
    url_parts = url.strip("/").split("/")
    stock_id = url_parts[-1]
    make_url = url_parts[-3].replace("_", " ").upper() if len(url_parts) >= 3 else ""
    model_url = url_parts[-2].replace("_", " ").upper() if len(url_parts) >= 2 else ""

    h1 = soup.find("h1")
    raw_title = h1.get_text(" ", strip=True) if h1 else f"{make_url} {model_url}"
    title = re.sub(rf"^\s*{year}\s*", "", raw_title).strip() or "Blank"

    # Gallery CDN images (capped at 15)
    image_links = []
    for img in soup.select("img"):
        src = img.get("data-src") or img.get("src") or ""
        if "picture1.goo-net.com" in src and src.endswith((".jpg", ".jpeg")):
            if src not in image_links:
                image_links.append(src)

    if not image_links:
        return None

    return {
        "stock_id": stock_id,
        "title": title,
        "year": year,
        "month_year": reg_year,
        "price_jpy": price_jpy,
        "mileage": extract_spec(soup, "Mileage"),
        "engine_cc": re.sub(r"[^\d]", "", extract_spec(soup, "Displacement")) or "Blank",
        "transmission": extract_spec(soup, "Transmission"),
        "model_code": extract_spec(soup, "Model code"),
        "chassis_no": extract_spec(soup, "Chassis"),
        "steering": extract_spec(soup, "Steering"),
        "fuel_type": extract_spec(soup, "Fuel"),
        "body_shape": extract_spec(soup, "Body"),
        "color": extract_spec(soup, "Color"),
        "drive_system": extract_spec(soup, "Drive"),
        "doors": extract_spec(soup, "Door"),
        "primary_image": image_links[0],
        "gallery_images": " | ".join(image_links[:15]),
        "source_url": url,
    }


def run_spider():
    print(f"Starting Goo-net extraction (Target: {TARGET_COUNT} vehicles)...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    extracted_data = []
    seen_urls = set()

    shuffled_models = SEARCH_MODELS.copy()
    random.shuffle(shuffled_models)

    for make, model in shuffled_models:
        if len(extracted_data) >= TARGET_COUNT:
            break

        car_links = harvest_listing_urls(make, model)
        for car_url in car_links:
            if len(extracted_data) >= TARGET_COUNT:
                break
            if car_url in seen_urls:
                continue
            seen_urls.add(car_url)

            time.sleep(random.uniform(2.0, 4.0))
            car_data = parse_vehicle(car_url)
            if car_data:
                extracted_data.append(car_data)
                print(
                    f"[{len(extracted_data)}/{TARGET_COUNT}] Added: {car_data['year']} "
                    f"{car_data['title']} | JPY {car_data['price_jpy']:,}"
                )

    if extracted_data:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=extracted_data[0].keys())
            writer.writeheader()
            writer.writerows(extracted_data)
        print(f"Exported {len(extracted_data)} vehicles to {OUTPUT_CSV}")
    else:
        print("No matching vehicles found.")


if __name__ == "__main__":
    run_spider()