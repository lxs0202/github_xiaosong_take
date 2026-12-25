"""Chart Nasdaq-100 monthly losing streaks for the local article draft."""
import argparse
import csv
from datetime import date
from itertools import groupby
import math
from pathlib import Path
from xml.sax.saxutils import escape

FIRST_YEAR, LAST_YEAR = 1996, 2025
COLORS = {3: "#27638e", 4: "#9b481a", 5: "#6d347d"}


def read_month_ends(path):
    months, seen = {}, set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            day = date.fromisoformat(row["observation_date"].strip())
            value = row["NASDAQ100"].strip()
            if not date(FIRST_YEAR - 1, 12, 1) <= day <= date(LAST_YEAR, 12, 31):
                continue
            if value in ("", "."):
                continue
            close = float(value)
            if day in seen or not math.isfinite(close) or close <= 0:
                raise ValueError(f"{path}: invalid or duplicate close for {day}")
            seen.add(day)
            key = day.year, day.month
            if key not in months or day > months[key][0]:
                months[key] = day, close
    keys = [(FIRST_YEAR - 1, 12)] + [
        (year, month)
        for year in range(FIRST_YEAR, LAST_YEAR + 1)
        for month in range(1, 13)
    ]
    if missing := set(keys) - months.keys():
        raise ValueError(f"Missing monthly closes: {sorted(missing)}")
    return [months[key] for key in keys]


def losing_streaks(month_ends):
    pairs = zip(month_ends, month_ends[1:])
    for falling, group in groupby(pairs, key=lambda pair: pair[1][1] < pair[0][1]):
        if falling:
            run = list(group)
            if len(run) >= 3:
                start = run[0][1][0].isoformat()[:7]
                end, last_close = run[-1][1]
                cumulative = last_close / run[0][0][1] - 1
                yield start, end.isoformat()[:7], len(run), cumulative


def chart(streaks):
    width, zero, plot_width = 930, 755, 485
    low = -max(10, math.ceil(max((-loss * 100 for *_, loss in streaks), default=0) / 10) * 10)
    bottom = 116 + 34 * len(streaks)
    height = bottom + 106

    def x(pct):
        return zero + plot_width * pct / -low

    def text(xx, yy, value, attrs=""):
        return f'<text x="{xx}" y="{yy}" {attrs}>{escape(value)}</text>'

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Nasdaq-100: losing streaks of at least 3 months</title>',
        '<desc id="desc">Chronological horizontal bars labeled with start month, end month, duration, and compounded price return.</desc>',
        f'<rect width="{width}" height="{height}" fill="white"/>',
        '<g fill="#202830" font-family="Arial, sans-serif" font-size="14">',
        text(24, 35, "Nasdaq-100: losing streaks of at least 3 months", 'font-size="24" font-weight="bold"'),
        text(24, 62, f"{FIRST_YEAR}–{LAST_YEAR} · Month-end USD price index · Excludes dividends"),
        text(24, 101, "Start – end (YYYY-MM)", 'font-weight="bold"'),
        text(208, 101, "Months", 'font-weight="bold"'),
        text(270, 101, "Cumulative price return (%)", 'font-weight="bold"'),
    ]
    for tick in range(low, 1, 10):
        xx = x(tick)
        color = "#55606a" if tick == 0 else "#d2dbe2"
        lines.append(f'<path d="M{xx:.2f} 110V{bottom}" stroke="{color}"/>')
        lines.append(text(f"{xx:.2f}", bottom + 22, f"{tick}%", 'text-anchor="middle"'))
    for i, (start, end, duration, loss) in enumerate(streaks):
        yy = 116 + 34 * i
        xx = x(loss * 100)
        color = COLORS[min(duration, 5)]
        label = f"{start} to {end}: {duration} months, {loss:+.2%}"
        lines.extend((
            text(24, yy + 15, f"{start} – {end}"),
            text(234, yy + 15, str(duration), 'text-anchor="middle"'),
            f'<rect x="{xx:.2f}" y="{yy}" width="{zero - xx:.2f}" height="22" fill="{color}">'
            f'<title>{escape(label)}</title></rect>',
            text(zero + 14, yy + 15, f"{loss:+.2%}"),
        ))
    for n, label, xx in ((3, "3 months", 24), (4, "4 months", 145), (5, "5+ months", 266)):
        lines.append(f'<rect x="{xx}" y="{bottom + 39}" width="14" height="14" fill="{COLORS[n]}"/>')
        lines.append(text(xx + 21, bottom + 51, label))
    lines.append(text(24, bottom + 82, "A flat or rising month ends a streak. Longer streaks are not split into shorter ones."))
    return "\n".join(lines + ["</g></svg>"]) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    streaks = list(losing_streaks(read_month_ends(args.input)))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(chart(streaks))
    print(f"{len(streaks)} streaks written to {args.output}")


if __name__ == "__main__":
    main()