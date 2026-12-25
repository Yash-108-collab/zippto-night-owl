# Zippto Night Owl

Are late-night orders making or losing money? Short answer: losing Rs 21.52 per order. See `report.pdf`.

## Reproduce
1. Unzip the competition dataset into `data/` (CSV files are not committed).
2. `pip install pandas scipy reportlab streamlit`
3. `python run.py` builds `zippto.db` and answers the 12 questions (`sql/`, `outputs/answers.md`).
4. `python analysis/experiment.py` runs the experiment, day-halo and forecast analyses.
5. `python analysis/report.py` writes `report.pdf`.
6. `streamlit run dashboard/app.py`

## Layout
`sql/` cleaning and one query per question, `analysis/` experiment and report, `dashboard/` Streamlit app and its data.
