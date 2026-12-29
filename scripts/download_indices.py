"""Download 1996-2026 daily PRICE index closes for S&P 500 and Nasdaq-100.
Run in your own authorized network environment; no market data is fabricated.
"""
from pathlib import Path
import pandas as pd
import yfinance as yf

START = '1996-01-01'
END_EXCLUSIVE = '2026-12-25'
OUT = Path('data/market')
OUT.mkdir(parents=True, exist_ok=True)

for name, symbol in [('SP500', '^GSPC'), ('NASDAQ100', '^NDX')]:
    data = yf.Ticker(symbol).history(start=START, end=END_EXCLUSIVE,
                                      interval='1d', auto_adjust=False)
    if data.empty or 'Close' not in data:
        raise RuntimeError(f'{symbol}: no closing prices returned')
    close = data[['Close']].dropna().rename(columns={'Close': 'close'})
    close.index = pd.to_datetime(close.index).tz_localize(None).normalize()
    close.index.name = 'date'
    if close.index.min() > pd.Timestamp('1996-01-15'):
        raise RuntimeError(f'{symbol}: historical coverage begins too late: {close.index.min()}')
    if close.index.has_duplicates or (close['close'] <= 0).any():
        raise RuntimeError(f'{symbol}: invalid dates or prices')
    filename = OUT / f'{name}_daily.csv'
    close.to_csv(filename, float_format='%.6f')
    print(f'{symbol}: {len(close)} rows, {close.index.min().date()} through '
          f'{close.index.max().date()} -> {filename}')
print('Price indices exclude dividend reinvestment. Check source licensing before redistribution.')
