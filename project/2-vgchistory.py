import pandas as pd
import re
import plotly.express as px
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


vgc_data_tournament = pd.DataFrame()

# print(vgc_data_tournament)
# data_path = "/home/aids/Desktop/School/it-452/data.json"
# data = json.loads(data_path)
# Caching website data per site request
# tournament_url = "https://vgchistory.com/tournaments/ysec-"

# for year in smogon_years:
#     url = tournament_url + str(year) + ".json"
#     print(url)
#     vgc_data_tournament[year] = vgc_data_tournament = pd.read_json(url)
# print(repr((ROOT / "vgc_data.json").read_text(encoding="utf-8")[:200]))
dict_data = json.loads((ROOT / "vgc_data.json").read_text(encoding="utf-8-sig"))

vgc_data = pd.DataFrame({k : pd.Series(v) for k,v in dict_data.items()})
vgc_tournament_data = vgc_data["TOURNAMENTS"].dropna()
print("=================================")

# for i in range(0, len(vgc_tournament_data)):
print(vgc_tournament_data.info())
# print(pd.read_json("/home/aids/Desktop/School/it-452/vgc_data.json"))

# vgc_data_tournament.to_csv("vgc_tournament_data.csv")

CSV_PATH = ROOT / "vgc_usage.csv"

MONTHS = {
    name: number
    for number, full in enumerate(
        ["january", "february", "march", "april", "may", "june", "july",
         "august", "september", "october", "november", "december"], start=1)
    for name in (full, full[:3], full[:4])   # "August", "Aug", "Sept"
}

usage_df = pd.read_csv(CSV_PATH)

print(usage_df.head(12))

cols = ['tournament_id', 'month', 'year', 'pokemon', 'usage_pct']
print(usage_df[cols])