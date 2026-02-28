import requests
from bs4 import BeautifulSoup
import csv
import time
import re

base_url = "https://www.coralsoftheworld.org"
species_list_url = "https://www.coralsoftheworld.org/coral_id/"

# Step 1: Get the list of all species from Coral ID page
response = requests.get(species_list_url)
soup = BeautifulSoup(response.text, 'html.parser')




# Find links to species factsheets. Adjust selector based on page structure (inspect the page)
# Assuming species names are in links under genera
species_links = []
for a in soup.find_all('a', href=True):
    href = a['href']
    if '/species_factsheets/species_factsheet_summary/' in href:
        full_url = base_url + href if href.startswith('/') else href
        species_name = a.text.strip().replace(' ', '_').lower()
        species_links.append(full_url)
    elif 'species_factsheet_summary' in href:
        full_url = base_url + '/' + href if not href.startswith('http') else href
        species_links.append(full_url)

# Remove duplicates
species_links = list(set(species_links))
print(f"Found {len(species_links)} species links")

# Step 2: Extract info for each species like in the screenshot
data = []
for idx, url in enumerate(species_links):
    try:
        resp = requests.get(url)
        page_soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Extract sections based on structure (bold headers)
        text = page_soup.get_text()
        
        species_name = re.search(r'([A-Z][a-z]+ [a-z]+[a-z]*)(?:\s|$)', url.split('/')[-1]).group(1) if re.search(r'([A-Z][a-z]+ [a-z]+[a-z]*)(?:\s|$)', url.split('/')[-1]) else 'Unknown'
        
        sections = {
            'Characters': '',
            'Colour': '',
            'Similar Species': '',
            'Habitat': '',
            'Abundance': '',
            'Taxonomic References': '',
            'Identification Guides': ''
        }
        
        for key in sections:
            pattern = re.compile(rf'{key}:\s*([^\n\r]+(?:\n\s*[^\n\r]+)*?)(?=\n[A-Z][a-z]+:|\Z)', re.IGNORECASE | re.DOTALL)
            match = pattern.search(text)
            if match:
                sections[key] = match.group(1).strip()
        
        row = {
            'Species': species_name,
            **sections
        }
        data.append(row)
        
        print(f"Processed {idx+1}/{len(species_links)}: {species_name}")
        time.sleep(1)  # Be polite to server
        
    except Exception as e:
        print(f"Error processing {url}: {e}")
        continue

# Step 3: Save to CSV
if data:
    keys = data[0].keys()
    with open('coral_species_data.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)
    
    print(f"Saved {len(data)} species to coral_species_data.csv")
else:
    print("No data collected")
