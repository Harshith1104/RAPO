from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.animation import FuncAnimation, PillowWriter


OUTPUT_DIR = Path("outputs")
OUTPUT_FILE = OUTPUT_DIR / "future_june_december_pnl.gif"
MODELS = ("2_state", "3_state")
ASSETS = ("niftybees", "goldbees")
COLORS = {"2_state": "#1769aa", "3_state": "#d1495b"}
LABELS = {"2_state": "2-State HMM", "3_state": "3-State HMM"}


def load_pnl_data():
    data = {}

    for asset in ASSETS:
        for model in MODELS:
            path = OUTPUT_DIR / f"future_{model}_{asset}_prediction_summary.csv"
            frame = pd.read_csv(path, parse_dates=["date"]).set_index("date")
            frame = frame.loc["2026-06-01":"2026-12-31"]

            if frame.empty:
                raise ValueError(f"No June-December 2026 data found in {path}")

            initial_price = frame["median_price"].iloc[0]
            data[(asset, model)] = pd.DataFrame({
                "median": (frame["median_price"] / initial_price - 1) * 100,
                "lower": (frame["p10_price"] / initial_price - 1) * 100,
                "upper": (frame["p90_price"] / initial_price - 1) * 100,
            })

    return data


def create_pnl_gif():
    data = load_pnl_data()
    dates = data[("niftybees", "2_state")].index
    OUTPUT_DIR.mkdir(exist_ok=True)

    figure, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    figure.patch.set_facecolor("#f7f8fa")
    figure.suptitle(
        "June-December 2026 Forecast P&L Progression",
        fontsize=18,
        fontweight="bold"
    )

    asset_titles = {
        "niftybees": "NIFTYBEES P&L (%)",
        "goldbees": "GOLDBEES P&L (%)",
    }

    all_values = [
        values
        for asset_data in data.values()
        for values in (asset_data["lower"], asset_data["upper"])
    ]
    y_min = min(series.min() for series in all_values)
    y_max = max(series.max() for series in all_values)
    padding = max((y_max - y_min) * 0.08, 1)

    for axis, asset in zip(axes, ASSETS):
        axis.set_title(asset_titles[asset], loc="left", fontweight="bold")
        axis.set_ylabel("P&L (%)")
        axis.set_ylim(y_min - padding, y_max + padding)
        axis.axhline(0, color="#333333", linewidth=1, linestyle="--")
        axis.grid(True, alpha=0.25)
        axis.set_facecolor("white")

    axes[-1].set_xlabel("Forecast date")
    axes[-1].set_xlim(dates[0], dates[-1])

    lines = {}
    bands = {}
    for axis, asset in zip(axes, ASSETS):
        for model in MODELS:
            series = data[(asset, model)]
            line, = axis.plot(
                [],
                [],
                color=COLORS[model],
                linewidth=2.5,
                label=LABELS[model]
            )
            band = axis.fill_between(
                [],
                [],
                [],
                color=COLORS[model],
                alpha=0.12
            )
            lines[(asset, model)] = line
            bands[(asset, model)] = band
        axis.legend(loc="upper left")

    date_marker = [axis.axvline(dates[0], color="#111111", linewidth=1) for axis in axes]
    date_text = figure.text(0.99, 0.02, "", ha="right", fontsize=11)

    def update(frame_number):
        visible_end = max(frame_number + 1, min(5, len(dates)))
        current_dates = dates[:visible_end]
        for axis, asset in zip(axes, ASSETS):
            for model in MODELS:
                series = data[(asset, model)].iloc[:visible_end]
                lines[(asset, model)].set_data(current_dates, series["median"])
                bands[(asset, model)].remove()
                bands[(asset, model)] = axis.fill_between(
                    current_dates,
                    series["lower"],
                    series["upper"],
                    color=COLORS[model],
                    alpha=0.12
                )
        for marker in date_marker:
            marker.set_xdata([dates[frame_number], dates[frame_number]])
        date_text.set_text(dates[frame_number].strftime("%d %b %Y"))
        return (*lines.values(), *date_marker, date_text)

    animation = FuncAnimation(
        figure,
        update,
        frames=len(dates),
        interval=35,
        blit=False,
        repeat=True
    )
    update(0)
    animation.save(OUTPUT_FILE, writer=PillowWriter(fps=24), dpi=120)
    plt.close(figure)
    print(f"Saved: {OUTPUT_FILE}")
    print(f"Frames: {len(dates)}")
    print(f"Period: {dates[0].date()} to {dates[-1].date()}")


if __name__ == "__main__":
    create_pnl_gif()
