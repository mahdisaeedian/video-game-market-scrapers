import pandas as pd
import logging
import time
import os

#Game Title
#Genre
#Number of Offline Players
#Multiplayer Options

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('extract_numbers_empty_Game Title.log'),  # Log to file
        logging.StreamHandler()  # Also print to console
    ]
)
logger = logging.getLogger(__name__)

def extract_numbers_empty_A():
    start_time = time.time()
    logger.info("Starting script to extract numbers where column 'Game Title' is empty or N/A")

    # File paths
    input_file = "output/cleaned_output.csv"  # Replace with your input file path
    output_file = "output/empty_Game Title.csv"  # Replace with your output file path

    # Check if input file exists
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    logger.info(f"Reading CSV file: {input_file}")

    try:
        # Read only the relevant columns to save memory
        df = pd.read_csv(input_file, usecols=["Number", "Game Title"], dtype={"Number": "Int64", "Game Title": str})
        logger.info(f"Read {len(df)} rows from CSV")
    except KeyError as e:
        logger.error(f"Column not found in CSV: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Error reading CSV: {str(e)}")
        raise

    # Identify rows where column 'A' is empty, NaN, or 'N/A'
    try:
        empty_A_mask = (df["Game Title"].isna()) | (df["Game Title"].str.strip().str.lower() == "n/a") | (df["Game Title"].str.strip() == "")
        numbers_empty_A = df.loc[empty_A_mask, "Number"].dropna().astype(int).tolist()
        logger.info(f"Found {len(numbers_empty_A)} numbers where column 'Game Title' is empty or N/A")
    except Exception as e:
        logger.error(f"Error processing column 'A': {str(e)}")
        raise

    # Create DataFrame for output
    result_df = pd.DataFrame({"Number": numbers_empty_A})
    logger.info("Created result DataFrame")

    # Save to CSV
    try:
        result_df.to_csv(output_file, index=False)
        logger.info(f"Results saved to {output_file}")
    except Exception as e:
        logger.error(f"Error saving CSV: {str(e)}")
        raise

    execution_time = time.time() - start_time
    logger.info(f"Script completed in {execution_time:.2f} seconds")

if __name__ == "__main__":
    try:
        extract_numbers_empty_A()
    except Exception as e:
        logger.error(f"Script failed: {str(e)}")
        raise