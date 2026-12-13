import ssl
import urllib.request
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import csv
import re
import logging
from itertools import cycle
import concurrent.futures  # <-- NEW: For thread-based concurrency
import threading  # For thread-safe global state

# --- Configuration and Setup ---

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Specify the directory where you want to save the CSV files
output_directory = "output"

# --- Concurrency Settings ---
# You can adjust this. Start with 10-20. Too high can lead to connection errors/server overload.
MAX_WORKERS = 10

# --- Bot Prevention Assets (User Agent Rotation) ---
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
    "Mozilla/5.0 (Windows NT 6.1; WOW64; rv:54.0) Gecko/20100101 Firefox/54.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.101 Mobile Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:88.0) Gecko/20100101 Firefox/88.0"
]

# Use cycle to endlessly iterate through the user agent list
agent_pool = cycle(USER_AGENTS)
current_user_agent_state = [next(agent_pool)]  # Mutable list for thread-safe state

# --- Scraping Control Parameters ---
START_NUMBER = 150000
END_NUMBER = 179000

# --- Batch Configuration ---
BATCH_SIZE = 500
AGENT_ROTATION_INTERVAL = 500

# --- Global State Management (Thread-Safe) ---
# Lock for safely updating shared resources (like the batch list)
data_lock = threading.Lock()
# List to hold results from all threads
scraped_data_batch = []
# Counter to track the number of records processed for rate limiting/rotation checks
global_record_counter = 0

# --- Data Handling Functions ---

# Read the CSV file and filter
csv_file_path = "data/cleaned_output.csv"
df = pd.read_csv(csv_file_path)
df_to_process = df.iloc[START_NUMBER - 1:END_NUMBER]


def write_header(writer):
    writer.writerow(['Number', 'Product Title', 'Description', 'Genres', 'Developer', 'Publisher', 'Platforms',
                     'Initial Release Date', 'URL'])


def save_batch(data_to_save, start_index, end_index):
    if not data_to_save:
        return

    file_name = f"meta_{start_index}-{end_index}.csv"
    file_path = output_directory + file_name

    try:
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, delimiter=',')
            write_header(writer)
            writer.writerows(data_to_save)
            logging.info("Batch data written to CSV file: %s", file_path)
    except Exception as e:
        logging.error("Error writing batch to CSV file %s: %s", file_path, e)


# --- Core Scraping Function (executed by each thread) ---
def scrape_game_details(global_i, game_title_raw):
    global global_record_counter

    # Check for invalid titles
    if pd.isna(game_title_raw) or game_title_raw in [None, '']:
        logging.warning("Skipping record %d: Title is missing or NaN.", global_i)
        return [global_i, '', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A']

    game_title = game_title_raw
    game_url = f"https://www.metacritic.com/game/{game_title}/details/"

    # Anti-Bot Rate Limiting and Rotation Checks must be outside the thread loop
    # or carefully managed to avoid race conditions. Here, we rotate before the request.
    with data_lock:
        current_user_agent = current_user_agent_state[0]
        # Check for agent rotation (based on the counter before increment)
        if global_record_counter > 0 and global_record_counter % AGENT_ROTATION_INTERVAL == 0:
            current_user_agent_state[0] = next(agent_pool)
            current_user_agent = current_user_agent_state[0]
            logging.info("User-Agent rotated to: %s (record %d)", current_user_agent[:50] + '...',
                         global_record_counter)

        # Check for long pause (we pause the *main thread* later)
        if global_record_counter % 50 == 0:
            logging.info("Main thread will pause soon...")

        # Increment global counter (safely)
        global_record_counter += 1

    logging.info("Scraping record %d: %s", global_i, game_title)

    # 2. Add short, per-request delay (jitter)
    time.sleep(random.uniform(0.2, 0.8))

    hdr = {'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
           'User-Agent': current_user_agent}

    ssl._create_default_https_context = ssl._create_unverified_context

    try:
        page = urllib.request.Request(game_url, headers=hdr)
        # 3. Increase timeout slightly for concurrent connections
        content = urllib.request.urlopen(page, timeout=20).read()
        content_decode = content.decode('utf-8')

        soup = BeautifulSoup(content_decode, 'html.parser')

        # --- Data Extraction ---
        title_match = re.search(r'<title>(.*?) details - Metacritic</title>', content_decode, re.IGNORECASE)

        if title_match:
            game_title_clean = title_match.group(1).strip()

            # Find the description
            description_tag = soup.find('div', class_='c-pageProductDetails_description g-outer-spacing-bottom-xlarge')
            description = 'N/A'
            if description_tag:
                full_text = description_tag.get_text(separator=' ', strip=True)
                description_parts = full_text.split('Description:', 1)
                description = description_parts[1].strip() if len(description_parts) > 1 else full_text.strip()

            # Find the genres
            genre_tags = soup.find_all('span', class_='c-globalButton_label')
            genres = [genre.text.strip() for genre in genre_tags if genre.text.strip() != 'Add My Rating']

            # Find other details (re-inserting the original logic for completeness)
            developer_tag = soup.find('span', class_='g-text-bold', text='Developer:')
            developer = developer_tag.find_next('ul',
                                                class_='g-outer-spacing-left-medium-fluid').li.text.strip() if developer_tag and developer_tag.find_next(
                'ul') else 'N/A'

            publisher_tag = soup.find('span', class_='g-text-bold', text='Publisher:')
            publisher = publisher_tag.find_next('span',
                                                class_='g-outer-spacing-left-medium-fluid').text.strip() if publisher_tag and publisher_tag.find_next(
                'span') else 'N/A'

            platforms_tag = soup.find('span', class_='g-text-bold', text='Platforms:')
            platforms = [platform.strip() for platform in platforms_tag.find_next('ul',
                                                                                  class_='g-outer-spacing-left-medium-fluid').stripped_strings] if platforms_tag and platforms_tag.find_next(
                'ul') else ['N/A']

            release_date_tag = soup.find('span', class_='g-text-bold', text='Initial Release Date:')
            release_date = release_date_tag.find_next('span',
                                                      class_='g-outer-spacing-left-medium-fluid').text.strip() if release_date_tag and release_date_tag.find_next(
                'span') else 'N/A'

            return [global_i, game_title_clean, description, ", ".join(genres), developer, publisher,
                    ", ".join(platforms), release_date, game_url]
        else:
            logging.error("Error: Title not found in HTML content for record %d", global_i)
            return [global_i, game_title_raw, 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', game_url]

    except Exception as e:
        logging.error("Error scraping data for record %d (%s): %s", global_i, game_title_raw, e)
        return [global_i, game_title_raw, 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', game_url]


# --- Main Execution Block (The new, fast loop) ---
logging.info("Starting concurrent scraping with %d threads...", MAX_WORKERS)

with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    # Prepare tasks: a list of (global_i, game_title) tuples
    futures = []

    # Map each record to the scraping function
    for i, (original_index, row) in enumerate(df_to_process.iterrows()):
        global_i = START_NUMBER + i
        game_title_raw = row['Actual Title']

        # Submit the scraping job to the thread pool
        future = executor.submit(scrape_game_details, global_i, game_title_raw)
        futures.append(future)

    # Process results as they complete
    current_batch_start = START_NUMBER
    for future in concurrent.futures.as_completed(futures):
        try:
            result = future.result()
        except Exception as exc:
            logging.error('A thread generated an exception: %s', exc)
            continue

        # Add result to the current batch list (must be thread-safe)
        with data_lock:
            scraped_data_batch.append(result)
            current_record = result[0]  # The 'Number' column value

            # --- Long Pause Check ---
            # We pause the main thread to avoid deadlocking the thread pool
            if current_record % 50 == 0:
                pause_duration = random.uniform(40, 60)
                logging.info("Long pause initiated. Pausing for %.2f seconds...", pause_duration)
                time.sleep(pause_duration)

            # --- Batch Saving Logic (Every 500 records) ---
            if current_record % BATCH_SIZE == 0:
                batch_end = current_record
                batch_start = current_batch_start
                save_batch(scraped_data_batch, batch_start, batch_end)

                # Update shared state (safely)
                scraped_data_batch = []  # Clear the batch list for the next set
                current_batch_start = current_record + 1

# --- Final Save for Remaining Records ---
if scraped_data_batch:
    logging.info("Saving final remaining batch.")
    # Recalculate start/end for the final partial batch
    if futures:
        # Find the max global_i that was processed
        final_record_number = max(r[0] for r in scraped_data_batch if r[0] is not None)
    else:
        final_record_number = END_NUMBER

    batch_start = current_batch_start
    batch_end = final_record_number

    save_batch(scraped_data_batch, batch_start, batch_end)
    logging.info("Final batch saved.")

logging.info("Scraping finished. Total records processed: %d", global_record_counter)