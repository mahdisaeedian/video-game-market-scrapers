import pandas as pd
import requests
from bs4 import BeautifulSoup
import time
import random
import json
from urllib.parse import quote
import re
from datetime import datetime
import concurrent.futures
import threading

# Define console release dates
console_release_dates = {
    'PlayStation 5': datetime.strptime('2020-11-12', '%Y-%m-%d').date(),
    'Xbox Series': datetime.strptime('2020-11-10', '%Y-%m-%d').date(),
    'Nintendo Switch': datetime.strptime('2017-03-03', '%Y-%m-%d').date(),
    'PlayStation 4': datetime.strptime('2013-11-15', '%Y-%m-%d').date(),
    'Xbox One': datetime.strptime('2013-11-22', '%Y-%m-%d').date(),
    'Nintendo WiiU': datetime.strptime('2012-11-18', '%Y-%m-%d').date(),
    'PlayStation Vita': datetime.strptime('2011-12-17', '%Y-%m-%d').date(),
    'Nintendo 3DS': datetime.strptime('2011-02-26', '%Y-%m-%d').date(),
    'Nintendo Wii': datetime.strptime('2006-11-19', '%Y-%m-%d').date(),
    'PlayStation 3': datetime.strptime('2006-11-17', '%Y-%m-%d').date(),
    'Xbox 360': datetime.strptime('2005-11-22', '%Y-%m-%d').date(),
    'PSP': datetime.strptime('2004-12-12', '%Y-%m-%d').date(),
    'Nintendo DS': datetime.strptime('2004-11-21', '%Y-%m-%d').date()
}

# List of diverse user agents to rotate through
user_agents = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.2 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:97.0) Gecko/20100101 Firefox/97.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 15_3_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.3 Mobile/15E148 Safari/604.1',
    'Mozilla/5.0 (iPad; CPU OS 15_3_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.3 Mobile/15E148 Safari/604.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/98.0.1108.55 Safari/537.36'
]

# Thread-local storage for user agent rotation
thread_local = threading.local()

# Lock for synchronizing access to shared resources
print_lock = threading.Lock()
corrections_lock = threading.Lock()


def get_session():
    """Get a thread-local session with a randomly selected user agent"""
    if not hasattr(thread_local, "session"):
        thread_local.session = requests.Session()
        thread_local.user_agent = random.choice(user_agents)
        thread_local.session.headers.update({'User-Agent': thread_local.user_agent})
    return thread_local.session


def search_release_date(game_title, console):
    """
    Search for the correct release date of a game on a specific console

    Args:
        game_title: Title of the game
        console: Name of the console

    Returns:
        tuple: (release_date, source_url, confidence_score)
    """
    # Get thread-local session with a user agent
    session = get_session()

    # Format the search query
    search_query = f"{game_title} release date {console}"
    encoded_query = quote(search_query)

    try:
        # Make request to search engine
        response = session.get(f"https://www.google.com/search?q={encoded_query}", timeout=10)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Try to find a direct answer in Google's featured snippet
            date_div = soup.find('div', class_='hgKElc')
            if date_div:
                date_text = date_div.get_text()
                # Extract date using regex
                date_pattern = r'(\d{1,2}\s+\w+\s+\d{4}|\w+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})'
                date_match = re.search(date_pattern, date_text)
                if date_match:
                    return parse_date(date_match.group(1)), response.url, 0.9

            # If no featured snippet, try to extract from common gaming sites in the results
            gaming_sites = ['metacritic.com', 'ign.com', 'gamespot.com', 'mobygames.com', 'giantbomb.com']
            for link in soup.find_all('a'):
                href = link.get('href', '')
                # Extract actual URL from Google's redirect URL
                if href.startswith('/url?'):
                    url_match = re.search(r'url\?q=([^&]+)', href)
                    if url_match:
                        href = url_match.group(1)

                # Look for reliable gaming websites in search results
                if any(site in href for site in gaming_sites):
                    # Visit the page to extract the date
                    try:
                        page_response = session.get(href, timeout=10)
                        if page_response.status_code == 200:
                            page_soup = BeautifulSoup(page_response.text, 'html.parser')
                            # Different sites have different HTML structures - this is simplified
                            # You would need specific parsing logic for each site
                            release_info = page_soup.find(text=re.compile(r'Release Date|Released|Release'))
                            if release_info:
                                parent = release_info.parent
                                # Try to find nearby date
                                date_text = parent.get_text()
                                date_pattern = r'(\d{1,2}\s+\w+\s+\d{4}|\w+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})'
                                date_match = re.search(date_pattern, date_text)
                                if date_match:
                                    return parse_date(date_match.group(1)), href, 0.7
                    except Exception as e:
                        continue

        # If we haven't returned yet, try a more generic API approach
        # Note: This is a placeholder. You would need to replace with a real API key and endpoint
        try:
            api_url = f"https://api.rawg.io/api/games?search={quote(game_title)}&platforms={get_platform_id(console)}"
            api_response = session.get(api_url, timeout=10)
            if api_response.status_code == 200:
                data = json.loads(api_response.text)
                if data.get('results') and len(data['results']) > 0:
                    release_date = data['results'][0].get('released')
                    if release_date:
                        return parse_date(release_date), "RAWG API", 0.6
        except:
            pass

        return None, None, 0

    except Exception as e:
        with print_lock:
            print(f"Error searching for {game_title} on {console}: {str(e)}")
        return None, None, 0


def parse_date(date_string):
    """Parse date from various formats to YYYY-MM-DD"""
    formats = [
        '%d %B %Y',
        '%B %d, %Y',
        '%B %d %Y',
        '%Y-%m-%d',
        '%d/%m/%Y',
        '%m/%d/%Y'
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_string, fmt).strftime('%Y-%m-%d')
        except:
            continue

    return None


def get_platform_id(console):
    """Map console names to platform IDs for API use"""
    platform_map = {
        'PlayStation 5': '187',
        'Xbox Series': '186',
        'Nintendo Switch': '7',
        'PlayStation 4': '18',
        'Xbox One': '1',
        'PlayStation 3': '16',
        'Xbox 360': '14',
        'PSP': '17',
        'Nintendo DS': '8',
        'Nintendo 3DS': '8',
        'Nintendo Wii': '11',
        'Nintendo WiiU': '10'
    }
    return platform_map.get(console, '')


def process_game(args):
    """Process a single game - used by the thread pool"""
    index, row, title_column, console, date_column, flag_column = args

    game_title = row[title_column]
    current_date = row[date_column]

    with print_lock:
        print(f"  Checking: {game_title} on {console}")

    # Search for correct date
    correct_date, source, confidence = search_release_date(game_title, console)

    result = None
    if correct_date:
        result = {
            'index': index,
            'game': game_title,
            'console': console,
            'original_date': str(current_date),
            'corrected_date': correct_date,
            'source': source,
            'confidence': confidence,
            'date_column': date_column,
            'flag_column': flag_column
        }

    # Small random delay to prevent overwhelming the server
    time.sleep(random.uniform(0.5, 1.5))

    return result


def main():
    try:
        # Load your validated dataset
        df = pd.read_csv('data/validated_game_dataset.csv', low_memory=False)

        # Create a dictionary to store corrections
        corrections = {}

        # Get the game title column name
        potential_title_columns = ['Game Title', 'Title', 'Name', 'Game Name']
        title_column = None
        for col in potential_title_columns:
            if col in df.columns:
                title_column = col
                break

        if not title_column:
            print("Could not find a column with game titles. Please specify the column name.")
            return

        # Prepare all tasks for parallel processing
        all_tasks = []

        # Process consoles one by one but prepare tasks for parallel execution
        for console in console_release_dates.keys():
            flag_column = f"{console} Date Flag"
            date_column = f"{console} Release Date"

            if flag_column in df.columns and date_column in df.columns:
                # Get all games with invalid dates for this console
                invalid_games = df[(df[flag_column] == 1) | (df[flag_column] == 2)]

                if len(invalid_games) > 0:
                    print(f"Found {len(invalid_games)} games with invalid dates for {console}")

                    # Initialize correction tracking for this console
                    corrections[console] = []

                    # Add tasks to the list
                    for index, row in invalid_games.iterrows():
                        all_tasks.append((index, row, title_column, console, date_column, flag_column))

        print(f"Total {len(all_tasks)} games to process")

        # Use thread pool to execute tasks in parallel
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=7) as executor:
            # Submit all tasks and collect futures
            futures = [executor.submit(process_game, task) for task in all_tasks]

            # Process results as they complete
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                if result:
                    results.append(result)

                    # Update the dataframe with the result
                    df.at[result['index'], result['date_column']] = result['corrected_date']
                    df.at[result['index'], result['flag_column']] = 0  # Mark as corrected

                    # Add to corrections dictionary
                    with corrections_lock:
                        console = result['console']
                        corrections[console].append({
                            'game': result['game'],
                            'original_date': result['original_date'],
                            'corrected_date': result['corrected_date'],
                            'source': result['source'],
                            'confidence': result['confidence']
                        })

        # Save corrections to a JSON file for reference
        with open('date_corrections.json', 'w') as f:
            json.dump(corrections, f, indent=2)

        # Save the updated dataset
        df.to_csv('output/corrected_game_dataset.csv', index=False)

        print(f"\nCorrection process completed. Fixed {len(results)} games.")
        print("Results saved to 'corrected_game_dataset.csv'")
        print("Details of corrections saved to 'date_corrections.json'")

    except Exception as e:
        print(f"Error in main function: {str(e)}")


if __name__ == "__main__":
    main()