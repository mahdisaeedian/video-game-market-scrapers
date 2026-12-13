import ssl
import urllib.request
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import csv
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Function to generate a new user agent
def generate_user_agent():
    # Your logic to generate a new user agent goes here
    return "New User Agent"

# Specify the directory where you want to save the CSV files
output_directory = "output"

# Define the URLs for games
game_urls = [
    "https://www.pricecharting.com/game/playstation-5/playstation-5-console-disc-version#completed-auctions-cib",
    "https://www.pricecharting.com/game/playstation-5/playstation-5-disc-edition-console-god-of-war-ragnarok-bundle?q=playstation+5+disc+edition+console+god+of+war+ragnarok+bundle",
    # Add more URLs as needed
]

# Create an empty list to store scraped data
scraped_data = []

# Counter to track the number of records processed
record_count = 0

# Iterate over the game URLs and scrape data
for i, game_url in enumerate(game_urls, start=1):
    logging.info("Scraping data from URL: %s", game_url)

    hdr = {'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
           'User-Agent': generate_user_agent()}
    # Disable SSL certificate verification
    ssl._create_default_https_context = ssl._create_unverified_context

    try:
        page = urllib.request.Request(game_url, headers=hdr)
        content = urllib.request.urlopen(page).read()
        logging.info("Web page content retrieved successfully.")

        soup = BeautifulSoup(content, 'html.parser')
        logging.info("Web page parsed successfully.")

        # Find the price elements
        price_elements = soup.find_all('td', {'id': ['used_price', 'complete_price', 'new_price', 'graded_price', 'box_only_price', 'manual_only_price']})

        # Extract price information
        prices = {}
        for element in price_elements:
            price_id = element['id']
            price_span = element.find('span', class_='price js-price')
            price = price_span.text.strip() if price_span else 'N/A'
            prices[price_id] = price

        scraped_data.append([i, prices['used_price'], prices['complete_price'], prices['new_price'], prices['graded_price'], prices['box_only_price'], prices['manual_only_price'], game_url])  # Append the data to scraped_data list

    except Exception as e:
        logging.error("Error scraping data from %s: %s", game_url, e)
        scraped_data.append([i, 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', game_url])  # Append 'N/A' for unsuccessful scraping

    # Add a random delay between 0.049 and 0.12 seconds between requests
    delay = random.uniform(0.049, 0.12)
    time.sleep(delay)

    # Increment the record count
    record_count += 1

    # Add a 20-second pause every 100 records
    if record_count % 100 == 0:
        logging.info("Pausing for 20 seconds...")
        time.sleep(20)

    # Change user agent after every 10 minutes
    if record_count % (10 * 60 * 50) == 0:  # 10 minutes * 60 seconds * 50 records
        hdr['User-Agent'] = generate_user_agent()

# Write scraped data to CSV file
file_path = output_directory + 'PriceData.csv'
with open(file_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f, delimiter=',')
    writer.writerow(['Number', 'Used Price', 'Complete Price', 'New Price', 'Graded Price', 'Box Price', 'Manual Price', 'URL'])
    writer.writerows(scraped_data)
    logging.info("Scraped data written to CSV file: %s", file_path)
