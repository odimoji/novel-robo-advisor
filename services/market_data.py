import pandas as pd
import yfinance as yf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import random
from flask import send_file
import numpy as np

from pypfopt.efficient_frontier import EfficientFrontier
from pypfopt import risk_models, expected_returns
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

TIERED_TICKERS = {
    "Tier 1: Blue-Chip Stocks": {
        "AAPL": "Apple",
        "MSFT": "Microsoft",
        "GOOGL": "Alphabet",
        "AMZN": "Amazon",
        "META": "Meta"
    },
    "Tier 2: Growth/Tech Stocks": {
        "TSLA": "Tesla",
        "NVDA": "NVIDIA",
        "NFLX": "Netflix",
        "INTC": "Intel",
        "AMD": "AMD"
    },
    "Tier 3: ETFs & Diversifiers": {
        "SPY": "S&P 500 ETF",
        "QQQ": "Nasdaq-100 ETF",
        "VTI": "Total Market ETF",
        "IWM": "Russell 2000 ETF",
        "ARKK": "ARK Innovation ETF"
    }
}



def fetch_market_data(tickers, start_date, end_date, portfolio_val):
    """
    Fetches market data, calculates optimized portfolio allocation, and returns a DataFrame.

    Parameters:
    - tickers (list): List of stock tickers to analyze.
    - start_date (str): Start date for fetching historical data.
    - end_date (str): End date for fetching historical data.
    - portfolio_val (float): Total portfolio value for allocation.

    Returns:
    - pd.DataFrame: Portfolio allocation details (Company, Ticker, Shares, Latest Price).
    - float: Remaining funds after allocation.
    """

    print("\n🔄 Fetching stock data from Yahoo Finance...\n")

    try:
        data = yf.download(tickers, start=start_date, end=end_date)["Close"]
    except Exception as e:
        print(f"❌ Error fetching stock data: {e}")
        return None, None

    if data.empty:
        print("⚠️ No stock data retrieved. Please check tickers or date range.")
        return None, None

    # Handle missing data (drop NaNs)
    data.dropna(axis=0, inplace=True)

    print("✅ Stock data retrieved successfully!\n")
    # Compute expected returns & risk
    mu = expected_returns.mean_historical_return(data)
    S = risk_models.sample_cov(data)

    print("Expected Returns (mu):\n", mu)
    print("\nRisk (Covariance Matrix S):\n", S)

    # Optimize Portfolio (Max Sharpe Ratio)
    ef = EfficientFrontier(mu, S)
    weights = ef.max_sharpe()
    cleaned_weights = ef.clean_weights()
    print ("\nweights for each stock:\n", cleaned_weights)

    print("Portfolio Performance:\n", end="\n")
    performance = ef.portfolio_performance(verbose=True) #Outputs the expected return, risk (volatility), and Sharpe ratio


    print("📈 Portfolio optimized using the Maximum Sharpe Ratio method.\n")

        # Convert cleaned weights to numpy array
    weight_array = np.array([cleaned_weights.get(ticker, 0) for ticker in mu.index])

    # Compute expected portfolio return
    expected_portfolio_return = np.dot(weight_array, mu)

    # Compute portfolio variance (as a %)
    portfolio_variance = np.dot(weight_array.T, np.dot(S, weight_array))

    print(f"📈 Final Portfolio Expected Return: {round(expected_portfolio_return * 100, 2)}%")
    print(f"📉 Final Portfolio Variance: {round(portfolio_variance * 100, 2)}%")

    # Allocate discrete shares
    latest_prices = get_latest_prices(data)

    try:
        da = DiscreteAllocation(cleaned_weights, latest_prices, total_portfolio_value=portfolio_val)
        allocation, leftover = da.lp_portfolio()
    except Exception as e:
        print(f"❌ Error in allocation: {e}")
        return None, None
    

    # Fetch latest stock prices
    def get_latest_stock_price(symbol):
        try:
            return yf.Ticker(symbol).history(period="1d")["Close"].iloc[-1]
        except:
            return None  # Return None if price cannot be retrieved

    # Fetch company names
    def get_company_name(symbol):
        try:
            return yf.Ticker(symbol).info.get("longName", symbol)  # Use ticker as fallback
        except:
            return symbol

    # Construct DataFrame
    portfolio_df = pd.DataFrame({
        "Company Name": [get_company_name(symbol) for symbol in allocation],
        "Ticker": list(allocation.keys()),
        "Shares": [allocation.get(symbol) for symbol in allocation],
        "Latest Price ($)": [get_latest_stock_price(symbol) for symbol in allocation]
    
    })

    print("\nFinal Portfolio DataFrame:\n", portfolio_df)

    return portfolio_df, leftover

def generate_pie_chart(df):
    """
    Reads the portfolio CSV file and generates a pie chart.
    Saves the chart as 'static/portfolio_pie.png'.
    """
    try:
    

        # Calculate total portfolio value
        Portfolio_val = sum(df['Latest Price ($)'] * df['Shares'])
        Portfolio_val = round(Portfolio_val, 2)

        # Stock allocation
        stock_tickers = df['Ticker'].values
        sizes = df['Latest Price ($)'] * df['Shares']

        # Explode effect on a random slice
        explode = [0] * len(df)
        explode[random.randint(0, len(df) - 1)] = 0.2

        # Create pie chart
        fig, ax = plt.subplots(figsize=(10, 10))
        ax.pie(sizes, explode=explode, labels=stock_tickers, shadow=True, 
               startangle=360, autopct='%.2f%%')

        # Set title
        ax.set_title('Portfolio Allocation', fontsize=20, color='Purple')

        # Save the figure
        chart_path = "static/portfolio_pie.png"
        plt.savefig(chart_path)
        plt.close()

        return chart_path  # Return path to the saved image
    except Exception as e:
        print(f"Error generating pie chart: {e}")
        return None

if __name__ == "__main__":

    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    portfolio_val = value()
    start_date = "2023-02-17"
    end_date = "2025-02-17"

    portfolio_df, remaining_funds = fetch_market_data(tickers, start_date, end_date, portfolio_val)

    if portfolio_df is not None:
        print("\n🔹 Optimized Portfolio Allocation:")
        print(portfolio_df.to_string(index=False))  # Print without index for better readability

        print(f"\n💵 Funds remaining after allocation: ${remaining_funds:.2f}")

        # Save the portfolio to a CSV file
        portfolio_df.to_csv("portfolio_allocation.csv", index=False)
        print("\n✅ Portfolio has been saved as 'portfolio_allocation.csv'.")
    else:
        print("\n⚠️ Portfolio optimization failed. Please check inputs and try again.")
