import time
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


BASE_URL = "https://www.coralsoftheworld.org"
INDEX_URL = BASE_URL + "/species_factsheets/"


def setup_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    return driver


def get_genus_links(driver):
    driver.get(INDEX_URL)
    time.sleep(5)  # wait for JS to render

    soup = BeautifulSoup(driver.page_source, "html.parser")

    genus_links = []

    for a in soup.find_all("a", href=True):
        href = a["href"]

        if href.startswith("/species_factsheets/") \
           and "species_factsheet_summary" not in href \
           and href.count("/") == 3:
            genus_links.append(urljoin(BASE_URL, href))

    genus_links = list(set(genus_links))
    print(f"Found {len(genus_links)} genus pages")
    return genus_links


def get_species_links(driver, genus_url):
    driver.get(genus_url)
    time.sleep(3)

    soup = BeautifulSoup(driver.page_source, "html.parser")

    species_links = []

    for a in soup.find_all("a", href=True):
        if "species_factsheet_summary" in a["href"]:
            species_links.append(urljoin(BASE_URL, a["href"]))

    return list(set(species_links))


def parse_species_page(driver, url):
    driver.get(url)
    time.sleep(2)

    soup = BeautifulSoup(driver.page_source, "html.parser")

    data = {"url": url}

    title = soup.find("h1")
    data["species_name"] = title.text.strip() if title else None

    paragraphs = soup.find_all("p", class_="mini-vertical-buffer")

    for p in paragraphs:
        strong = p.find("strong")
        if strong:
            key = strong.text.replace(":", "").strip()
            value = p.text.replace(strong.text, "").strip()
            data[key] = value

    return data


def scrape_all():
    driver = setup_driver()

    all_species_links = []

    genus_links = get_genus_links(driver)

    for genus in genus_links:
        print("Scanning genus:", genus)
        links = get_species_links(driver, genus)
        all_species_links.extend(links)

    all_species_links = list(set(all_species_links))
    print(f"\nTotal species found: {len(all_species_links)}")

    all_data = []

    for i, link in enumerate(all_species_links):
        print(f"[{i+1}/{len(all_species_links)}] {link}")
        try:
            data = parse_species_page(driver, link)
            all_data.append(data)
        except Exception as e:
            print("Error:", e)

    driver.quit()

    return all_data


if __name__ == "__main__":
    results = scrape_all()

    df = pd.DataFrame(results)
    df.to_csv("coral_species_data.csv", index=False)
    df.to_json("coral_species_data.json", orient="records", indent=4)

    print("Scraping completed.")