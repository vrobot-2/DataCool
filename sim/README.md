# Liquid search

Goal: a liquid that is not PFAS, boils at 45-55 °C, insulates well (dielectric constant 2.3 or less) and does not burn.
**None was found.** `results/ranking.csv` has the numbers and `results/ranking.png` the chart.

1. `screen.py` searches the `chemicals` database: 76,522 chemicals, 6,245 with boiling points that two sources agree on,
   141 non-PFAS at 40-65 °C, 63 after a rough safety filter.
2. `md.py` simulates the liquids in `fluids.json` on the GPU (OpenMM, OpenFF Sage 2.2.1, 25 °C, 2.4 ns each).
3. `summary.py` compares them with `measured.json`.

## How far to trust it

- **Insulation:** within 3 % of measured for the five liquids that have a measured value. Chloroform is the strictest test.
  For liquids with almost no polarity the answer comes mostly from the refractive index, which is an input.
- **Density:** within about 5 %.
- **Heat needed to boil:** 23 % low to 45 % high. Not good enough to rank liquids. Part of the Opteon gap is a temperature mismatch.
- HFC-245ea and CHF2-O-CHF-CHF2 have no measured value here. Their numbers are predictions.
- It says nothing about toxicity, fire, corrosion or cost. An empty field in the database means "no data", not "safe".

Run: `sim/.env/python.exe sim/screen.py`, then `md.py` (about 45 minutes), then `summary.py`. Progress: `python sim/progress.py`.
