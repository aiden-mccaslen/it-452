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


# ----- battles per month sorted by format -----
# scat = px.scatter(
#     data_frame=format_sorted,
#     x='month', y='battles',
#     range_x=[0,13],
#     color='format_id',
#     marginal_y='box',
#     hover_name='gen',
#     hover_data={
#         'gen': True,
#         'battles': True,
#         'format_id': True,
#         'year': True
#     },
#     animation_frame='year', animation_group='battles'
# )
# scat.show()

# print(gen_sorted.groupby(['gen','year']).all())

# 1. Sift through the data to find the popular format name to reflect vgc

format_sorted = format_clean.sort_values(by=['month','year'])#,'gen']).dropna()
vgc_sorted = format_sorted[format_sorted.format_id.str.contains(pat='.*vgc*', regex=True)]

vgc_formats = vgc_sorted['format_id'].drop_duplicates()

print(vgc_sorted)


# 2. Show the dataframe of most popular formats and graph top 5 per month/year.
#       This will get our seasons/OFFICIAL REGULATION DATES

# skipped this by just finding the right formats with regex

# 3. Overlay seasons behind month with aplpha = ~.4 or whatever we're feelin

battle_chart = px.line(
    data_frame=vgc_sorted,
    x='month',
    y='battles',
    color='format_id',
    animation_frame='year',
    animation_group='battles'
    )

battle_chart.show()
# 4. use similar schema to adapt data from https://vgchistory.com/data 
#   compare the two populations visually



# 5. finish cleaning using dataframes to extract the actual numbers we'll use 
#   with our calculations. (You know, for the report)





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