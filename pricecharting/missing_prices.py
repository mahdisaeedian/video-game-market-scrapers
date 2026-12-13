import requests
from bs4 import BeautifulSoup
import json
import pandas as pd
import time


def fetch_chart_data(url):
    try:
        # Fetch the HTML content
        print(f"Fetching HTML content from {url}...")
        response = requests.get(url)
        response.raise_for_status()  # Check if the request was successful
        print("HTML content fetched successfully.")

        soup = BeautifulSoup(response.content, 'html.parser')

        # Find the <script> tag containing the chart_data
        print("Looking for the script tag containing 'VGPC.chart_data'...")
        script_tag = soup.find('script', string=lambda text: text and 'VGPC.chart_data' in text)
        if not script_tag:
            raise ValueError("Could not find the chart_data script tag in the HTML")

        # Extract the chart_data JSON string
        print("Extracting chart_data from the script tag...")
        script_content = script_tag.string
        start_index = script_content.find('VGPC.chart_data = ') + len('VGPC.chart_data = ')
        end_index = script_content.find(';', start_index)
        chart_data_json = script_content[start_index:end_index].strip()

        # Load the JSON data
        print("Loading chart_data into JSON...")
        chart_data = json.loads(chart_data_json)
        return chart_data
    except Exception as e:
        print(f"Error fetching chart data: {e}")
        return None


def process_chart_data(chart_data):
    try:
        # Process the chart data without modifying the date column,
        # dividing only the price values by 100 to convert cents to dollars.
        print("Processing chart data...")
        for key in chart_data:
            chart_data[key] = [
                [time.strftime('%Y-%m-%d', time.gmtime(item[0] / 1000)), item[1] / 100]
                for item in chart_data[key]
            ]

        # Create DataFrames
        print("Creating DataFrames...")
        dfs = {key: pd.DataFrame(value, columns=['Date', key.capitalize()]) for key, value in chart_data.items()}

        # Merge all DataFrames on the Date column
        print("Merging DataFrames...")
        merged_df = dfs['boxonly']
        for key in dfs:
            if key != 'boxonly':
                merged_df = merged_df.merge(dfs[key], on='Date', how='outer')

        return merged_df
    except Exception as e:
        print(f"Error processing chart data: {e}")
        return None


def save_to_excel(df, file_path):
    try:
        print(f"Saving DataFrame to Excel file at {file_path}...")
        df.to_excel(file_path, index=False)
        print("Data saved to Excel successfully.")
    except Exception as e:
        print(f"Error saving to Excel: {e}")


# URL of the page containing the chart data
url = 'https://www.pricecharting.com/game/nintendo-ds/white-nintendo-ds-lite'

# Fetch, process, and save the chart data
chart_data = fetch_chart_data(url)
if chart_data:
    processed_data = process_chart_data(chart_data)
    if processed_data is not None:
        file_path = "data/white-nintendo-ds-lite.xlsx"
        save_to_excel(processed_data, file_path)
        print(f"Data has been saved to {file_path}")
    else:
        print("Failed to process chart data.")
else:
    print("Failed to fetch chart data.")
