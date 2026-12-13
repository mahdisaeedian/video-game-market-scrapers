import pandas as pd
import numpy as np
import logging
import time
import os

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('missing_repeated.log'),  # Log to file
        logging.StreamHandler()  # Also print to console
    ]
)
logger = logging.getLogger(__name__)

def find_missing_repeated():
    start_time = time.time()
    logger.info("Starting script execution")

    # File paths
    input_file = "output/cleaned_output.csv"  # Replace with your file path
    output_file = "output/missing_repeated_cleaned.xlsx"  # Replace with your output path

    # Check if input file exists
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    logger.info(f"Reading CSV file: {input_file}")

    try:
        # Read only the first column to save memory
        df = pd.read_csv(input_file, usecols=[0], dtype={0: 'Int64'})
        logger.info(f"Read {len(df)} rows from CSV")
    except Exception as e:
        logger.error(f"Error reading CSV: {str(e)}")
        raise

    # Get the first column
    first_column = df.iloc[:, 0]
    logger.info("Processing first column")

    # Convert to set for efficient comparison
    try:
        numbers = set(first_column.dropna().astype(int))
        logger.info(f"Found {len(numbers)} unique numbers")
    except Exception as e:
        logger.error(f"Error converting numbers to set: {str(e)}")
        raise

    # Define the expected range
    expected_range = set(range(1, 241178))  # 1 to 150,000 inclusive
    logger.info("Generated expected range")

    # Find missing numbers
    missing = sorted(expected_range - numbers)
    logger.info(f"Found {len(missing)} missing numbers")

    # Find repeated numbers efficiently
    value_counts = first_column.value_counts()
    repeated = sorted([num for num, count in value_counts.items() if count > 1])
    logger.info(f"Found {len(repeated)} repeated numbers")

    # Ensure both lists have the same length for the DataFrame
    max_length = max(len(missing), len(repeated))
    missing.extend([None] * (max_length - len(missing)))
    repeated.extend([None] * (max_length - len(repeated)))
    logger.info("Prepared lists for DataFrame")

    # Create DataFrame for output
    result_df = pd.DataFrame({"missing": missing, "repeated": repeated})
    logger.info("Created result DataFrame")

    # Save to Excel
    try:
        result_df.to_excel(output_file, index=False)
        logger.info(f"Results saved to {output_file}")
    except Exception as e:
        logger.error(f"Error saving Excel file: {str(e)}")
        raise

    execution_time = time.time() - start_time
    logger.info(f"Script completed in {execution_time:.2f} seconds")

if __name__ == "__main__":
    try:
        find_missing_repeated()
    except Exception as e:
        logger.error(f"Script failed: {str(e)}")
        raise