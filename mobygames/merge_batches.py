import pandas as pd
import glob
import os

# Directory containing the CSV files
directory = "data"

# Pattern to match files like game_data_XXXXXX-YYYYYY.csv
file_pattern = os.path.join(directory, "missing_game_data_*.csv")

# Get list of all matching CSV files
csv_files = glob.glob(file_pattern)

# Check if files were found
if not csv_files:
    print("No CSV files found in the specified directory.")
    exit()

# Initialize an empty list to store DataFrames
dfs = []

# Read each CSV file and append to the list
for file in csv_files:
    df = pd.read_csv(file)
    dfs.append(df)
    print(f"Processed {file}")

# Merge all DataFrames into one
merged_df = pd.concat(dfs, ignore_index=True)

# Save the merged DataFrame to a new CSV file
output_file = os.path.join(directory, "merged_game_data_4.csv")
merged_df.to_csv(output_file, index=False)
print(f"Merged file saved as {output_file}")