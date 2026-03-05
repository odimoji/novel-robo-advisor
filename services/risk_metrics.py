import pandas as pd
import numpy as np
import yfinance as yf

def calculate_risk_metrics(tickers, portfolio_df, start_date='2013-01-01', end_date='2023-01-01', confidence_level=0.95):
    # Download historical price data
    data = yf.download(tickers, start=start_date, end=end_date)['Close']
    daily_returns = data.pct_change().dropna()

    # Calculate weights from portfolio_df if provided
    if portfolio_df is not None:
        portfolio_df['Value'] = portfolio_df['Shares'] * portfolio_df['Latest Price ($)']
        total_value = portfolio_df['Value'].sum()
        weights_dict = dict(zip(portfolio_df['Ticker'], portfolio_df['Value'] / total_value))
        aligned_weights = np.array([weights_dict[ticker] for ticker in daily_returns.columns])
    else:
        # Equal weight if no portfolio_df provided
        aligned_weights = np.ones(len(tickers)) / len(tickers)

    # Compute portfolio return series
    portfolio_returns = daily_returns.dot(aligned_weights)

    # Calculate risk metrics
    var = np.percentile(portfolio_returns, 100 * (1 - confidence_level))
    cvar = portfolio_returns[portfolio_returns <= var].mean()
    best_return = portfolio_returns.max()
    worst_return = portfolio_returns.min()


    if total_value:
        return {
            'var ($)': float(round(var * total_value, 2)),
            'cvar ($)': float(round(cvar * total_value, 2)),
            'worst ($)': float(round(worst_return * total_value, 2)),
            'best ($)': float(round(best_return * total_value, 2))
        }
    else:
        return {
            'var (%)': float(round(var * 100, 2)),
            'cvar (%)': float(round(cvar * 100, 2)),
            'worst Return (%)': float(round(worst_return * 100, 2)),
            'best Return (%)': float(round(best_return * 100, 2))
        }

