import requests
from bs4 import BeautifulSoup
import pandas as pd
import re


def extract_sales_data(url, console, region):
    try:
        print(f"Fetching data from {url}...")
        response = requests.get(url)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        script = soup.find('script', string=lambda text: text and 'series:' in text)
        if not script:
            raise ValueError("Could not find sales data in the page")

        series_match = re.search(r'series:\s*\[(.*?)\](?=\s*}\);)', script.string, re.DOTALL)
        if not series_match:
            raise ValueError("Could not parse series data")

        series_data = series_match.group(1)
        year_data_pattern = r"{\s*name:'(\d{4})',\s*data:\s*\[([\d,\s]+)\]"
        years_data = re.findall(year_data_pattern, series_data)

        month_mapping = {
            'January': 1, 'February': 2, 'March': 3, 'April': 4,
            'May': 5, 'June': 6, 'July': 7, 'August': 8,
            'September': 9, 'October': 10, 'November': 11, 'December': 12
        }
        months = list(month_mapping.keys())

        rows = []
        for year, sales in years_data:
            sales_values = [int(x.strip()) for x in sales.split(',') if x.strip()]
            for month, sale in zip(months, sales_values):
                if sale > 0:
                    rows.append({
                        'Console': console,
                        'Region': region,
                        'Year': int(year),
                        'Month': month,
                        'Month_Num': month_mapping[month],
                        'Sales': sale
                    })

        df = pd.DataFrame(rows)
        df = df.sort_values(['Console', 'Region', 'Year', 'Month_Num']).drop('Month_Num', axis=1)
        return df
    except Exception as e:
        print(f"Error: {str(e)}")
        return None


def save_to_excel(df, output_file):
    try:
        df.to_excel(output_file, index=False)
        print(f"Data successfully saved to {output_file}")
    except Exception as e:
        print(f"Error saving to Excel: {str(e)}")


def main():
    regions = ['Global','USA', 'Europe', 'Japan']
    consoles = ['PS5', 'XS', 'NS', 'PS4', 'XOne', 'WiiU', 'PSV', '3DS', 'Wii', 'PS3', 'X360', 'PSP', 'DS']
    output_file = 'output/all_console_sales_3.xlsx'

    all_data = []

    for region in regions:
        for console in consoles:
            url = f'https://www.vgchartz.com/tools/hw_yoy.php?reg={region}&start_year=2004&end_year=2024&console={console}'
            df = extract_sales_data(url, console, region)
            if df is not None:
                all_data.append(df)

    if all_data:
        final_df = pd.concat(all_data, ignore_index=True)
        save_to_excel(final_df, output_file)
        print("\nSample of extracted data:")
        print(final_df.head())
    else:
        print("No data extracted.")


if __name__ == "__main__":
    main()
