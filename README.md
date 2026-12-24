# Video game market scrapers

**Author:** [Mahdi Saeedian](https://github.com/mahdisaeedian)

Scrapers used to build a large dataset of console games and the console market: game details from MobyGames and Metacritic, game and hardware sales from VGChartz, price histories from PriceCharting, a release-date checker, and a labeller that marks games as online or multiplayer.

Each folder covers one source. The scripts run in batches, save as they go and use random delays and rotating user agents, so a long run can be stopped and restarted.

## What is in this repository

| Script | What it does | Reads | Writes |
|---|---|---|---|
| `labelling/game_labeller.py` | Labels each game as online and/or multiplayer from genre keywords and Wikipedia summaries, and records why. | `data/Final_All_Games_31-march-2025.csv` | `output/Games_Analysis_Results.csv` |
| `metacritic/metacritic_scraper.py` | Reads game slugs from data/cleaned_output.csv and collects Metacritic details (description, genres, developer, publisher, platforms, release date) in batches of 500. | `data/cleaned_output.csv` | see script |
| `mobygames/find_duplicates.py` | Resolves duplicate IDs: keeps the most complete row and saves the removed rows. | `data/merged_game_data_5.csv` | `output/cleaned_output.xlsx`, `output/deleted_rows.xlsx` |
| `mobygames/find_missing.py` | Scrapes the empty rows again. | `data/empty_Game Title.xlsx` | see script |
| `mobygames/merge_batches.py` | Combines the batch files (game_data_<from>-<to>.csv) into one file. | see script | see script |
| `mobygames/missing_numbers.py` | Lists game IDs that are missing from the combined file. | see script | `output/cleaned_output.csv`, `output/missing_repeated_cleaned.xlsx` |
| `mobygames/missing_values.py` | Lists rows where a key field such as Game Title came back empty. | see script | `output/cleaned_output.csv`, `output/empty_Game Title.csv` |
| `mobygames/mobygames_scraper.py` | Collects MobyGames game pages for a range of game IDs (start_id and end_id at the bottom): title, release dates by platform, publisher, developer, genres, Moby score, rank and prices. | see script | see script |
| `pricecharting/console_prices.py` | Current prices for a list of console pages (used, complete, new, graded, box only, manual only). | see script | see script |
| `pricecharting/missing_prices.py` | Same as price_history.py, for items that were missing from the first run. | `data/white-nintendo-ds-lite.xlsx` | see script |
| `pricecharting/price_history.py` | Price history for one PriceCharting item (loose, complete, new, graded, box only). Set the url near the bottom. | `data/xbox-one-500-gb-black-console-with-kinect.xlsx` | see script |
| `release_dates/release_date_check.py` | Checks doubtful release dates against RAWG and web search, using console launch dates, and records the corrected date, source and confidence. | `data/validated_game_dataset.csv` | `output/corrected_game_dataset.csv` |
| `vgchartz/vgchartz_monthly_sales.py` | Monthly hardware sales by console and region from VGChartz. | see script | `output/all_console_sales_3.xlsx` |
| `vgchartz/vgchartz_spider.py` | Scrapy spider for the VGChartz game database (title, platform, publisher, developer, scores, sales by region, release date). | see script | see script |

`data/` is where you put input files and `output/` is where results go. Neither folder's contents are uploaded to GitHub.

## Requirements

- Python 3.10 or newer
- Install the packages: `pip install -r requirements.txt`

## Input data and where to get it

Everything is collected from public web pages:

- **MobyGames:** game pages by numeric ID. Set `start_id` and `end_id` at the bottom of `mobygames_scraper.py`.
- **Metacritic:** game pages by URL slug. `metacritic_scraper.py` reads the slugs from the `Actual Title` column of `data/cleaned_output.csv` (the cleaned MobyGames output).
- **VGChartz:** the game database (spider) and the monthly hardware sales pages.
- **PriceCharting:** item pages such as `https://www.pricecharting.com/game/xbox-one/xbox-one-500-gb-black-console-with-kinect`.
- **RAWG:** `release_date_check.py` queries the RAWG games API. RAWG now asks for a free API key; add `&key=YOUR_KEY` to the request URL in the script.
- **Wikipedia:** `game_labeller.py` reads page summaries through the public REST API.

## How to run

```bash
python mobygames/mobygames_scraper.py      # game_data_<from>-<to>.csv batches
python mobygames/merge_batches.py          # one combined file
python mobygames/find_duplicates.py        # clean duplicates, then find_missing.py for empty rows
python metacritic/metacritic_scraper.py    # meta_<from>-<to>.csv batches
python vgchartz/vgchartz_spider.py
python vgchartz/vgchartz_monthly_sales.py
python pricecharting/price_history.py
python labelling/game_labeller.py
```

## Sample input and output

The `samples/` folder shows what the files look like:

- `samples/game_labeller_output.csv`: online and multiplayer labels with the reason
- `samples/metacritic_input_titles.csv`: the input list read by the Metacritic scraper
- `samples/metacritic_output.csv`: first rows of a Metacritic batch (real output)
- `samples/mobygames_output.csv`: first rows of a MobyGames batch (real output)
- `samples/pricecharting_price_history_output.csv`: price history for one console
- `samples/release_date_check_output.csv`: release dates after checking, with source and confidence
- `samples/vgchartz_monthly_sales_output.csv`: monthly hardware sales by console and region
- `samples/vgchartz_output.csv`: first rows of the VGChartz game database export

## Notes

- Check each site's terms and robots.txt before scraping, keep concurrency low, and do not republish the raw pages.

## Licence

MIT. See `LICENSE`.
