# Price updater

Runs every day at about 08:23 Iraq time on GitHub Actions and saves the result in `data/prices.json`.

## Turn it on

1. Merge this into `main`. Scheduled runs only work from the default branch.
2. For the AI part, create a free key at [Google AI Studio](https://aistudio.google.com/apikey). In this repository open **Settings > Secrets and variables > Actions > New repository secret**, name it `GEMINI_API_KEY` and paste the key. Never put the key in a file.
3. Open **Actions > Update prices > Run workflow** to run it once now.

Without a key everything still updates; only the AI steps are skipped.

## Sources

- **Monthly:** [Iraq's statistics office](https://ihsa.gov.iq/ar/DynamicPage/Menu/76), the official bulletin with about 20 tracked materials and wages for 15 governorates.
- **Daily:** [Al Hadeed Online](https://alhadeedonline.com/en), rebar prices by mill and city, and the approximate Baghdad market dollar rate.

Each source is read once a day.

## What the AI does

1. Reads each new official PDF on its own, as a second reader beside the normal code.
2. Reads the rebar page if its layout changes and the normal code can no longer read it.
3. Writes the short market summary on the home page.

The AI never sets a price by itself:

- The bulletin prints last month's price, this month's price and the % change. A price is accepted when those three agree, or when the AI and the code read the same numbers.
- A supplier price from the AI must appear on the page exactly.
- A summary with a number that is not in the data is thrown away.
- A new bulletin must repeat last month's prices correctly, and a sudden jump (over 25% for a city's rebar, 15% for the dollar) is held back.

If a source fails, the last good prices stay, the website shows a warning, and GitHub marks the run as failed.

## Run it on your own computer

Double-click `Update Prices.bat` in the main folder. Use this if the Iraqi site ever refuses GitHub's servers. The website opened from the same folder reads the new prices straight away; commit the `data` folder to share them.

## Change something

- `catalog.py`: materials, cities and source pages
- `bulletin.py`: PDF reader and checks
- `ai.py`: AI prompts and the model (`GEMINI_MODEL` changes it)
- `update_prices.py`: daily run, city prices and limits
- Tests: `python -m unittest discover -s updater/tests`
