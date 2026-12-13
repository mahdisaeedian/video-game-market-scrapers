import pandas as pd
import requests
import time
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from bs4 import BeautifulSoup
import random
import os
import sys
from functools import lru_cache
import re

# Set up detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
    handlers=[
        logging.FileHandler('game_analyzer.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class GameAnalyzer:
    def __init__(self):
        self.session = requests.Session()
        self.search_cache = {}  # Cache for search results
        # Rotate user agents to avoid blocking
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_14_6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36'
        ]

        # Keywords for classification
        self.online_keywords = [
            'online', 'online-only', 'internet required', 'always online',
            'dedicated server', 'server-based', 'persistent world', 'shared world',
            'mmo', 'mmorpg', 'mmofps', 'mmorts', 'massively multiplayer',
            'battle royale', 'competitive online', 'ranked matches', 'ladder system',
            'esports', 'tournament mode', 'live service', 'games as a service', 'gaas',
            'seasonal content', 'battle pass', 'daily challenges', 'weekly events',
            'live events', 'real-time updates', 'cloud gaming', 'cloud-based',
            'streaming game', 'web-based', 'browser-based', 'cross-platform online',
            'online authentication', 'login required', 'account required',
            'cloud save', 'cross-progression', 'live ops', 'server maintenance'
        ]

        self.multiplayer_keywords = [
            'multiplayer', 'co-op', 'coop', 'cooperative', 'versus', 'pvp',
            'team-based', 'team play', 'split-screen', 'split screen', 'local multiplayer',
            'local co-op', 'couch co-op', 'shared screen', 'hotseat',
            'online multiplayer', 'online co-op', 'online versus', 'network multiplayer',
            'cross-platform', 'crossplay', 'competitive', 'ranked', 'tournament',
            'esports', 'mmo', 'mmorpg', 'mmofps', 'mmorts', 'massively multiplayer',
            'battle royale', 'survival multiplayer', 'guild system', 'clan system',
            'raid', 'dungeon', 'party system', 'matchmaking', 'lobbies',
            'dedicated servers', 'peer-to-peer', 'skill-based matchmaking',
            'custom games', 'private matches', 'server browser',
            'asynchronous multiplayer', 'play-by-mail', 'social features',
            'voice chat', 'text chat', 'friends', 'invite friends', 'join friends'
        ]

        self.single_player_keywords = [
            'single player', 'single-player', 'solo', 'solo adventure',
            'single-player campaign', 'solo campaign', 'story-driven',
            'narrative-driven', 'single-player mode', 'no multiplayer',
            'offline mode'
        ]

        # Columns to check for rule-based classification
        self.rule_columns = [
            'Genre', 'Business Model', 'Multiplayer Options', 'Number of Offline Players',
            'Number of Online Players', 'Number of Players Supported', 'Perspective',
            'Visual', 'Gameplay', 'Interface', 'Setting', 'Narrative', 'Misc'
        ]

    @lru_cache(maxsize=1000)
    def search_wikipedia(self, game_title):
        """Search Wikipedia for game information with retry logic"""
        for attempt in range(3):
            try:
                self.session.headers.update({
                    'User-Agent': random.choice(self.user_agents)
                })
                logger.debug(f"Attempt {attempt + 1} - Using User-Agent for Wikipedia: {self.session.headers['User-Agent']}")

                search_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(game_title)}"
                logger.debug(f"Attempting Wikipedia REST API: {search_url}")

                # Add random delay to avoid being blocked
                time.sleep(random.uniform(0.5, 2))

                response = self.session.get(search_url, timeout=10)
                logger.debug(f"Wikipedia REST API response status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    extract = data.get('extract', '')
                    if extract:
                        logger.debug(f"Wikipedia REST API success: {len(extract)} characters extracted")
                        return extract
                    else:
                        logger.debug("No extract found in REST API response")
                else:
                    logger.warning(f"Wikipedia REST API failed: Status {response.status_code}")

                # Try fallback opensearch
                search_url = f"https://en.wikipedia.org/w/api.php?action=opensearch&search={quote(game_title)}&limit=1&format=json"
                logger.debug(f"Attempting Wikipedia opensearch: {search_url}")
                time.sleep(random.uniform(0.5, 2))
                response = self.session.get(search_url, timeout=10)
                logger.debug(f"Wikipedia opensearch response status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    if len(data) > 2 and len(data[2]) > 0 and data[2][0]:
                        logger.debug(f"Wikipedia opensearch success: {len(data[2][0])} characters extracted")
                        return data[2][0]
                    else:
                        logger.debug("No valid data in opensearch response")
                else:
                    logger.warning(f"Wikipedia opensearch failed: Status {response.status_code}")

            except requests.exceptions.RequestException as e:
                logger.warning(f"Network error in Wikipedia search for '{game_title}', attempt {attempt + 1}: {str(e)}")
                time.sleep(random.uniform(1, 3))
            except Exception as e:
                logger.error(f"Unexpected error in Wikipedia search for '{game_title}', attempt {attempt + 1}: {str(e)}")
                time.sleep(random.uniform(1, 3))

        logger.error(f"Failed to retrieve Wikipedia results for '{game_title}' after 3 attempts")
        return None

    def analyze_with_simple_rules(self, row):
        """Analyze game using simple rules based on specified columns"""
        logger.debug(f"Starting rule-based analysis for row: {row.get('Game Title', 'Unknown')}")
        # Track keywords and their corresponding columns
        online_matches = {}
        multiplayer_matches = {}
        single_player_matches = {}

        # Check each column individually for keywords
        for col in self.rule_columns:
            if col in row and pd.notna(row[col]):
                col_text = str(row[col]).lower()
                logger.debug(f"Processing column '{col}': {col_text}")
                # Normalize text: replace multiple spaces, handle punctuation
                col_text = re.sub(r'\s+', ' ', col_text).strip()
                # Check online keywords
                for keyword in self.online_keywords:
                    if re.search(r'\b' + re.escape(keyword) + r'\b', col_text):
                        online_matches.setdefault(keyword, []).append(col)
                        logger.debug(f"Found online keyword '{keyword}' in column '{col}'")
                # Check multiplayer keywords
                for keyword in self.multiplayer_keywords:
                    if re.search(r'\b' + re.escape(keyword) + r'\b', col_text):
                        multiplayer_matches.setdefault(keyword, []).append(col)
                        logger.debug(f"Found multiplayer keyword '{keyword}' in column '{col}'")
                # Check single-player keywords
                for keyword in self.single_player_keywords:
                    if re.search(r'\b' + re.escape(keyword) + r'\b', col_text):
                        single_player_matches.setdefault(keyword, []).append(col)
                        logger.debug(f"Found single-player keyword '{keyword}' in column '{col}'")

        # Log detected keywords
        logger.debug(f"Online matches: {online_matches}")
        logger.debug(f"Multiplayer matches: {multiplayer_matches}")
        logger.debug(f"Single-player matches: {single_player_matches}")

        # Determine online and multiplayer status
        is_online = 1 if online_matches else 0
        is_multiplayer = 1 if multiplayer_matches else 0

        # If single-player keywords are present and no multiplayer keywords, override multiplayer status
        if single_player_matches and not multiplayer_matches:
            is_multiplayer = 0
            logger.debug("Single-player keywords found with no multiplayer keywords, setting is_multiplayer to 0")

        # Determine categories
        categories = []
        if is_multiplayer and is_online:
            categories.append('MPON')
        elif is_multiplayer:
            categories.append('MPOF')
        elif is_online:
            categories.append('SPON')
        elif single_player_matches:
            categories.append('SPOF')

        categories_str = ','.join(categories) if categories else 'NORESULT'
        logger.debug(f"Determined categories: {categories_str}")

        # Generate explanation
        explanation_parts = []
        if online_matches:
            for keyword, columns in online_matches.items():
                explanation_parts.append(f"Online: Detected '{keyword}' in {columns}")
        if multiplayer_matches:
            for keyword, columns in multiplayer_matches.items():
                explanation_parts.append(f"Multiplayer: Detected '{keyword}' in {columns}")
        if single_player_matches and not multiplayer_matches:
            for keyword, columns in single_player_matches.items():
                explanation_parts.append(f"Single-player: Detected '{keyword}' in {columns}, no multiplayer indicators")
        explanation = "; ".join(explanation_parts) if explanation_parts else f"No relevant keywords detected in columns {[col for col in self.rule_columns if col in row and pd.notna(row[col])]}"
        logger.debug(f"Generated explanation: {explanation}")

        return is_online, is_multiplayer, explanation, categories_str

    def extract_game_info_from_text(self, text, game_title):
        """Extract online/multiplayer information from text and determine categories"""
        if not text:
            return None, None, 'NORESULT'

        text_lower = text.lower()

        # Initialize flags
        is_online = 0
        is_multiplayer = 0
        single_player_score = 0

        # Keyword-based analysis
        online_score = 0
        multiplayer_score = 0
        for keyword in self.online_keywords:
            if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
                online_score += text_lower.count(keyword) * (3 if keyword == text_lower else 1)
        for keyword in self.multiplayer_keywords:
            if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
                multiplayer_score += text_lower.count(keyword) * (3 if keyword == text_lower else 1)
        for keyword in self.single_player_keywords:
            if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
                single_player_score += text_lower.count(keyword) * (3 if keyword == text_lower else 1)

        is_multiplayer = 1 if multiplayer_score > single_player_score else (0 if single_player_score > multiplayer_score else 1 if multiplayer_score > 0 else 0)
        is_online = 1 if online_score > 0 else 0

        # Determine categories
        categories = []
        if is_multiplayer and is_online:
            categories.append('MPON')
        elif is_multiplayer:
            categories.append('MPOF')
        elif is_online:
            categories.append('SPON')
        elif single_player_score > 0:
            categories.append('SPOF')

        categories_str = ','.join(categories) if categories else 'NORESULT'

        return is_online, is_multiplayer, categories_str

    def analyze_game(self, game_title, release_year=None, row=None):
        """Analyze a single game for online/multiplayer status"""
        logger.debug(f"=== Analyzing game: {game_title} ===")

        try:
            # First try simple rule-based analysis
            logger.debug("Starting rule-based analysis...")
            rule_online, rule_multiplayer, rule_explanation, rule_categories = self.analyze_with_simple_rules(row)
            logger.debug(f"Rule-based results: Online={rule_online}, Multiplayer={rule_multiplayer}, Categories={rule_categories}, Explanation={rule_explanation}")

            # Initialize source-specific categories
            wiki_categories = 'NORESULT'
            wiki_explanation = "No Wikipedia result found"

            # Try to get more information from Wikipedia
            logger.debug("Searching Wikipedia...")
            wiki_result = self.search_wikipedia(game_title)
            if wiki_result:
                wiki_url = f"https://en.wikipedia.org/wiki/{quote(game_title)}"
                wiki_explanation = f"Wikipedia: {wiki_url}"
                logger.debug(f"Wikipedia result length: {len(wiki_result)} characters")
                wiki_online, wiki_multiplayer, wiki_categories = self.extract_game_info_from_text(wiki_result, game_title)
                logger.debug(f"Wikipedia results: Online={wiki_online}, Multiplayer={wiki_multiplayer}, Categories={wiki_categories}")
            else:
                logger.debug("No Wikipedia result found")
                wiki_result = ""

            # Combine rule-based and Wikipedia results
            final_online = rule_online
            final_multiplayer = rule_multiplayer
            final_explanation = rule_explanation

            # Determine reference source
            reference = 'non'
            if wiki_online is not None or wiki_multiplayer is not None:
                if wiki_online > rule_online or wiki_multiplayer > rule_multiplayer:
                    reference = 'wiki'
                    final_online = max(rule_online, wiki_online)
                    final_multiplayer = max(rule_multiplayer, wiki_multiplayer)
                    final_explanation += f"; {wiki_explanation}" if rule_explanation else wiki_explanation
                    logger.debug(f"Wikipedia overrides: Online={final_online}, Multiplayer={final_multiplayer}")
                elif rule_online > 0 or rule_multiplayer > 0:
                    reference = 'selfrule'
                    logger.debug("Rule-based analysis provides results")
                else:
                    reference = 'wiki'
                    final_explanation += f"; {wiki_explanation}" if rule_explanation else wiki_explanation
                    logger.debug("Wikipedia provides results, no rule-based results")
            elif rule_online > 0 or rule_multiplayer > 0:
                reference = 'selfrule'
                logger.debug("Rule-based analysis provides results, no Wikipedia results")
            else:
                logger.debug("No results from either source")

            # Determine final categories based on combined results
            final_categories = []
            if final_multiplayer and final_online:
                final_categories.append('MPON')
            elif final_multiplayer:
                final_categories.append('MPOF')
            elif final_online:
                final_categories.append('SPON')
            elif rule_explanation.startswith('Single-player') or 'SPOF' in rule_categories or (wiki_result and single_player_score > 0):
                final_categories.append('SPOF')
            final_categories_str = ','.join(final_categories) if final_categories else 'NORESULT'

            result = {
                'game_title': game_title,
                'online': final_online,
                'multiplayer': final_multiplayer,
                'reference': reference,
                'explanation': final_explanation,
                'wikipedia': wiki_categories,
                'selfrule': rule_categories
            }

            logger.debug(f"Final result for '{game_title}': {result}")
            return result

        except Exception as e:
            logger.error(f"Error in analyze_game for '{game_title}': {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {
                'game_title': game_title,
                'online': 0,
                'multiplayer': 0,
                'reference': 'non',
                'explanation': f"Error during analysis: {str(e)}",
                'wikipedia': 'NORESULT',
                'selfrule': 'NORESULT'
            }

    def process_dataset(self, csv_path, max_rows=1000, output_path=None):
        """Process the entire dataset using multiple threads"""
        logger.info(f"=== Starting dataset processing ===")
        logger.info(f"CSV Path: {csv_path}")
        logger.info(f"Max rows: {max_rows}")
        logger.info(f"Output path: {output_path}")

        try:
            # Check if file exists
            if not os.path.exists(csv_path):
                logger.error(f"CSV file does not exist: {csv_path}")
                return None

            logger.info(f"CSV file exists. File size: {os.path.getsize(csv_path)} bytes")

            # Load the dataset
            logger.info("Loading CSV file...")
            df = pd.read_csv(csv_path)
            logger.info(f"Dataset loaded successfully with {len(df)} rows and {len(df.columns)} columns")

            # Check if required columns exist
            required_columns = ['Game Title', 'Initial Release Date'] + self.rule_columns
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                logger.error(f"Missing required columns: {missing_columns}")
                logger.info("Available columns: " + ", ".join(df.columns))
                return None

            logger.info("Required columns found successfully")

            # Get the first three columns from the input CSV
            original_columns = df.columns[:3].tolist()
            logger.info(f"Preserving original columns: {original_columns}")

            # Limit to max_rows and remove null values
            df = df.dropna(subset=['Game Title', 'Initial Release Date']).head(max_rows)
            logger.info(f"Processing {len(df)} rows...")

            # Extract year from Initial Release Date
            df['Year'] = df['Initial Release Date'].apply(lambda x: x.split('/')[-1] if isinstance(x, str) else None)
            df = df.dropna(subset=['Year'])

            results = []

            def analyze_wrapper(row):
                return self.analyze_game(row['Game Title'], row['Year'], row)

            # Process in batches of 1000 with user agent rotation
            for i in range(0, len(df), 1000):
                batch_df = df.iloc[i:i+1000]
                logger.info(f"Processing batch {i//1000 + 1} ({i} to {min(i+1000, len(df))})")

                # Rotate user agent pool
                self.session.headers.update({
                    'User-Agent': random.choice(self.user_agents)
                })
                logger.info(f"Rotated user agent to: {self.session.headers['User-Agent']}")

                with ThreadPoolExecutor(max_workers=16) as executor:
                    futures = {executor.submit(analyze_wrapper, row): row for _, row in batch_df.iterrows()}
                    for future in as_completed(futures):
                        try:
                            result = future.result()
                            # Include original columns for this row
                            row_data = futures[future][original_columns].to_dict()
                            row_data.update({
                                'online': result['online'],
                                'multiplayer': result['multiplayer'],
                                'reference': result['reference'],
                                'explanation': result['explanation'],
                                'wikipedia': result['wikipedia'],
                                'selfrule': result['selfrule']
                            })
                            results.append(row_data)
                        except Exception as e:
                            logger.error(f"Threaded error: {str(e)}")
                            row_data = futures[future][original_columns].to_dict()
                            row_data.update({
                                'online': 0,
                                'multiplayer': 0,
                                'reference': 'non',
                                'explanation': f"Error during analysis: {str(e)}",
                                'wikipedia': 'NORESULT',
                                'selfrule': 'NORESULT'
                            })
                            results.append(row_data)

                # Save intermediate results in larger batches
                if i % 5000 == 0 or i + len(batch_df) >= len(df):
                    try:
                        temp_df = pd.DataFrame(results)
                        temp_file = f"temp_results_{i+len(batch_df)}.csv"
                        temp_df.to_csv(temp_file, index=False)
                        logger.info(f"Saved intermediate results to {temp_file}")
                    except Exception as e:
                        logger.error(f"Failed to save intermediate results: {str(e)}")

            # Create final dataset
            if not results:
                logger.error("No results generated!")
                return None

            logger.info("Creating final dataset...")
            results_df = pd.DataFrame(results)

            # Reorder columns to include original columns first
            final_columns = original_columns + ['online', 'multiplayer', 'reference', 'explanation', 'wikipedia', 'selfrule']
            final_df = results_df[final_columns]
            final_df.columns = original_columns + ['Online', 'Multiplayer', 'Reference', 'Explanation', 'Wikipedia', 'SelfRule']

            # Save results
            if output_path is None:
                output_path = csv_path.replace('.csv', '_analyzed.csv')

            logger.info(f"Saving results to: {output_path}")
            try:
                final_df.to_csv(output_path, index=False)
                logger.info(f"Results saved successfully to {output_path}")

                # Verify the file was created
                if os.path.exists(output_path):
                    file_size = os.path.getsize(output_path)
                    logger.info(f"Output file created successfully. Size: {file_size} bytes")
                else:
                    logger.error("Output file was not created!")

            except Exception as e:
                logger.error(f"Failed to save results: {str(e)}")
                return None

            # Print summary
            total_games = len(final_df)
            online_games = final_df['Online'].sum()
            multiplayer_games = final_df['Multiplayer'].sum()

            logger.info(f"=== ANALYSIS SUMMARY ===")
            logger.info(f"Total games analyzed: {total_games}")
            logger.info(f"Online games: {online_games} ({online_games / total_games * 100:.1f}%)")
            logger.info(f"Multiplayer games: {multiplayer_games} ({multiplayer_games / total_games * 100:.1f}%)")

            print(f"\n=== ANALYSIS SUMMARY ===")
            print(f"Total games analyzed: {total_games}")
            print(f"Online games: {online_games} ({online_games / total_games * 100:.1f}%)")
            print(f"Multiplayer games: {multiplayer_games} ({multiplayer_games / total_games * 100:.1f}%)")
            print(f"\nFirst 10 results:")
            print(final_df.head(10).to_string(index=False))

            return final_df

        except Exception as e:
            logger.error(f"Critical error in process_dataset: {str(e)}")
            logger.error(f"Error type: {type(e).__name__}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None

def main():
    logger.info("=== GAME ANALYZER STARTED ===")

    # Initialize analyzer
    try:
        logger.info("Initializing GameAnalyzer...")
        analyzer = GameAnalyzer()
        logger.info("GameAnalyzer initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize GameAnalyzer: {str(e)}")
        return

    # Set your dataset path
    dataset_path = "data/Final_All_Games_31-march-2025.csv"
    logger.info(f"Dataset path: {dataset_path}")

    # Process first 99 rows for initial testing
    max_rows = 99
    logger.info(f"Max rows to process: {max_rows}")

    # Set output path
    output_path = "output/Games_Analysis_Results.csv"
    logger.info(f"Output path: {output_path}")

    print(f"Starting analysis of {max_rows} games...")
    print("This may take a while due to web scraping delays...")
    print("Check 'game_analyzer.log' for detailed progress...")

    # Process the dataset
    try:
        logger.info("Starting dataset processing...")
        results = analyzer.process_dataset(
            csv_path=dataset_path,
            max_rows=max_rows,
            output_path=output_path
        )

        if results is not None:
            logger.info("Analysis completed successfully!")
            print(f"\nAnalysis complete! Results saved to: {output_path}")
            print(f"Check 'game_analyzer.log' for detailed logs")
        else:
            logger.error("Analysis failed - no results returned")
            print("Analysis failed. Please check the logs for errors.")
            print("Check 'game_analyzer.log' for detailed error information")

    except Exception as e:
        logger.error(f"Critical error in main: {str(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        print(f"Critical error occurred: {str(e)}")
        print("Check 'game_analyzer.log' for detailed error information")

if __name__ == "__main__":
    main()