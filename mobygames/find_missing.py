import ssl
import urllib.request
import urllib.error
from bs4 import BeautifulSoup
import time
import random
import csv
import logging
import re
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from fake_useragent import UserAgent

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

ua = UserAgent()
def generate_user_agents(count=100):
    return list(set(ua.random for _ in range(count * 3)))[:count]

user_agents = generate_user_agents()
user_agent_counter = 0

output_directory = "output"

MAX_RETRIES = 6

proxy_pool = [
    None,  # No proxy as fallback
    # 'http://proxy1.example.com:port',
    # 'http://proxy2.example.com:port',
]

proxy_index = 0

def scrape_game(i, user_agent):
    global user_agents, user_agent_counter, proxy_index

    game_url = f"https://www.mobygames.com/game/{i}/"
    logging.info("Scraping data of game ID: %d", i)
    logging.info("URL: %s", game_url)

    game_data = {'Number': i, 'Game Title': '', 'Actual Title': '', 'Release Date': '', 'Initial Platform': '',
                 'Other Platforms': '', 'Publisher': '', 'Developer': '', 'Genre': '', 'Business Model': '',
                 'Price': '', 'Multiplayer Options': '', 'Number of Offline Players': '',
                 'Number of Online Players': '', 'Number of Players Supported': '', 'Moby Score': '', 'Rank': '',
                 'Perspective': '', 'Visual': '', 'Gameplay': '', 'Interface': '', 'Setting': '', 'Narrative': '',
                 'Misc': '', 'Media Type': '', 'Price Threshold': '', 'Pacing': '', 'Game URL': game_url}

    attempt = 0
    while attempt < MAX_RETRIES:
        try:
            headers = {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'User-Agent': user_agent
            }
            ssl._create_default_https_context = ssl._create_unverified_context

            proxy = proxy_pool[proxy_index % len(proxy_pool)]
            proxy_index += 1
            if proxy:
                proxy_handler = urllib.request.ProxyHandler({'http': proxy, 'https': proxy})
                opener = urllib.request.build_opener(proxy_handler)
            else:
                opener = urllib.request.build_opener()

            request = urllib.request.Request(game_url, headers=headers)
            with opener.open(request, timeout=20) as response:
                content = response.read()

            soup = BeautifulSoup(content, 'html.parser')
            user_agent_counter += 1
            if user_agent_counter % 50 == 0:
                user_agents = generate_user_agents()

            canonical_tag = soup.find('link', rel='canonical')
            canonical_url = canonical_tag['href'] if canonical_tag and 'href' in canonical_tag.attrs else 'N/A'
            match = re.search(r"https://www.mobygames.com/game/\d+/(.+?)/?$", canonical_url)
            game_data['Game Title'] = match.group(1).replace('-', ' ').title() if match else 'N/A'
            game_data['Actual Title'] = canonical_url.split('/')[-2] if match else 'N/A'

            release_date_tag = soup.find('dt', string='Released')
            game_data['Release Date'] = release_date_tag.find_next('dd').find('a').text.strip() if release_date_tag else 'N/A'

            initial_platform_tag = release_date_tag.find_next('dd') if release_date_tag else None
            initial_platform_match = re.search(r'on\s*<a\s*href=\"[^\"]+\">\s*([^<]+)\s*</a>', str(initial_platform_tag)) if initial_platform_tag else None
            game_data['Initial Platform'] = initial_platform_match.group(1).strip() if initial_platform_match else 'N/A'

            return game_data

        except urllib.error.HTTPError as e:
            if e.code == 429:
                delay = random.uniform(5, 20)
                logging.warning("HTTP 429: Retrying game ID %d in %.1f sec", i, delay)
                time.sleep(delay)
                attempt += 1
                continue
            else:
                logging.error("HTTP error for game ID %d: %s", i, str(e))
                break
        except (urllib.error.URLError, ssl.SSLError) as e:
            logging.warning("Network error for game ID %d: %s. Retrying...", i, str(e))
            time.sleep(random.uniform(3, 6))
            attempt += 1
            continue
        except Exception as e:
            logging.error("Unhandled error for game ID %d: %s", i, str(e))
            break

    return None

def save_to_csv(data, first_id, last_id):
    file_name = f"{output_directory}game_data_{first_id}-{last_id}.csv"
    keys = data[0].keys()
    with open(file_name, 'w', newline='', encoding='utf-8') as output_file:
        writer = csv.DictWriter(output_file, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)
    logging.info("Saved CSV: %s", file_name)

record_count = 0
batch_size = 500
scraped_data = []

try:
    df = pd.read_excel("data/empty_Game Title.xlsx")
    game_ids = df['Number'].dropna().astype(int).tolist()
    logging.info("Loaded %d game IDs from Excel", len(game_ids))
except Exception as e:
    logging.error("Failed to read Excel file: %s", str(e))
    raise

with ThreadPoolExecutor(max_workers=15) as executor:
    futures = {executor.submit(scrape_game, i, random.choice(user_agents)): i for i in game_ids}
    for future in as_completed(futures):
        game_data = future.result()
        if game_data:
            scraped_data.append(game_data)
            record_count += 1
            if record_count % batch_size == 0:
                save_to_csv(scraped_data, scraped_data[0]['Number'], scraped_data[-1]['Number'])
                scraped_data.clear()
        time.sleep(random.uniform(0.01, 0.05))

if scraped_data:
    save_to_csv(scraped_data, scraped_data[0]['Number'], scraped_data[-1]['Number'])
