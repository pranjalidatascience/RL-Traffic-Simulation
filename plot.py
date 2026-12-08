
import argparse
import glob
from itertools import cycle

import numpy as np
import pandas as pd
import plotly.graph_objects as go


def moving_average(interval, window_size):
    """Calculate moving average."""
    if window_size <= 1:
        return interval

    window = np.ones(int(window_size)) / float(window_size)
    return np.convolve(interval, window, mode="same")



def plot_df(fig, df, xaxis, yaxis, color, label="", ma=1, dash="solid"):

    df[yaxis] = pd.to_numeric(df[yaxis], errors="coerce")
    df[xaxis] = pd.to_numeric(df[xaxis], errors="coerce")
    df = df.dropna(subset=[xaxis, yaxis])

    stats = df.groupby(xaxis)[yaxis].agg(
        ["mean", "std"]
    ).reset_index()

    stats["std"] = stats["std"].fillna(0)

    x = stats[xaxis].values
    mean = stats["mean"].values
    std = stats["std"].values

    if ma > 1:
        mean = moving_average(mean, ma)
        std = moving_average(std, ma)

    fig.add_trace(
        go.Scatter(
            x=x,
            y=mean,
            mode="lines",
            name=label,
            line=dict(
                color=color,
                dash=dash,
                width=2.5
            ),
            customdata=np.column_stack([std]),
            hovertemplate=(
                "Step: %{x}<br>"
                "Mean: %{y:.2f}<br>"
                "Std: %{customdata[0]:.2f}"
                "<extra>" + label + "</extra>"
            ),
        )
    )


if __name__ == "__main__":

    prs = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description="Interactive Traffic Signal Metrics"
    )

    prs.add_argument("-f", nargs="+", required=True, help="Measure files")
    prs.add_argument("-l", nargs="+", default=None, help="File legends")
    prs.add_argument("-t", type=str, default="", help="Plot title")
    prs.add_argument(
        "-yaxis",
        type=str,
        default="system_total_waiting_time",
        help="Column to plot"
    )
    prs.add_argument("-xaxis", type=str, default="step", help="X axis")
    prs.add_argument("-ma", type=int, default=1, help="Moving average window")
    prs.add_argument("-sep", type=str, default=",", help="CSV separator")
    prs.add_argument(
        "-xlabel",
        type=str,
        default="Time step (seconds)",
        help="X axis label"
    )
    prs.add_argument(
        "-ylabel",
        type=str,
        default="Total waiting time (s)",
        help="Y axis label"
    )
    prs.add_argument(
        "-output",
        type=str,
        default="traffic_metrics",
        help="Output filename (without extension)"
    )

    args = prs.parse_args()

    # Colors and line styles
    colors = cycle([
        "#0072B2",
        "#D55E00",
        "#009E73",
        "#CC79A7",
        "#E69F00",
        "#56B4E9",
    ])

    dashes = cycle([
        "solid",
        "solid",
        "solid",
        "solid"
    ])

    labels = (
        cycle(args.l)
        if args.l is not None
        else cycle([str(i) for i in range(len(args.f))])
    )

    fig = go.Figure()

    # Read and plot each experiment
    for file in args.f:

        main_df = pd.DataFrame()

        for f in sorted(glob.glob(file + "*")):
            df = pd.read_csv(f, sep=args.sep)

            main_df = pd.concat(
                [main_df, df],
                ignore_index=True
            )

        if main_df.empty:
            print(f"Warning: No files found for {file}")
            continue

        plot_df(
            fig=fig,
            df=main_df,
            xaxis=args.xaxis,
            yaxis=args.yaxis,
            label=next(labels),
            color=next(colors),
            ma=args.ma,
            dash=next(dashes),
        )

    # Layout
    fig.update_layout(
        title=args.t,
        xaxis_title=args.xlabel,
        yaxis_title=args.ylabel,
        template="plotly_white",
        hovermode="x unified",
        font=dict(size=15),
        title_font_size=20,
        legend=dict(
            title="Experiments",
            groupclick="togglegroup",
        ),
        margin=dict(l=80, r=40, t=80, b=70),
    )

    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(showspikes=True, spikemode="across")

    # Save interactive HTML
    if args.output:
        fig.write_html(
            args.output + ".html",
            include_plotlyjs=True,
            full_html=True
        )

        print(f"Interactive plot saved to {args.output}.html")

    fig.show()
