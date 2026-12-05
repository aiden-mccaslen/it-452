#   This is the where we check each month/year for the most played formats.
# We can use this data to analyze the competative vgc trends through showdown
# Once we have the formats, season, month, and year, we can compare to a dataset
# of tournament data to compare later. 
# 
# 
# We're really just stuck here with finding usable and official data that dates 
# as far back as we want with the smogon set.
#   - Maybe we setlte for a less modern/longstanding data. 
#   - But more data is better results, so it actually matters 
#   - Again, WE JUST NEED TO FIND THE SEASON FROM SHOWDOWN AND THE MONTHS PLAYED
#            THROUGH THE SEASON TO COMPARE THE 2. WAIT DOES SHOWDOWN JUST HAVE THE SEASONS?
#
# Author: Aiden McCaslen

import smogon_stats as ss
import pandas as pd
import plotly.express as px
from pathlib import Path
import requests
from io import StringIO
import json

ROOT = Path(__file__).resolve().parent

# 0. Load dataset
format_df = ss.load_lite('formats').collect().to_pandas()

format_clean = format_df[(['format_id',
                          'battles',
                          'gen',
                          'month'
                         ])].copy().drop_duplicates()

format_clean[['year','month']] = format_clean['month'].str.split('-', expand=True)

for i in ['year','month']:
    format_clean[i] = pd.to_numeric(format_clean[i], errors='coerce')


# print(generations.groups)
# TODO:
#  final graph needs to have 'battles' as the y and 'month' as the x
# then have a two dropdowns, one for year another for generation
# then color by format (we need to first get top 5-10 format based on # battles)
# 1. Sift through the data to find the popular format name to reflect vgc

format_sorted = format_clean.sort_values(by=['year', 'month'])#,'gen']).dropna()
smogon_sorted = format_sorted[format_sorted.format_id.str.contains("vgc", case=False, regex=False)]

smogon_formats = smogon_sorted['format_id'].drop_duplicates()

smogon_years = smogon_sorted['year'].drop_duplicates()
smogon_sorted = smogon_sorted.copy()
smogon_sorted["date"] = pd.to_datetime(
    smogon_sorted[["year", "month"]].assign(day=1)
)
# saving cleaned smogon data to csv
# CSV_PATH = ROOT / "smogon_usage.csv"
# smogon_sorted.to_csv(CSV_PATH)

print(smogon_sorted.columns.tolist())

pad = 0.05   # x%
x = 'month'
y = 'battles'


x_min, x_max = smogon_sorted[x].min(), smogon_sorted[x].max()
y_min, y_max = smogon_sorted[y].min(), smogon_sorted[y].max()

# x_pad = (x_max - x_min) * pad
# y_pad = (y_max - y_min) * pad

# ----- battles per month sorted by format -----
line = px.line(
    data_frame=smogon_sorted,
    x=x, y=y,
    range_x=[0,13],
    color='format_id',
    # marginal_y='box',
    log_y=True,
    hover_name='gen',
    hover_data={
        'gen': True,
        'battles': True,
        'format_id': True,
        'year': True
    },
    animation_frame='year', animation_group='battles',
    # range_x=[x_min - x_pad, x_max + x_pad],
    range_y=[y_min * .8, y_max * 1.25],
    markers=True
)
line.show()

print(format_clean.groupby(['gen','year']).all())



# 2. Show the dataframe of most popular formats and graph top 5 per month/year.
#       This will get our seasons/OFFICIAL REGULATION DATES

# skipped this by just finding the right formats with regex

# 3. Overlay seasons behind month with aplpha = ~.4 or whatever we're feelin

# battle_chart = px.line(
#     data_frame=smogon_sorted,
#     x='month',
#     y='battles',
#     color='format_id',
#     animation_frame='year',
#     animation_group='month'
#     )

# battle_chart.show()


# 4. use similar schema to adapt data from or vgchistory.com https://limitlessvgc.com/tournaments?show=100
#   compare the two populations visually



# 5. finish cleaning using dataframes to extract the actual numbers we'll use 
#   with our calculations. (You know, for the report)

#  - Review the following:
#    - Battles played each month
#    - top sets/mons to see how meta shift
#       - we need to define what our meta shift means
#  - we want to see if there's a correlation to the time of a series that the meta shifts (i think?)
#  - we get the inspect element slug (i think?)
#    - tournaments per year table: <ysec-{year}>



# NEXT UP: Begin calculations, create
# 
# 
#
# Helpful reminder about the pokemon data layout:
# pokemon ──(pokemon_id)── usage ──(month, format)── formats
#                            │
#         (month, format, cutoff, pokemon_id)
#                            │
#           abilities · items · moves · tera_types