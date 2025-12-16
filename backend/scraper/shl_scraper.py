# """
# SHL Product Catalog Scraper

# This script scrapes the SHL product catalog to collect all available assessments.
# Target: 377+ individual test solutions as required by the assignment.
# """

# import requests
# from bs4 import BeautifulSoup
# import json
# import time
# import re
# from typing import List, Dict, Optional
# from dataclasses import dataclass, asdict
# import os

# # Base URLs
# CATALOG_URL = "https://www.shl.com/solutions/products/product-catalog/"
# BASE_URL = "https://www.shl.com"

# # Headers to mimic browser
# HEADERS = {
#     "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
#     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
#     "Accept-Language": "en-US,en;q=0.5",
# }

# @dataclass
# class Assessment:
#     """Represents an SHL assessment"""
#     name: str
#     url: str
#     description: str = ""
#     test_type: List[str] = None  # K, P, A, B, S
#     duration: Optional[str] = None
#     remote_testing: bool = False
#     adaptive_testing: bool = False
#     job_levels: List[str] = None
#     languages: List[str] = None


# def get_page(url: str, max_retries: int = 3) -> Optional[BeautifulSoup]:
#     """Fetch a page and return BeautifulSoup object"""
#     for attempt in range(max_retries):
#         try:
#             response = requests.get(url, headers=HEADERS, timeout=30)
#             response.raise_for_status()
#             return BeautifulSoup(response.text, 'lxml')
#         except requests.RequestException as e:
#             print(f"  Attempt {attempt + 1} failed: {e}")
#             time.sleep(2 ** attempt)
#     return None


# def extract_assessment_links_from_page(soup: BeautifulSoup) -> List[str]:
#     """Extract all assessment detail page links from a catalog page"""
#     links = []
    
#     # Find all links that lead to assessment detail pages
#     # Pattern: /products/product-catalog/view/assessment-name/
#     for a_tag in soup.find_all('a', href=True):
#         href = a_tag['href']
#         if '/product-catalog/view/' in href or '/products/product-catalog/view/' in href:
#             full_url = href if href.startswith('http') else BASE_URL + href
#             if full_url not in links:
#                 links.append(full_url)
    
#     return links


# def extract_test_types_from_page(soup: BeautifulSoup, link: str) -> List[str]:
#     """Extract test type indicators from catalog page row"""
#     # This will be extracted from the catalog page row, looking for type indicators
#     types = []
#     # Look for common type patterns in table or list
#     text = soup.get_text()
#     if 'Knowledge' in text or link.lower().find('knowledge') >= 0:
#         types.append('K')
#     if 'Personality' in text or link.lower().find('personality') >= 0:
#         types.append('P')
#     return types if types else ['Unknown']


# def scrape_assessment_detail(url: str) -> Optional[Assessment]:
#     """Scrape detailed information from an assessment page"""
#     soup = get_page(url)
#     if not soup:
#         return None
    
#     # Extract name - usually in h1 or main title
#     name = ""
#     name_elem = soup.find('h1')
#     if name_elem:
#         name = name_elem.get_text(strip=True)
    
#     # Extract description
#     description = ""
#     # Look for description in various possible containers
#     desc_elem = soup.find('div', class_=re.compile(r'description|content|overview', re.I))
#     if desc_elem:
#         description = desc_elem.get_text(strip=True)
#     else:
#         # Try to get first few paragraphs after title
#         paragraphs = soup.find_all('p')
#         desc_parts = []
#         for p in paragraphs[:5]:
#             text = p.get_text(strip=True)
#             if len(text) > 50:  # Skip short paragraphs
#                 desc_parts.append(text)
#         description = ' '.join(desc_parts)[:1000]  # Limit length
    
#     # Extract test types from page content
#     test_types = []
#     page_text = soup.get_text().lower()
#     type_mapping = {
#         'knowledge': 'K',
#         'personality': 'P',
#         'ability': 'A',
#         'behavior': 'B',
#         'simulation': 'S',
#         'skills': 'K',
#         'cognitive': 'A',
#         'competency': 'P'
#     }
#     for keyword, code in type_mapping.items():
#         if keyword in page_text and code not in test_types:
#             test_types.append(code)
    
#     # Extract duration if available
#     duration = None
#     duration_match = re.search(r'(\d+)\s*(minutes?|mins?|hours?|hrs?)', page_text)
#     if duration_match:
#         duration = duration_match.group(0)
    
#     # Extract job levels
#     job_levels = []
#     level_keywords = ['entry-level', 'entry level', 'mid-level', 'mid level', 'senior', 'executive', 'manager', 'director']
#     for level in level_keywords:
#         if level in page_text:
#             job_levels.append(level.replace('-', ' ').title())
    
#     # Check for remote/adaptive testing
#     remote_testing = 'remote' in page_text or 'online' in page_text
#     adaptive_testing = 'adaptive' in page_text
    
#     return Assessment(
#         name=name,
#         url=url,
#         description=description,
#         test_type=test_types if test_types else ['General'],
#         duration=duration,
#         remote_testing=remote_testing,
#         adaptive_testing=adaptive_testing,
#         job_levels=job_levels if job_levels else ['All Levels']
#     )


# def get_all_catalog_pages() -> List[str]:
#     """Get URLs for all pages in the catalog"""
#     pages = [CATALOG_URL]
    
#     # Check for pagination
#     soup = get_page(CATALOG_URL)
#     if not soup:
#         return pages
    
#     # Find pagination links - look for page numbers
#     pagination = soup.find_all('a', href=re.compile(r'page=\d+|/page/\d+'))
#     for link in pagination:
#         href = link['href']
#         full_url = href if href.startswith('http') else BASE_URL + href
#         if full_url not in pages:
#             pages.append(full_url)
    
#     # Also try sequential page numbers if pagination pattern found
#     # Check pages 1-20 to find all pages
#     for page_num in range(1, 21):
#         page_url = f"{CATALOG_URL}?page={page_num}"
#         if page_url not in pages:
#             pages.append(page_url)
    
#     return pages


# def scrape_catalog() -> List[Assessment]:
#     """Main function to scrape the entire SHL catalog"""
#     print("Starting SHL Product Catalog Scraper")
#     print("=" * 50)
    
#     # First, collect all assessment links from catalog pages
#     all_links = set()
#     catalog_pages = get_all_catalog_pages()
    
#     print(f"\nFound {len(catalog_pages)} catalog pages to scrape")
    
#     for i, page_url in enumerate(catalog_pages, 1):
#         print(f"\nScraping catalog page {i}/{len(catalog_pages)}: {page_url}")
#         soup = get_page(page_url)
#         if soup:
#             links = extract_assessment_links_from_page(soup)
#             print(f"  Found {len(links)} assessment links")
#             all_links.update(links)
#         time.sleep(1)  # Be polite
    
#     print(f"\nTotal unique assessment links found: {len(all_links)}")
#     print("=" * 50)
    
#     # Now scrape each assessment detail page
#     assessments = []
#     total = len(all_links)
    
#     for i, url in enumerate(all_links, 1):
#         print(f"\rScraping assessment {i}/{total}: {url[:60]}...", end='', flush=True)
        
#         assessment = scrape_assessment_detail(url)
#         if assessment and assessment.name:
#             assessments.append(assessment)
        
#         time.sleep(0.5)  # Rate limiting
    
#     print(f"\n\nSuccessfully scraped {len(assessments)} assessments")
#     return assessments


# def save_assessments(assessments: List[Assessment], filename: str = "data/assessments.json"):
#     """Save assessments to JSON file"""
#     os.makedirs(os.path.dirname(filename), exist_ok=True)
    
#     data = [asdict(a) for a in assessments]
#     with open(filename, 'w', encoding='utf-8') as f:
#         json.dump(data, f, indent=2, ensure_ascii=False)
    
#     print(f"Saved {len(assessments)} assessments to {filename}")


# def main():
#     """Main entry point"""
#     assessments = scrape_catalog()
    
#     if len(assessments) < 377:
#         print(f"\nWARNING: Only found {len(assessments)} assessments, target is 377+")
#         print("May need to explore additional catalog sections or filters")
#     else:
#         print(f"\nSUCCESS: Found {len(assessments)} assessments (target: 377+)")
    
#     # Save to file
#     save_assessments(assessments)
    
#     # Print sample
#     print("\nSample assessments:")
#     for a in assessments[:3]:
#         print(f"  - {a.name}: {a.url}")
#         print(f"    Types: {a.test_type}, Duration: {a.duration}")


# if __name__ == "__main__":
#     main()



from playwright.sync_api import sync_playwright
import pandas as pd
import time
from tqdm import tqdm

CATALOG_URL = "https://www.shl.com/products/product-catalog/"
BASE_URL = "https://www.shl.com"


def scroll_until_loaded(page, pause=2):
    """
    Scrolls until no new product cards load
    """
    previous_count = 0

    while True:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(pause)

        cards = page.query_selector_all("a[href^='/products/']")
        current_count = len(cards)

        if current_count == previous_count:
            break

        previous_count = current_count


def scrape_catalog():
    products = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        print("Opening SHL product catalog...")
        page.goto(CATALOG_URL, timeout=60000)
        page.wait_for_timeout(5000)

        # Scroll fully
        scroll_until_loaded(page)

        product_links = page.query_selector_all("a[href^='/products/']")

        print(f"Raw product links found: {len(product_links)}")

        for a in product_links:
            href = a.get_attribute("href")
            name = a.inner_text().strip()

            if href and name:
                products.append({
                    "name": name,
                    "url": BASE_URL + href
                })

        browser.close()

    return products


def enrich_products(products):
    """
    Visit each product page and extract description & test metadata
    """
    enriched = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for product in tqdm(products, desc="Enriching product pages"):
            try:
                page.goto(product["url"], timeout=30000)
                page.wait_for_timeout(2000)

                # Broad extraction (safe against layout changes)
                description = page.inner_text("main")

                product["description"] = (
                    description.replace("\n", " ")
                    .replace("\t", " ")
                    .strip()[:3000]
                )

            except Exception:
                product["description"] = ""

            enriched.append(product)

        browser.close()

    return enriched


def main():
    products = scrape_catalog()

    # Deduplicate by URL
    unique = {p["url"]: p for p in products}
    products = list(unique.values())

    print(f"Unique products after deduplication: {len(products)}")

    # 🚨 HARD CHECK (SHL requirement)
    if len(products) < 377:
        raise ValueError(
            "❌ Less than 377 products found. Scraping incomplete."
        )

    # Optional but highly recommended
    products = enrich_products(products)

    df = pd.DataFrame(products)
    df.to_csv("shl_individual_test_solutions.csv", index=False)

    print("✅ Scraping completed successfully")
    print("📁 Saved as shl_individual_test_solutions.csv")


if __name__ == "__main__":
    main()
