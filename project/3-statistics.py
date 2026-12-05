from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.stats.stattools import durbin_watson
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parent

# Grab the scraped vgc data
vgc_df = pd.read_csv(ROOT / "vgc_usage.csv")
smogon_df = pd.read_csv(ROOT / "smogon_usage.csv")

ALPHA = 0.05

# Load scraped data
usage_df = pd.read_csv(ROOT / "vgc_usage.csv")
smogon_df = pd.read_csv(ROOT / "smogon_usage.csv", index_col=0)

print("vgc_usage.csv:   ", usage_df.shape, usage_df.columns.tolist())
print("smogon_usage.csv:", smogon_df.shape, smogon_df.columns.tolist())

# press the showdown data into one row per month
smogon_df["date"] = pd.to_datetime(smogon_df["date"])
smogon_df = smogon_df.sort_values("date")

# prepare the vgc data
TOP_N = 6 
MAJOR_TIERS = None # None = all tiers

# tier: use the CSV column if it exists, otherwise work it out from the id
if "tier" not in usage_df.columns:
    prefix = usage_df["tournament_id"].str.split("-").str[0]
    usage_df["tier"] = np.select(
        [prefix.isin(["worlds", "regional", "special"]),
         prefix.isin(["naic", "euic", "laic", "ocic"])],
        [prefix, "international"],
        default="other"
    )

# regulation: use the CSV column if it exists, otherwise the Showdown
# VGC format that was active in the tournament's month
if "reg" not in usage_df.columns:
    usage_df = usage_df.merge(
        smogon_df[["year", "month", "format_id"]].rename(columns={"format_id": "reg"}),
        on=["year", "month"],
        how="left"
    )

# start date: the 1st of the tournament's month
usage_df["start"] = pd.to_datetime(usage_df[["year", "month"]].assign(day=1))

# one row per tournament, with its top-N Pokémon in rank order
tourn_df = (
    usage_df
    .sort_values("usage_rank")
    .groupby("tournament_id", as_index=False)
    .agg(
        tournament=("tournament", "first"),
        tier=("tier", "first"),
        reg=("reg", "first"),
        start=("start", "first"),
        players=("players", "first"),
        top_n=("pokemon", lambda s: list(s.head(TOP_N)))
    )
)

# keep tournaments in the period the Showdown data covers
tourn_df = tourn_df[tourn_df["start"] >= smogon_df["date"].min()]

if MAJOR_TIERS is not None:
    tourn_df = tourn_df[tourn_df["tier"].isin(MAJOR_TIERS)]

tourn_df = tourn_df.sort_values(["start", "tournament_id"])

print("Tournaments on the timeline:", len(tourn_df))
print("Tiers:", tourn_df["tier"].value_counts().to_dict())

# meta turnover throughout turnouts of each regulation
turnover_rows = []
eligible = tourn_df[tourn_df["top_n"].str.len() >= TOP_N].dropna(subset=["reg"])

for reg, group in eligible.groupby("reg"):
    previous = None
    for _, row in group.sort_values(["start", "tournament_id"]).iterrows():
        if previous is not None:
            before, after = set(previous["top_n"]), set(row["top_n"])
            turnover_rows.append({
                "reg": reg,
                "tournament": row["tournament"],
                "previous": previous["tournament"],
                "start": row["start"],
                "days_since_previous": (row["start"] - previous["start"]).days,
                "days_into_reg": (row["start"] - group["start"].min()).days,
                "n_changed": TOP_N - len(before & after),
                "jaccard": len(before & after) / len(before | after),
            })
        previous = row

turnover_df = pd.DataFrame(turnover_rows, columns=[
    "reg", "tournament", "previous", "start", "days_since_previous",
    "days_into_reg", "n_changed", "jaccard",
])

print("Turnover comparisons:", len(turnover_df))

# find the concise axis ranges
all_dates = pd.concat([smogon_df["date"], tourn_df["start"]])
date_pad = (all_dates.max() - all_dates.min()) * 0.02
range_x = [all_dates.min() - date_pad, all_dates.max() + date_pad]

positive = smogon_df.loc[smogon_df["battles"] > 0, "battles"]
range_y_battles = [positive.min() * 0.8, positive.max() * 1.25]

worlds_dates = tourn_df.loc[tourn_df["tier"] == "worlds", "start"]

# create charts to visualize data
fig_battles = px.line(
    smogon_df,
    x="date",
    y="battles",
    markers=True,
    log_y=True,
    range_x=range_x,
    range_y=range_y_battles,
    hover_data={"format_id": True, "battles": ":,", "date": "|%b %Y"},
    labels={"date": "Month", "battles": "Battles", "format_id": "Format"},
    title="Showdown VGC Battles per Month"
)

fig_tournaments = px.scatter(
    tourn_df.assign(players=tourn_df["players"].fillna(50)),
    x="start",
    y="tier",
    color="tier",
    size="players",
    size_max=20,
    opacity=0.6,
    range_x=range_x,
    hover_name="tournament",
    hover_data={"reg": True, "players": ":,", "start": "|%b %Y", "tier": False},
    color_discrete_sequence=px.colors.qualitative.Set2,
    labels={"start": "Date", "tier": "Tier", "reg": "Regulation", "players": "Players"},
    title="Tournaments"
)

fig_turnover = px.line(
    turnover_df,
    x="start",
    y="n_changed",
    color="reg",
    markers=True,
    range_x=range_x,
    range_y=[-0.5, TOP_N + 0.5],
    hover_name="tournament",
    hover_data={"previous": True, "days_since_previous": True,
                "jaccard": ":.2f", "start": False},
    labels={"start": "Date", "n_changed": "# changed", "reg": "Regulation",
            "previous": "Compared with", "days_since_previous": "Days since previous",
            "jaccard": "Overlap (Jaccard)"},
    title=f"Top-{TOP_N} Pokémon Changed Since Previous Tournament (Same Regulation)"
)

# condesnse the charts
combined = make_subplots(
    rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.05,
    row_heights=[0.45, 0.25, 0.3],
    subplot_titles=[f.layout.title.text for f in (fig_battles, fig_tournaments, fig_turnover)]
)

for row, fig in enumerate((fig_battles, fig_tournaments, fig_turnover), start=1):
    for trace in fig.data:
        combined.add_trace(trace, row=row, col=1)

for d in worlds_dates:
    combined.add_vline(x=d, line_dash="dot", line_color="gray", row="all", col=1)

combined.update_yaxes(type="log", range=[np.log10(v) for v in range_y_battles],
                      title_text="Battles", row=1, col=1)
combined.update_yaxes(title_text="Tier", row=2, col=1)
combined.update_yaxes(title_text="# changed", range=[-0.5, TOP_N + 0.5], dtick=1, row=3, col=1)
combined.update_xaxes(range=range_x, rangeslider=dict(visible=True, thickness=0.05), row=3, col=1)
combined.update_layout(
    height=950, width=1300,
    title="VGC Meta: Showdown Activity vs. Tournament Timeline"
)

combined.write_html(ROOT / "meta_timeline.html", include_plotlyjs="inline")
combined.show()


# analysis
# --- A and B use turnover_df: one row per pair of consecutive tournaments
#     in the same regulation. x = days_into_reg, y = n_changed
trend_df = turnover_df.sort_values("start").reset_index(drop=True)

# --- B: split each regulation at its median day into early / late
median_day = trend_df.groupby("reg")["days_into_reg"].transform("median")
trend_df["phase"] = np.where(trend_df["days_into_reg"] <= median_day, "early", "late")

early = trend_df.loc[trend_df["phase"] == "early", "n_changed"]
late = trend_df.loc[trend_df["phase"] == "late", "n_changed"]

# --- C uses smogon_df: one row per month, flagged if a major event happened
major_months = set(
    tourn_df.loc[tourn_df["tier"].isin(["worlds", "international"]), "start"]
    .dt.to_period("M")
)
month_df = smogon_df.copy()
month_df["log_battles"] = np.log(month_df["battles"])
month_df["has_major"] = month_df["date"].dt.to_period("M").isin(major_months)

major = month_df.loc[month_df["has_major"], "log_battles"]
no_major = month_df.loc[~month_df["has_major"], "log_battles"]

# statistical breakdown
print("=== Descriptive statistics ===")
print(trend_df.groupby("phase")["n_changed"].agg(["count", "mean", "median", "std"]))
print(month_df.groupby("has_major")["log_battles"].agg(["count", "mean", "median", "std"]))

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
axes[0].boxplot([early, late], tick_labels=["Early", "Late"])
axes[0].set_title("B: Top-6 Pokémon changed, by regulation phase")
axes[0].set_ylabel("# changed")
axes[1].boxplot([no_major, major], tick_labels=["No major event", "Major event"])
axes[1].set_title("C: Showdown battles per month")
axes[1].set_ylabel("log(battles)")
fig.tight_layout()
fig.savefig(ROOT / "fig1_boxplots.png", dpi=150)

# QQ plots and shaapiro-wilk
print("\n=== Normality ===")
groups = {
    "B early (n_changed)": early,
    "B late (n_changed)": late,
    "C major (log battles)": major,
    "C no major (log battles)": no_major,
}

fig, axes = plt.subplots(2, 2, figsize=(10, 8))
for ax, (name, values) in zip(axes.flat, groups.items()):
    stats.probplot(values, dist="norm", plot=ax)
    ax.set_title(f"QQ plot: {name}")
    w, p = stats.shapiro(values)
    print(f"{name:26s} n={len(values):3d}  Shapiro W={w:.3f}  p={p:.4f}")
fig.tight_layout()
fig.savefig(ROOT / "fig2_qq_plots.png", dpi=150)

# Raw battles too, to justify the log transform
print("Raw battles Shapiro p =", round(stats.shapiro(month_df["battles"]).pvalue, 4))

# check if the variances are equal
print("\n=== Variances ===")

def f_test(a, b):
    f_stat = a.var(ddof=1) / b.var(ddof=1)
    df1, df2 = len(a) - 1, len(b) - 1
    p = 2 * min(stats.f.cdf(f_stat, df1, df2), stats.f.sf(f_stat, df1, df2))
    return f_stat, p

for label, a, b in [("B", early, late), ("C", major, no_major)]:
    f_stat, p_f = f_test(a, b)
    p_lev = stats.levene(a, b, center="median").pvalue
    print(f"{label}: F={f_stat:.3f} p={p_f:.4f} | Levene p={p_lev:.4f}")

# hypothesis test A
print("\n=== Hypothesis A (trend) ===")
x = trend_df["days_into_reg"]
y = trend_df["n_changed"]

reg_fit = stats.linregress(x, y)
t_crit = stats.t.ppf(1 - ALPHA / 2, len(x) - 2)
slope_ci = (reg_fit.slope - t_crit * reg_fit.stderr,
            reg_fit.slope + t_crit * reg_fit.stderr)
print(f"Regression: slope={reg_fit.slope:.5f} per day, p={reg_fit.pvalue:.4f}, "
      f"95% CI=({slope_ci[0]:.5f}, {slope_ci[1]:.5f}), r^2={reg_fit.rvalue**2:.3f}")
print("Pearson: ", stats.pearsonr(x, y))
print("Spearman:", stats.spearmanr(x, y))

# Residual checks (Section 12.6)
residuals = y - (reg_fit.intercept + reg_fit.slope * x)
print(f"Durbin-Watson = {durbin_watson(residuals):.3f}  (about 2 = independent)")
print("Residual Shapiro p =", round(stats.shapiro(residuals).pvalue, 4))

fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
axes[0].scatter(x, y, alpha=0.4)
xs = np.linspace(x.min(), x.max(), 100)
axes[0].plot(xs, reg_fit.intercept + reg_fit.slope * xs, color="red")
axes[0].set_title("A: Turnover vs. days into regulation")
axes[0].set_xlabel("Days into regulation")
axes[0].set_ylabel("# changed")

axes[1].scatter(trend_df["start"], residuals, alpha=0.4)
axes[1].axhline(0, color="black")
axes[1].set_title("A: Residuals in time order")
axes[1].set_ylabel("Residual")

stats.probplot(residuals, dist="norm", plot=axes[2])
axes[2].set_title("A: QQ plot of residuals")
fig.tight_layout()
fig.savefig(ROOT / "fig3_regression.png", dpi=150)

# hypothesis test B
print("\n=== Hypothesis B (early vs. late) ===")
welch_b = stats.ttest_ind(early, late, equal_var=False)
ci_b = welch_b.confidence_interval(1 - ALPHA)
print(f"Welch t={welch_b.statistic:.3f}, df={welch_b.df:.1f}, p={welch_b.pvalue:.4f}, "
      f"95% CI=({ci_b.low:.3f}, {ci_b.high:.3f})")
print("Wilcoxon rank-sum:", stats.ranksums(early, late))
perm_b = stats.permutation_test(
    (early.to_numpy(), late.to_numpy()),
    lambda a, b: a.mean() - b.mean(),
    n_resamples=10_000, random_state=0
)
print(f"Permutation test: diff={perm_b.statistic:.3f}, p={perm_b.pvalue:.4f}")

# hypothesis test C
print("\n=== Hypothesis C (major-event months) ===")
welch_c = stats.ttest_ind(major, no_major, equal_var=False)
ci_c = welch_c.confidence_interval(1 - ALPHA)
print(f"Welch t={welch_c.statistic:.3f}, df={welch_c.df:.1f}, p={welch_c.pvalue:.4f}, "
      f"95% CI=({ci_c.low:.3f}, {ci_c.high:.3f}) in log units")
print("Wilcoxon rank-sum:", stats.ranksums(major, no_major))

# bonferroni test
print("\n=== Bonferroni ===")
main_p = {"A": reg_fit.pvalue, "B": welch_b.pvalue, "C": welch_c.pvalue}
for name, p in main_p.items():
    print(f"{name}: p={p:.4f}  significant at alpha/3={ALPHA/3:.4f}? {p < ALPHA / 3}")

plt.show()
