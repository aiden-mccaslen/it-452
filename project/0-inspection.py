import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import polars as pl

import smogon_stats as ss

SERIES_COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
plt.rcParams.update(
    {
        "figure.figsize": (10, 4.5),
        "figure.dpi": 110,
        "axes.prop_cycle": plt.cycler(color=SERIES_COLORS),
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": "#e4e3df",
        "axes.titlelocation": "left",
        "axes.titleweight": "bold",
        "lines.linewidth": 2,
    }
)
pl.Config.set_tbl_rows(20)
pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)

pokemon = ss.load_lite("pokemon").collect()
formats = ss.load_lite("formats").collect()
usage = ss.load_lite("usage").collect()
abilities, items, moves = ss.load_lite("abilities"), ss.load_lite("items"), ss.load_lite("moves")

# Tables
latest_month = formats["month"].max()
print(f"{formats['month'].n_unique()} months, {formats['month'].min()} to {latest_month}")
print(f"{usage.height:,} usage rows, {moves.select(pl.len()).collect().item():,} move rows")
usage.head(3)

# formats

(
    formats.group_by("lite_series")
    .agg(
        pl.col("month").min().alias("first_month"),
        pl.col("month").max().alias("last_month"),
        pl.col("format").n_unique().alias("format_names"),
        pl.col("gen").unique().sort().cast(pl.String).str.join(", ").alias("gens"),
        pl.col("battles").sum(),
    )
    .sort("battles", descending=True)
)

# formats and series
FORMAT = "vgc"

latest_format = (
    formats.filter((pl.col("month") == latest_month) & (pl.col("family").str.contains(FORMAT))).sort("gen").row(-1, named=True)
)

top_ou = (
    usage.filter((pl.col("month") == latest_month) & (pl.col("format") == latest_format["format"]))
    .join(pokemon, on="pokemon_id")
    .sort("rank")
)
print(f"{latest_format['format']}, {latest_month}: {latest_format['battles']:,} battles, cutoff {latest_format['standard_cutoff']}")
top_ou.select("rank", "name", "type1", "type2", "bst", "usage_pct").head(10)

# top of a format


type_counts = (
    top_ou.unpivot(on=["type1", "type2"], index="usage_pct", value_name="type")
    .drop_nulls("type")
    .group_by("type")
    .agg((pl.col("usage_pct").sum() / 100).alias("per_team"))
    .sort("per_team")
)

fig, ax = plt.subplots(figsize=(8, 5.5))
ax.barh(type_counts["type"], type_counts["per_team"], height=0.7)
ax.set_title(f"Pokémon of each type on an average {FORMAT} team, {latest_month}")
ax.set_xlabel("Pokémon per team")
ax.grid(axis="y", visible=False)
plt.show()

def with_series(usage_df):
    return usage_df.join(formats.select("month", "format", "lite_series", "gen"), on=["month", "format"]).with_columns(
        pl.col("month").str.to_date("%Y-%m").alias("month_start")
    )

# one pokemon over time
leader = top_ou.row(0, named=True)
leader_usage = (
    with_series(usage)
    .filter((pl.col("lite_series") == latest_format["lite_series"]) & (pl.col("pokemon_id") == leader["pokemon_id"]))
    .sort("month")
)

fig, ax = plt.subplots()
ax.plot(leader_usage["month_start"], leader_usage["usage_pct"])
ax.set_title(f"{leader['name']} in {latest_format['lite_series']}")
ax.set_ylabel("Usage (% of teams)")
ax.set_ylim(0)
plt.show()

print(f"Rank 1 in {(leader_usage['rank'] == 1).sum()} of {leader_usage.height} months")




# a series across generations
SERIES = "vgc"

series_usage = (
    with_series(usage)
    .filter(pl.col("lite_series") == SERIES)
    .join(pokemon.select("pokemon_id", "base_species"), on="pokemon_id")
    .group_by("month_start", "base_species")
    .agg(pl.col("usage_pct").sum())
    .sort("month_start")
)
series_months = series_usage["month_start"].n_unique()
series_kings = (
    series_usage.group_by("base_species")
    .agg((pl.col("usage_pct").sum() / series_months).alias("mean_usage"))
    .sort("mean_usage", "base_species", descending=[True, False])
    .head(6)["base_species"]
)

fig, ax = plt.subplots(figsize=(11, 5))
# One column per species: a month without a row becomes a null, and the line breaks there.
kings_by_month = (
    series_usage.filter(pl.col("base_species").is_in(series_kings.implode()))
    .pivot(on="base_species", index="month_start", values="usage_pct")
    .join(series_usage.select("month_start").unique(), on="month_start", how="right")
    .sort("month_start")
)
for species in series_kings:
    ax.plot(kings_by_month["month_start"], kings_by_month[species], label=species)

gen_starts = (
    formats.filter(pl.col("lite_series") == SERIES)
    .group_by("gen")
    .agg(pl.col("month").min().str.to_date("%Y-%m").alias("month_start"))
    .sort("gen")
)
for gen, month_start in gen_starts.iter_rows():
    ax.axvline(month_start, color="#52514e", linewidth=1, linestyle=":")
    ax.annotate(
        f"gen {gen}",
        (month_start, 1),
        xycoords=("data", "axes fraction"),
        xytext=(4, -10),
        textcoords="offset points",
        color="#52514e",
    )

ax.set_title(f"{SERIES}: the six most used species over the whole series")
ax.set_ylabel("Usage (% of teams), all formes of the species")
ax.set_ylim(0)
ax.legend(ncols=6, loc="upper center", bbox_to_anchor=(0.5, -0.08), frameon=False)
plt.show()

# how a pokemon is played (usage stats like moves/abilities)
def top_choices(detail_lf, column):
    return (
        detail_lf.filter(
            (pl.col("month") == latest_month)
            & (pl.col("format") == latest_format["format"])
            & (pl.col("pokemon_id") == leader["pokemon_id"])
            & (pl.col(column) != "")
        )
        .sort("pct", descending=True)
        .head(8)
        .collect()
    )


fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharex=True)
panels = [(moves, "move", "Moves"), (items, "item", "Items"), (abilities, "ability", "Abilities")]
for ax, (detail_lf, column, title) in zip(axes, panels, strict=True):
    choices = top_choices(detail_lf, column)
    ax.barh(choices[column], choices["pct"], height=0.7)
    ax.set_ylim(7.6, -0.6)
    ax.set_title(title, fontweight="normal")
    ax.set_xlabel("% of sets")
    ax.set_xlim(0, 100)
    ax.grid(axis="y", visible=False)
fig.suptitle(f"{leader['name']} in {latest_format['format']}, {latest_month}", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
plt.show()

detailed = abilities.select("month", "format", "pokemon_id").unique().collect()
undetailed = usage.join(detailed, on=["month", "format", "pokemon_id"], how="anti")
print(f"{undetailed.height / usage.height:.0%} of usage rows have no detail rows")
print(f"their highest usage_pct is {undetailed['usage_pct'].max()}")

# how much each series is played (i think this is what we were looking at
# omfg there's a vgc series
series_battles = formats.with_columns(pl.col("month").str.to_date("%Y-%m").alias("month_start")).sort("month")
series_order = (
    series_battles.group_by("lite_series")
    .agg(pl.col("battles").sum())
    .sort("battles", "lite_series", descending=[True, False])["lite_series"]
)

n_cols = 6
n_rows = -(-len(series_order) // n_cols)
fig, axes = plt.subplots(n_rows, n_cols, figsize=(14, 2.4 * n_rows), sharex=True, sharey=True, squeeze=False)
for ax, series in zip(axes.flat[: len(series_order)], series_order, strict=True):
    one_series = series_battles.filter((pl.col("lite_series") == series) & (pl.col("battles") > 0))
    ax.plot(one_series["month_start"], one_series["battles"], linewidth=1.5)
    ax.set_title(series, fontsize=10)
    ax.set_yscale("log")
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=4))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
for ax in axes.flat[len(series_order) :]:
    ax.set_visible(False)
fig.suptitle("Battles per month, by series (log scale)", x=0.01, ha="left", fontweight="bold")
fig.supylabel("Battles per month")
fig.tight_layout()
plt.show()


