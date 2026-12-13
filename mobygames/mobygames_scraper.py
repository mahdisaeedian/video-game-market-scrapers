import ssl
import urllib.request
import urllib.error
from bs4 import BeautifulSoup
import time
import random
import csv
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from fake_useragent import UserAgent

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Initialize fake user agent generator
ua = UserAgent()

# Generate a list of 20 user agents
def generate_user_agents(count=20):
    return [ua.random for _ in range(count)]

# Initial user agent list
user_agents = generate_user_agents()
user_agent_counter = 0

# Proxy list (optional, uncomment and configure if you have proxies)
# proxy_list = [
#     'http://proxy1:port',
#     'http://proxy2:port',
#     # Add more proxies here
# ]
# proxy_counter = 0

# Specify the directory where you want to save the CSV files
output_directory = "output"

# Function to scrape a single game ID
def scrape_game(i, user_agent, retries=0):
    global user_agents, user_agent_counter  # , proxy_list, proxy_counter

    game_url = f"https://www.mobygames.com/game/{i}/"
    logging.info("Scraping data of game ID: %d", i)
    logging.info("URL: %s", game_url)

    hdr = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'User-Agent': user_agent
    }
    # Disable SSL certificate verification
    ssl._create_default_https_context = ssl._create_unverified_context

    # Proxy setup (uncomment if using proxies)
    # proxy = proxy_list[proxy_counter % len(proxy_list)]
    # proxy_handler = urllib.request.ProxyHandler({'http': proxy, 'https': proxy})
    # opener = urllib.request.build_opener(proxy_handler)
    # urllib.request.install_opener(opener)

    game_data = {
        'Number': i,
        'Game Title': '',
        'Actual Title': '',
        'Release Date': '',
        'Initial Platform': '',
        'Other Platforms': '',
        'Publisher': '',
        'Developer': '',
        'Genre': '',
        'Business Model': '',
        'Price': '',
        'Multiplayer Options': '',
        'Number of Offline Players': '',
        'Number of Online Players': '',
        'Number of Players Supported': '',
        'Moby Score': '',
        'Rank': '',
        'Perspective': '',
        'Visual': '',
        'Gameplay': '',
        'Interface': '',
        'Setting': '',
        'Narrative': '',
        'Misc': '',
        'Media Type': '',
        'Price Threshold': '',
        'Pacing': '',
        'Game URL': game_url
    }

    attempt = 0
    while True:
        try:
            page = urllib.request.Request(game_url, headers=hdr)
            with urllib.request.urlopen(page, timeout=10) as response:
                content = response.read()
            logging.info("Web page content retrieved successfully for game ID %d", i)

            soup = BeautifulSoup(content, 'html.parser')
            logging.info("Web page parsed successfully for game ID %d", i)

            # Increment user agent counter and regenerate user agents every 100 requests
            user_agent_counter += 1
            if user_agent_counter % 100 == 0:
                logging.info("Regenerating user agents after %d requests", user_agent_counter)
                user_agents = generate_user_agents()

            # Increment proxy counter (uncomment if using proxies)
            # proxy_counter += 1

            # Find the canonical link
            canonical_tag = soup.find('link', rel='canonical')
            canonical_url = canonical_tag['href'] if canonical_tag and 'href' in canonical_tag.attrs else 'N/A'

            match = re.search(r"https://www.mobygames.com/game/\d+/(.+?)/?$", canonical_url)
            game_data['Game Title'] = match.group(1).replace('-', ' ').title() if match else 'N/A'
            game_data['Actual Title'] = canonical_url.split('/')[-2] if match else 'N/A'

            # Extract Release Date and Initial Platform
            release_date_tag = soup.find('dt', string='Released')
            game_data['Release Date'] = release_date_tag.find_next('dd').find(
                'a').text.strip() if release_date_tag else 'N/A'

            initial_platform_tag = release_date_tag.find_next('dd') if release_date_tag else None
            initial_platform_match = re.search(r'on\s*<a\s*href="[^"]+">\s*([^<]+)\s*</a>',
                                              str(initial_platform_tag)) if initial_platform_tag else None
            game_data['Initial Platform'] = initial_platform_match.group(1).strip() if initial_platform_match else 'N/A'

            # Extract Other Platforms
            other_platforms = []
            platform_list_tag = soup.find('ul', id='platformLinks')
            if platform_list_tag:
                platform_items = platform_list_tag.find_all('li')
                for item in platform_items:
                    platform_link = item.find('a', href=True)
                    platform_name_tag = item.find('span', class_='text-muted').find('a')
                    platform_name = platform_name_tag.text.strip() if platform_name_tag else 'N/A'
                    data_popover = platform_link['data-popover']
                    release_date_match = re.search(r'"release_date":\s*"([^"]+)"', data_popover)
                    release_date = release_date_match.group(1).strip() if release_date_match else 'N/A'
                    other_platforms.append(f"{platform_name} ({release_date})")
            game_data['Other Platforms'] = ', '.join(other_platforms) if other_platforms else 'N/A'

            # Extract Publisher
            publisher_tag = soup.find('dt', string='Publishers')
            game_data['Publisher'] = publisher_tag.find_next('ul', id='publisherLinks').find('li').find(
                'a').text.strip() if publisher_tag else 'N/A'

            # Extract Developer
            developer_tag = soup.find('dt', string='Developers')
            game_data['Developer'] = developer_tag.find_next('ul', id='developerLinks').find('li').find(
                'a').text.strip() if developer_tag else 'N/A'

            # Extract Moby Score and Rank from info-score
            info_score_div = soup.find('div', class_='info-score')
            if info_score_div:
                mobyscore_tag = info_score_div.find('div', class_='mobyscore')
                game_data['Moby Score'] = mobyscore_tag.text.strip() if mobyscore_tag else 'N/A'
                rank_tag = mobyscore_tag.find_next('small', class_='text-muted') if mobyscore_tag else None
                rank_match = re.search(r"#(\d+) of", rank_tag.text.strip()) if rank_tag else None
                game_data['Rank'] = rank_match.group(1) if rank_match else 'N/A'
            else:
                game_data['Moby Score'] = 'N/A'
                game_data['Rank'] = 'N/A'

            # Extract data from info-genres
            info_genres_div = soup.find('div', class_='info-genres')
            if info_genres_div:
                metadata_tags = info_genres_div.find_all('dl', class_='metadata')
                for metadata in metadata_tags:
                    dt_tags = metadata.find_all('dt')
                    for dt in dt_tags:
                        field_name = dt.text.strip()
                        dd = dt.find_next_sibling('dd')
                        if dd:
                            links = dd.find_all('a')
                            values = [link.text.strip() for link in links] if links else ['N/A']
                            if field_name == 'Genre':
                                game_data['Genre'] = ', '.join(values)
                            elif field_name == 'Perspective':
                                game_data['Perspective'] = ', '.join(values)
                            elif field_name == 'Gameplay':
                                game_data['Gameplay'] = ', '.join(values)
                            elif field_name == 'Interface':
                                game_data['Interface'] = ', '.join(values)
                            elif field_name == 'Narrative':
                                game_data['Narrative'] = ', '.join(values)
                            elif field_name == 'Misc':
                                game_data['Misc'] = ', '.join(values)
                            elif field_name == 'Setting':
                                game_data['Setting'] = ', '.join(values)
                            elif field_name == 'Visual':
                                game_data['Visual'] = ', '.join(values)
                            elif field_name == 'Pacing':
                                game_data['Pacing'] = ', '.join(values)

            # Extract data from info-specs
            info_specs_div = soup.find('div', class_='info-specs')
            if info_specs_div:
                metadata_tags = info_specs_div.find_all('dl', class_='metadata')
                for metadata in metadata_tags:
                    dt_tags = metadata.find_all('dt')
                    for dt in dt_tags:
                        field_name = dt.text.strip()
                        dd = dt.find_next_sibling('dd')
                        if dd:
                            links = dd.find_all('a')
                            values = [link.text.strip() for link in links] if links else ['N/A']
                            if field_name == 'Business Model':
                                game_data['Business Model'] = ', '.join(values)
                            elif field_name == 'Number of Offline Players':
                                game_data['Number of Offline Players'] = ', '.join(values)
                            elif field_name == 'Number of Online Players':
                                game_data['Number of Online Players'] = ', '.join(values)
                            elif field_name == 'Number of Players Supported':
                                game_data['Number of Players Supported'] = ', '.join(values)
                            elif field_name == 'Media Type':
                                game_data['Media Type'] = ', '.join(values)
                            elif field_name == 'Multiplayer Options':
                                game_data['Multiplayer Options'] = ', '.join(values)

            # Extract Price
            price_tags = soup.find_all('div', class_='flex flex-wrap flex-gap')
            platform_prices = []
            platform_counter = 1

            for price_tag in price_tags:
                platform_blocks = price_tag.find_all('div')
                for block in platform_blocks:
                    platform = block.find('b', class_='text-nowrap').text.strip().replace('Buy on ', '')
                    link = block.find('a', class_='link-external')
                    price_info = link.text.strip()
                    new_price = re.search(r'\$(\d+\.\d+)\s*new', price_info)
                    used_price = re.search(r'\$(\d+\.\d+)\s*used', price_info)
                    new_price = new_price.group(1) if new_price else 'N/A'
                    used_price = used_price.group(1) if used_price else 'N/A'

                    platform_prices.append(
                        f"PN{platform_counter}: {platform} - New price: {new_price} - Used price: {used_price}")
                    platform_counter += 1

            game_data['Price'] = ' / '.join(platform_prices) if platform_prices else 'N/A'

            # Extract Price Threshold
            prices = []
            for price_tag in price_tags:
                price_elements = price_tag.find_all('a', text=re.compile(r'\$\d+\.\d+\s*new on'))
                for element in price_elements:
                    price_match = re.search(r'\$(\d+\.\d+)', element.text)
                    if price_match:
                        prices.append(float(price_match.group(1)))

            if prices:
                min_price = min(prices)
                max_price = max(prices)
                if min_price == max_price:
                    game_data['Price Threshold'] = f"${min_price:.2f}"
                else:
                    game_data['Price Threshold'] = f"${min_price:.2f}-${max_price:.2f}"
            else:
                game_data['Price Threshold'] = 'N/A'

            return game_data

        except urllib.error.HTTPError as e:
            if e.code == 429:
                attempt += 1
                delay = min(2 ** attempt + random.uniform(0.5, 1.5), 60)  # Cap backoff at 60 seconds
                logging.warning("Rate limit hit for game ID %d. Retrying after %d seconds...", i, delay)
                time.sleep(delay)
                continue
            else:
                logging.error("HTTP error for game ID %d: %s", i, str(e))
                break
        except Exception as e:
            logging.error("Error occurred while scraping game ID %d: %s", i, str(e))
            break

    return game_data  # Return default data if all retries fail

# Function to save data to CSV
def save_to_csv(data, first_id, last_id):
    file_name = f"{output_directory}game_data_{first_id}-{last_id}.csv"
    keys = data[0].keys()  # Use the keys from the first dictionary in the list
    try:
        with open(file_name, 'w', newline='', encoding='utf-8') as output_file:
            dict_writer = csv.DictWriter(output_file, fieldnames=keys)
            dict_writer.writeheader()
            dict_writer.writerows(data)
        logging.info("CSV file saved: %s", file_name)
    except PermissionError as e:
        logging.error("Permission denied when saving CSV: %s", str(e))
        raise

# Main scraping loop
record_count = 0  # Initialize record count
batch_size = 500  # Number of records per CSV file
scraped_data = []  # Initialize scraped data list
start_id = 141000   # Starting game ID
end_id = 146500     # Ending game ID

# Increase the number of workers to maximize speed
with ThreadPoolExecutor(max_workers=5) as executor:  # Adjust based on CPU capacity
    futures = [executor.submit(scrape_game, i, random.choice(user_agents)) for i in range(start_id, end_id + 1)]
    for future in as_completed(futures):
        game_data = future.result()
        if game_data:
            scraped_data.append(game_data)
            record_count += 1
            logging.info("Game data appended to the list. Total records: %d", record_count)

            if record_count % batch_size == 0:
                # Get first and last game IDs in the current batch
                first_id = scraped_data[0]['Number']
                last_id = scraped_data[-1]['Number']
                save_to_csv(scraped_data, first_id, last_id)
                logging.info("CSV file for records %d-%d saved successfully.", first_id, last_id)
                scraped_data = []  # Clear the list after saving

        # Sleep for a random interval between 0.2 and 0.8 seconds
        time.sleep(random.uniform(0.2, 1.0))

# Save any remaining data to a final CSV file
if scraped_data:
    first_id = scraped_data[0]['Number']
    last_id = scraped_data[-1]['Number']
    save_to_csv(scraped_data, first_id, last_id)
    logging.info("Final CSV file for records %d-%d saved.", first_id, last_id)