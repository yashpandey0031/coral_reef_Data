import requests
import time
import pandas as pd

BASE_URL = "https://www.marinespecies.org/rest"
ROOT_APHIA_ID = 1363  # Scleractinia

visited = set()
species_list = []

def get_children(aphia_id):
    # Use a stack to avoid RecursionError for large trees
    stack = [aphia_id]
    
    while stack:
        current_id = stack.pop()
        if current_id in visited:
            continue
        visited.add(current_id)

        offset = 1 # WoRMS offset starts at 1
        while True:
            url = f"{BASE_URL}/AphiaChildrenByAphiaID/{current_id}?marine_only=true&offset={offset}"
            
            try:
                response = requests.get(url, timeout=15)
                
                # WoRMS returns 204 No Content when no more results are found
                if response.status_code == 204:
                    break
                
                if response.status_code != 200:
                    print(f"Error {response.status_code} at ID {current_id}")
                    break

                children = response.json()
                if not children:
                    break

                for child in children:
                    rank = child.get("rank")
                    status = child.get("status")
                    child_id = child.get("AphiaID")

                    if rank == "Species" and status == "accepted":
                        species_list.append({
                            "aphia_id": child_id,
                            "scientific_name": child.get("scientificname"),
                            "authority": child.get("authority"),
                            "parent_id": current_id,
                            "valid_name": child.get("valid_name"),
                        })
                        print(f"Found: {child.get('scientificname')}") # Progress tracker
                    
                    # If it's a genus or family, add to stack to explore later
                    elif child_id and child_id not in visited:
                        stack.append(child_id)

                # Move to next page
                offset += 50 # Default WoRMS page size is 50
                time.sleep(0.2) # Gentle rate limiting

            except Exception as e:
                print(f"Request failed: {e}")
                break

if __name__ == "__main__":
    print("Fetching Scleractinia taxonomy tree (this may take a while)...")
    get_children(ROOT_APHIA_ID)

    print(f"\nTotal accepted species found: {len(species_list)}")

    if species_list:
        df = pd.DataFrame(species_list)
        df.to_csv("scleractinia_species.csv", index=False)
        print("Saved to scleractinia_species.csv")
    else:
        print("No species found. Check your connection or AphiaID.")