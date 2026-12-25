"""Compare local index closes at year-end and write a review-only SVG."""
import argparse
import csv
from datetime import date, datetime
import math
from pathlib import Path
from statistics import mean, stdev
from xml.sax.saxutils import escape

BASE, END = 1995, 2025
YEARS = range(BASE + 1, END + 1)
SPECS = {
    "Nasdaq-100": ("NASDAQ100.csv", "observation_date", "NASDAQ100", "%Y-%m-%d"),
    "S&P 500": ("SPX_History.csv", "DATE", "SPX", "%m/%d/%Y"),
}


def read_closes(path, date_key, close_key, date_format, as_of):
    closes = {}
    ytd = {}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            day = datetime.strptime(row[date_key].strip(), date_format).date()
            text = row[close_key].strip()
            historical = BASE <= day.year <= END and day.month == 12
            current = day.year == END + 1 and day <= as_of
            if not (historical or current) or text in ("", "."):
                continue
            close = float(text)
            if day in seen or not math.isfinite(close) or close <= 0:
                raise ValueError(f"{path}: invalid or duplicate close for {day}")
            seen.add(day)
            if current:
                ytd[day] = close
            elif day.year not in closes or day > closes[day.year][0]:
                closes[day.year] = day, close
    if missing := set(range(BASE, END + 1)) - closes.keys():
        raise ValueError(f"{path}: missing December closes for {sorted(missing)}")
    return closes, ytd


def measure(closes):
    returns = {year: closes[year][1] / closes[year - 1][1] - 1 for year in YEARS}
    peak = BASE
    drawdown = (0.0, BASE, BASE)
    for year in YEARS:
        if closes[year][1] > closes[peak][1]:
            peak = year
        loss = closes[year][1] / closes[peak][1] - 1
        if loss < drawdown[0]:
            drawdown = loss, peak, year
    cagr = (closes[END][1] / closes[BASE][1]) ** (1 / len(YEARS)) - 1
    if not math.isclose(math.prod(1 + r for r in returns.values()), (1 + cagr) ** len(YEARS)):
        raise ValueError("Compounding check failed")
    return returns, cagr, drawdown


def plot(returns, mismatches, cutoff, selected=None):
    colors = dict(zip(SPECS, ("#2456a6", "#b65120")))
    names = [selected] if selected else list(returns)
    if "S&P 500" not in names:
        mismatches = set()
    affected = {y for y in YEARS if y in mismatches or y - 1 in mismatches}
    title = f"{selected} price returns" if selected else "Nasdaq-100 and S&P 500 price returns"
    values = [r for result in returns.values() for r in result.values()]
    low = min(-50, math.floor(min(values) * 4) * 25)
    high = max(50, math.ceil(max(values) * 4) * 25)

    def ypos(percent):
        return 95 + (high - percent) * 360 / (high - low)

    footnote = (
        "* SPX returns use a different year-end observation date in "
        + ", ".join(str(y) for y in sorted(mismatches))
        + "."
        if mismatches
        else ""
    )
    ytd_note = f"{cutoff.year} YTD through {cutoff.isoformat()} (common close); excluded from full-year statistics."
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1340 574" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        '<desc id="desc">' + escape(f"Annual price return bars for {BASE + 1}–{END}. {ytd_note} {footnote}") + '</desc>',
        '<rect width="1340" height="574" fill="white"/>',
        '<g font-family="Arial, sans-serif" fill="#222">',
        f'<text x="64" y="35" font-size="24" font-weight="bold">{escape(title)}, {BASE + 1}–{END} and {cutoff.year} YTD</text>',
        '<text x="64" y="58" font-size="14">USD price indexes, excluding dividends · Local data, for review</text>',
        '<rect x="1240" y="95" width="70" height="360" fill="#eef2f6"/>',
        '<text x="64" y="82" font-size="12">Price return (%)</text>',
        '<text x="1210" y="506" text-anchor="end" font-size="12">Year</text>',
    ]
    for tick in range(low, high + 1, 25):
        y = ypos(tick)
        color = "#444" if tick == 0 else "#ddd"
        out.append(f'<path d="M64 {y:.2f}H1310" stroke="{color}"/>')
        out.append(f'<text x="58" y="{y + 4:.2f}" text-anchor="end" font-size="12">{tick}%</text>')
    for i, year in enumerate([*YEARS, cutoff.year]):
        partial = year == cutoff.year
        x = 1260 if partial else 68 + i * 39
        for j, name in enumerate(names):
            value = returns[name][year] * 100
            y = ypos(value)
            opacity = ' opacity="0.55"' if name == "S&P 500" and year in affected else ""
            bar_x = x + 3 if selected else x + j * 15
            width = 22 if selected else 13
            suffix = f" YTD through {cutoff.isoformat()}" if partial else ""
            label = escape(f"{name} {year}{suffix}: {value:+.4f}%")
            out.append(
                f'<rect x="{bar_x}" y="{min(y, ypos(0)):.2f}" width="{width}" '
                f'height="{abs(y - ypos(0)):.4f}" fill="{colors[name]}"{opacity}>'
                f'<title>{label}</title></rect>'
            )
        mark = " YTD" if partial else "*" if year in affected else ""
        out.append(f'<text x="{x + 14}" y="476" text-anchor="middle" font-size="11">{year}{mark}</text>')
    for j, name in enumerate(names):
        x = 64 + j * 155
        out.append(f'<rect x="{x}" y="494" width="14" height="14" fill="{colors[name]}"/>')
        out.append(f'<text x="{x + 21}" y="506" font-size="14">{escape(name)}</text>')
    out.append(f'<text x="64" y="533" font-size="13">{escape(ytd_note)}</text>')
    out.append(f'<text x="64" y="554" font-size="13">{escape(footnote)}</text>')
    return "\n".join(out + ["</g></svg>"]) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("chart", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--index", choices=("ndx", "spx"), help="Draw one index instead of both")
    args = parser.parse_args()
    if args.as_of.year != END + 1:
        parser.error(f"--as-of must fall in {END + 1}")
    datasets = {
        label: read_closes(args.data_dir / file, date_key, close, fmt, args.as_of)
        for label, (file, date_key, close, fmt) in SPECS.items()
    }
    names = list(datasets)
    closes = {label: data[0] for label, data in datasets.items()}
    ytd_closes = {label: data[1] for label, data in datasets.items()}
    common = set(ytd_closes[names[0]]).intersection(ytd_closes[names[1]])
    if not common:
        raise ValueError("No common YTD close date")
    cutoff = max(common)
    mismatches = {
        year
        for year in range(BASE, END + 1)
        if closes[names[0]][year][0] != closes[names[1]][year][0]
    }
    for year in sorted(mismatches):
        print(f"Date mismatch {year}:", *(closes[name][year][0] for name in names))
    all_returns = {}
    for name in names:
        returns, cagr, (drawdown, peak, trough) = measure(closes[name])
        all_returns[name] = returns
        best, worst = max(returns, key=returns.get), min(returns, key=returns.get)
        print(name)
        print(
            f"up={sum(r > 0 for r in returns.values())} "
            f"down={sum(r < 0 for r in returns.values())} "
            f"flat={sum(r == 0 for r in returns.values())}"
        )
        print(f"best={best} {returns[best]:+.6%}; worst={worst} {returns[worst]:+.6%}")
        print(f"mean={mean(returns.values()):.6%}; CAGR={cagr:.6%}; sample SD={stdev(returns.values()):.6%}")
        print(f"year-end drawdown={drawdown:.6%} ({peak}-{trough})")
    left, right = (all_returns[name] for name in names)
    print("Both up:", sum(left[y] > 0 and right[y] > 0 for y in YEARS))
    print("Both down:", sum(left[y] < 0 and right[y] < 0 for y in YEARS))
    print("Nasdaq-100 ahead:", sum(left[y] > right[y] for y in YEARS))
    print(f"{cutoff.year} YTD through {cutoff}:")
    for name in names:
        ytd_close = ytd_closes[name][cutoff]
        previous_close = closes[name][END][1]
        ytd_return = ytd_close / previous_close - 1
        all_returns[name][cutoff.year] = ytd_return
        print(f"{name}: {previous_close:.2f} -> {ytd_close:.2f}; {ytd_return:+.6%}")
    args.chart.parent.mkdir(parents=True, exist_ok=True)
    with args.chart.open("x", encoding="utf-8") as file:
        selected = dict(zip(("ndx", "spx"), SPECS)).get(args.index)
        file.write(plot(all_returns, mismatches, cutoff, selected))
    print("Chart:", args.chart)


if __name__ == "__main__":
    main()