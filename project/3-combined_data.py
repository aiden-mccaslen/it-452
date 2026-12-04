import smogon_stats as ss
import pandas as pd
import plotly.express as px
from pathlib import Path

join = ['year', 'month']



#smogon_monthly = (
#     smogon_sorted
#     .groupby(key, as_index=False)["battles"]
#     .sum()
#     .rename(columns={"battles": "smogon_vgc_battles"})
# )

# combined = usage_df.merge(smogon_monthly, on=key, how="inner")
# print(combined.head())