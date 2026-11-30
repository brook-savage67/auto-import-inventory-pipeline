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
MIN_YEAR = min(ALLOWED_YEARS)
MAX_YEAR = max(ALLOWED_YEARS)

SEARCH_MODELS = [
    # Toyota
    ("TOYOTA", "HARRIER"),
    ("TOYOTA", "HARRIER HYBRID"),
    ("TOYOTA", "LAND CRUISER PRADO"),
    ("TOYOTA", "RAV4"),
    ("TOYOTA", "VITZ"),
    ("TOYOTA", "YARIS"),
    ("TOYOTA", "RAIZE"),
    ("TOYOTA", "C-HR"),
    ("TOYOTA", "COROLLA FIELDER"),
    ("TOYOTA", "COROLLA AXIO"),
    ("TOYOTA", "COROLLA SPORT"),
    ("TOYOTA", "COROLLA TOURING"),
    ("TOYOTA", "PREMIO"),
    ("TOYOTA", "ALLION"),
    ("TOYOTA", "AQUA"),
    ("TOYOTA", "PRIUS"),
    ("TOYOTA", "SIENTA"),
    ("TOYOTA", "NOAH"),
    ("TOYOTA", "VOXY"),
    ("TOYOTA", "ALPHARD"),
    ("TOYOTA", "VELLFIRE"),
    ("TOYOTA", "CROWN"),
    ("TOYOTA", "CAMRY"),
    ("TOYOTA", "HILUX"),
    ("TOYOTA", "PROBOX"),
    ("TOYOTA", "PASSO"),
    ("TOYOTA", "ROOMY"),
    ("TOYOTA", "TANK"),
    # Mazda
    ("MAZDA", "CX-3"),
    ("MAZDA", "CX-30"),
    ("MAZDA", "CX-5"),
    ("MAZDA", "CX-8"),
    ("MAZDA", "DEMIO"),
    ("MAZDA", "MAZDA2"),
    ("MAZDA", "MAZDA3 FASTBACK"),
    ("MAZDA", "AXELA"),
    ("MAZDA", "AXELA SPORTS"),
    ("MAZDA", "ATENZA SEDAN"),
    ("MAZDA", "ATENZA WAGON"),
    # Nissan
    ("NISSAN", "NOTE"),
    ("NISSAN", "X-TRAIL"),
    ("NISSAN", "SERENA"),
    ("NISSAN", "JUKE"),
    ("NISSAN", "SYLPHY"),
    ("NISSAN", "MARCH"),
    ("NISSAN", "DAYZ"),
    ("NISSAN", "SKYLINE"),
    ("NISSAN", "NV200 VANETTE"),
    # Honda
    ("HONDA", "FIT"),
    ("HONDA", "FIT HYBRID"),
    ("HONDA", "SHUTTLE"),
    ("HONDA", "FIT SHUTTLE"),
    ("HONDA", "VEZEL"),
    ("HONDA", "CR-V"),
    ("HONDA", "FREED"),
    ("HONDA", "FREED HYBRID"),
    ("HONDA", "STEPWAGON SPADA"),
    ("HONDA", "CIVIC"),
    ("HONDA", "GRACE"),
    ("HONDA", "N BOX"),
    # Subaru
    ("SUBARU", "FORESTER"),
    ("SUBARU", "IMPREZA SPORT"),
    ("SUBARU", "IMPREZA G4"),
    ("SUBARU", "SUBARU XV"),
    ("SUBARU", "LEGACY OUTBACK"),
    ("SUBARU", "LEVORG"),
    # Mitsubishi & Suzuki
    ("MITSUBISHI", "OUTLANDER"),
    ("MITSUBISHI", "OUTLANDER PHEV"),
    ("MITSUBISHI", "RVR"),
    ("MITSUBISHI", "ECLIPSE CROSS"),
    ("MITSUBISHI", "DELICA D5"),
    ("SUZUKI", "SWIFT"),
    ("SUZUKI", "ALTO"),
    ("SUZUKI", "JIMNY"),
    ("SUZUKI", "HUSTLER"),
    ("SUZUKI", "SOLIO"),
    ("SUZUKI", "WAGON R"),
    # Volkswagen
    ("VOLKSWAGEN", "GOLF"),
    ("VOLKSWAGEN", "GOLF VARIANT"),
    ("VOLKSWAGEN", "POLO"),
    ("VOLKSWAGEN", "TIGUAN"),
    ("VOLKSWAGEN", "PASSAT"),
    ("VOLKSWAGEN", "PASSAT VARIANT"),
    ("VOLKSWAGEN", "T-CROSS"),
    ("VOLKSWAGEN", "T-ROC"),
    ("VOLKSWAGEN", "ARTEON"),
    ("VOLKSWAGEN", "TOURAN"),
    # BMW
    ("BMW", "1 SERIES"),
    ("BMW", "2 SERIES"),
    ("BMW", "3 SERIES"),
    ("BMW", "4 SERIES"),
    ("BMW", "5 SERIES"),
    ("BMW", "X1"),
    ("BMW", "X3"),
    ("BMW", "X5"),
    # Mercedes-Benz
    ("MERCEDES-BENZ", "A-CLASS"),
    ("MERCEDES-BENZ", "B-CLASS"),
    ("MERCEDES-BENZ", "C-CLASS"),
    ("MERCEDES-BENZ", "C-CLASS STATIONWAGON"),
    ("MERCEDES-BENZ", "E-CLASS"),
    ("MERCEDES-BENZ", "E-CLASS STATIONWAGON"),
    ("MERCEDES-BENZ", "CLA-CLASS"),
    ("MERCEDES-BENZ", "GLA-CLASS"),
    ("MERCEDES-BENZ", "GLB-CLASS"),
    ("MERCEDES-BENZ", "GLC-CLASS"),
    # Audi
    ("AUDI", "A1"),
    ("AUDI", "A3"),
    ("AUDI", "A4"),
    ("AUDI", "A4 AVANT"),
    ("AUDI", "A5"),
    ("AUDI", "A6"),
    ("AUDI", "Q2"),
    ("AUDI", "Q3"),
    ("AUDI", "Q5"),
    # Peugeot
    ("PEUGEOT", "208"),
    ("PEUGEOT", "2008"),
    ("PEUGEOT", "308"),
    ("PEUGEOT", "308 SW"),
    ("PEUGEOT", "3008"),
    ("PEUGEOT", "508"),
    ("PEUGEOT", "5008"),
]

SPEC_LABELS = [
    "Ref No",
    "Body Type",
    "Chassis No",
    "Model Code",
    "Grade",
    "Engine model",
    "Registration Year/Month",
    "Odometer",
    "Displacement",
    "Steering",
    "Transmission",
    "Passengers",
    "Door",
    "Dimension",
    "Size",
    "Exterior Color",
    "Interior Color",
    "Drive Type",
    "Fuel Type",
    "Location",
    "Option",
    "Vehicle Keywords",
    "Comment",
]

OUTPUT_DIR = "data"
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "sbi_automated_stock.csv")
TARGET_COUNT = 50
MAX_INSPECT_PER_MODEL = 10


def build_search_url(make, model):
    mk = quote_plus(make)
    md = quote_plus(model)
    return (
        f"https://sbimotor.com/en/cars?q%5Bmaker_maker_eq%5D={mk}"
        f"&q%5Bcar_model_model_eq%5D={md}"
        f"&q%5Bregistration_gteq_starttime%5D={MIN_YEAR}%2F01%2F01"
        f"&q%5Bregistration_lteq_endtime%5D={MAX_YEAR}%2F12%2F31"
        f"&commit=Search"
    )


def harvest_listing_urls(make, model):
    search_url = build_search_url(make, model)
    print(f"Scouting SBI search page: {make} {model}")
    try:
        res = requests.get(search_url, headers=HEADERS, timeout=15)
    except requests.RequestException:
        return []

    if res.status_code != 200:
        return []

    candidate_links = []
    soup = BeautifulSoup(res.text, "html.parser")
    for a in soup.select("a[href*='/cars/']"):
        href = a.get("href", "")
        if re.search(r"/cars/[^/]+/[^/]+/\d{6,}", href):
            full_url = (
                href
                if href.startswith("http")
                else f"https://sbimotor.com{href}"
            )
            full_url = full_url.split("?")[0]
            if "/en/cars/" not in full_url and "/cars/" in full_url:
                full_url = full_url.replace(
                    "sbimotor.com/cars/", "sbimotor.com/en/cars/"
                )
            if full_url not in candidate_links:
                candidate_links.append(full_url)

    random.shuffle(candidate_links)
    print(
        f"Harvested {len(candidate_links)} URLs. Inspecting up to {MAX_INSPECT_PER_MODEL}."
    )
    return candidate_links[:MAX_INSPECT_PER_MODEL]


def extract_sbi_spec(soup, spec_text, label):
    for el in soup.find_all(["th", "td", "dt", "span", "div"]):
        txt = el.get_text(" ", strip=True).rstrip("/").rstrip(":").strip()
        if txt.lower() == label.lower():
            nxt = el.find_next_sibling(["td", "dd", "span", "div"])
            if nxt:
                val = nxt.get_text(" ", strip=True).lstrip("/").lstrip(":").strip()
                val = re.sub(
                    r"Full\s*Chassis\s*No.*$", "", val, flags=re.IGNORECASE
                ).strip()
                if not val or val.lower() in ["--", "-", "n/a", "none", "ask"]:
                    return "Blank"
                return val

    other_labels = [re.escape(l) for l in SPEC_LABELS if l.lower() != label.lower()]
    stop_pattern = "|".join(other_labels)
    pattern = rf"{re.escape(label)}\s*(?:/|:)?\s*(.+?)(?=\s*(?:{stop_pattern})\b|\n|$)"
    m = re.search(pattern, spec_text, re.IGNORECASE)
    if not m:
        return "Blank"

    val = m.group(1).strip().lstrip("/").lstrip(":").strip()
    val = re.sub(r"Full\s*Chassis\s*No.*$", "", val, flags=re.IGNORECASE).strip()
    if not val or val.lower() in ["--", "-", "n/a", "none", "ask"]:
        return "Blank"
    return val


def extract_available_features(soup, page_text):
    meta_desc = soup.find("meta", attrs={"name": "description"})
    search_blob = (
        (meta_desc.get("content", "") + " " + page_text) if meta_desc else page_text
    )

    m = re.search(
        r"options\s+installed\s*:\s*([^\.\n]+)", search_blob, re.IGNORECASE
    )
    if m:
        raw_opts = m.group(1)
        raw_opts = re.split(r"Car\s+price|Total\s+price", raw_opts, flags=re.IGNORECASE)[0]
        opts = [o.strip() for o in raw_opts.split(",") if o.strip()]
        if opts:
            return ", ".join(opts)

    active_features = []
    for el in soup.select(
        ".option .active, .option .on, .option td.active, .option li.active, "
        "table .active, table .on, .selected, .checked"
    ):
        txt = el.get_text(" ", strip=True)
        if txt and 1 < len(txt) < 40 and txt not in active_features:
            active_features.append(txt)

    return ", ".join(active_features) if active_features else "Blank"


def extract_sbi_images(soup, ref_no):
    image_links = []
    ignore_tokens = ["logo", "icon", "flag", "banner", "button", "whatsapp", "sns", "svg"]

    for tag in soup.select("img, a[href*='.jpg'], a[href*='.jpeg'], a[href*='.png']"):
        src = (
            tag.get("data-src")
            or tag.get("data-lazy")
            or tag.get("src")
            or tag.get("href")
            or ""
        )
        if not src or any(tok in src.lower() for tok in ignore_tokens):
            continue

        if any(ext in src.lower() for ext in [".jpg", ".jpeg", ".png", ".webp"]):
            if src.startswith("//"):
                src = "https:" + src
            elif src.startswith("/"):
                src = "https://sbimotor.com" + src

            if ref_no in src or any(
                k in src.lower()
                for k in [
                    "car",
                    "vehicle",
                    "photo",
                    "image",
                    "cloudfront",
                    "s3",
                    "upload",
                ]
            ):
                if src not in image_links:
                    image_links.append(src)

    return image_links


def parse_vehicle(url):
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
    except requests.RequestException:
        return None

    if res.status_code != 200:
        return None

    soup = BeautifulSoup(res.text, "html.parser")
    page_text = soup.get_text(separator=" ")

    if re.search(r"this\s+unit\s+is\s+sold\s+out", page_text, re.IGNORECASE):
        print("Skipped: Vehicle is sold out.")
        return None

    price_match = re.search(
        r"Car\s*Price\s*(?:US\$|\$|USD\s*)([\d,]+)", page_text, re.IGNORECASE
    )
    if not price_match:
        price_match = re.search(r"(?:US\$|\$)\s*([\d,]+)\s*FOB", page_text, re.IGNORECASE)

    if price_match:
        fob_price_usd = int(price_match.group(1).replace(",", ""))
        if fob_price_usd < 500 or fob_price_usd > 80000:
            print("Skipped: Price out of valid range.")
            return None
    else:
        print("Skipped: No valid USD FOB price found.")
        return None

    spec_text = (
        page_text.split("Specifications", 1)[-1]
        if "Specifications" in page_text
        else page_text
    )

    ref_no = extract_sbi_spec(soup, spec_text, "Ref No")
    if ref_no == "Blank":
        ref_no = url.strip("/").split("/")[-1]

    reg_year_month = extract_sbi_spec(soup, spec_text, "Registration Year/Month")
    year_match = re.search(r"\b(20\d{2})\b", reg_year_month)
    if not year_match:
        year_match = re.search(r"\b(20\d{2})\b", page_text[:600])
    year = int(year_match.group(1)) if year_match else 0

    if year not in ALLOWED_YEARS:
        print(f"Skipped: Year {year} not in {ALLOWED_YEARS}.")
        return None

    body_shape = extract_sbi_spec(soup, spec_text, "Body Type")
    chassis_no = extract_sbi_spec(soup, spec_text, "Chassis No")
    model_code = extract_sbi_spec(soup, spec_text, "Model Code")
    grade = extract_sbi_spec(soup, spec_text, "Grade")
    engine_model = extract_sbi_spec(soup, spec_text, "Engine model")
    mileage = extract_sbi_spec(soup, spec_text, "Odometer")

    url_parts = url.strip("/").split("/")
    make_from_url = (
        url_parts[-3].replace("_", " ").strip() if len(url_parts) >= 3 else ""
    )
    model_from_url = (
        url_parts[-2].replace("_", " ").strip() if len(url_parts) >= 2 else ""
    )

    car_info_match = re.search(
        r"Car\s+Information\.\s*(?:20\d{2})?\s*(?:AT|MT)?\s*([A-Za-z0-9\s\-_]+?)(?=\s*This\s*20|\n|$)",
        page_text,
        re.IGNORECASE,
    )

    if car_info_match and len(car_info_match.group(1).strip()) > 3:
        clean_title = car_info_match.group(1).strip()
    elif make_from_url and model_from_url:
        suffix = (
            model_code
            if model_code != "Blank"
            else (grade if grade != "Blank" else "")
        )
        clean_title = f"{make_from_url} {model_from_url} {suffix}".strip()
    else:
        clean_title = "Blank"

    clean_title = re.sub(rf"(?i)^\s*{year}\s*", "", clean_title)
    clean_title = re.sub(r"(?i)Japanese\s*Used\s*Cars.*$", "", clean_title).strip()
    title = re.sub(r"\s+", " ", clean_title) if clean_title else "Blank"

    raw_disp = extract_sbi_spec(soup, spec_text, "Displacement")
    if raw_disp != "Blank":
        disp_digits = re.sub(r"[^\d]", "", raw_disp)
        if disp_digits.endswith("000") and len(disp_digits) >= 6:
            disp_digits = disp_digits[:-3]
        engine_cc = disp_digits if disp_digits else "Blank"
    else:
        engine_cc = "Blank"

    steering = extract_sbi_spec(soup, spec_text, "Steering")
    transmission = extract_sbi_spec(soup, spec_text, "Transmission")
    seats = extract_sbi_spec(soup, spec_text, "Passengers")
    doors = extract_sbi_spec(soup, spec_text, "Door")
    dimension_m3 = extract_sbi_spec(soup, spec_text, "Dimension")
    size = extract_sbi_spec(soup, spec_text, "Size")
    color = extract_sbi_spec(soup, spec_text, "Exterior Color")
    interior_color = extract_sbi_spec(soup, spec_text, "Interior Color")
    drive_system = extract_sbi_spec(soup, spec_text, "Drive Type")
    fuel_type = extract_sbi_spec(soup, spec_text, "Fuel Type")
    location = extract_sbi_spec(soup, spec_text, "Location")

    available_features = extract_available_features(soup, page_text)
    image_links = extract_sbi_images(soup, ref_no)

    if not image_links:
        print("Skipped: No vehicle images found.")
        return None

    return {
        "stock_id": ref_no,
        "title": title,
        "year": year,
        "month_year": reg_year_month,
        "fob_price_usd": fob_price_usd,
        "mileage": mileage,
        "engine_cc": engine_cc,
        "engine_model": engine_model,
        "transmission": transmission,
        "model_code": model_code,
        "chassis_no": chassis_no,
        "steering": steering,
        "fuel_type": fuel_type,
        "seats": seats,
        "body_shape": body_shape,
        "color": color,
        "interior_color": interior_color,
        "drive_system": drive_system,
        "doors": doors,
        "grade": grade,
        "dimension_m3": dimension_m3,
        "size": size,
        "location": location,
        "available_features": available_features,
        "primary_image": image_links[0],
        "gallery_images": " | ".join(image_links[:15]),
        "source_url": url,
    }


def run_spider():
    print(f"Starting SBI Motor extraction (Target: {TARGET_COUNT} vehicles)...")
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
                    f"{car_data['title']} | Model: {car_data['model_code']} | "
                    f"Chassis: {car_data['chassis_no']} | USD {car_data['fob_price_usd']:,}"
                )

    if extracted_data:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=extracted_data[0].keys())
            writer.writeheader()
            writer.writerows(extracted_data)
        print(f"Exported {len(extracted_data)} SBI vehicles to {OUTPUT_CSV}")
    else:
        print("No matching SBI vehicles found.")


if __name__ == "__main__":
    run_spider()