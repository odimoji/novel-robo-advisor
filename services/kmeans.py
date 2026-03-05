import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
import yfinance as yf

def generate_kmeans_portfolio(tickers, start_date, end_date, budget):
    # Fetch stock data
    data = yf.download(tickers, start=start_date, end=end_date, auto_adjust=False)
    data = data['Close']

    # Calculate daily returns
    daily_returns = data.pct_change()

    # Calculate annualized mean returns and variances
    annual_mean_returns = daily_returns.mean() * 252
    annual_return_variance = daily_returns.var() * 252

    # Create DataFrame
    df = pd.DataFrame({
        'stock_symbols': annual_mean_returns.index,
        'variances': annual_return_variance.values,
        'returns': annual_mean_returns.values
    })

    #  Remove stocks with variance > 100% as initial filter
    df = df[df['variances'] <= 1.0]

    if df.empty or len(df) < 2:
        print("⚠️ Not enough stocks available after initial filtering.")
        return None, None

    # Cluster based ONLY on variance
    X = df[['variances']].values
    num_clusters = min(4, len(df))

    kmeans = KMeans(n_clusters=num_clusters, random_state=0, n_init='auto')
    kmeans.fit(X)
    df['cluster_labels'] = kmeans.labels_

    # Select highest-returning stock from each cluster under the risk threshold
    selected_stocks = []
    variance_threshold = 0.70

    for cluster in range(num_clusters):
        cluster_df = df[(df['cluster_labels'] == cluster) & (df['variances'] <= variance_threshold)]
        if not cluster_df.empty:
            top_stock = cluster_df.loc[cluster_df['returns'].idxmax()]
            selected_stocks.append(top_stock['stock_symbols'])
        else:
            print(f"⚠️ No eligible stock found in cluster {cluster} under variance threshold.")

    if not selected_stocks:
        print("⚠️ No eligible stocks found after filtering by clusters and variance threshold.")
        return None, None

    # Calculate portfolio metrics: expected return and variance
    selected_data = data[selected_stocks].dropna()
    selected_returns = selected_data.pct_change().dropna()
    mu_selected = selected_returns.mean() * 252
    cov_matrix_selected = selected_returns.cov() * 252

    weights = np.array([1/len(selected_stocks)] * len(selected_stocks))  # Equal weights

    expected_portfolio_return = np.dot(weights, mu_selected)
    expected_portfolio_variance = np.dot(weights.T, np.dot(cov_matrix_selected, weights))

    print(f"📈 Final Portfolio Expected Return: {round(expected_portfolio_return * 100, 2)}%")
    print(f"📉 Final Portfolio Variance: {round(expected_portfolio_variance * 100, 2)}%")

    # Allocate budget equally among selected stocks
    portfolio_data = []
    budget_per_stock = budget / len(selected_stocks)
    leftover = budget

    for stock in selected_stocks:
        ticker = yf.Ticker(stock)
        try:
            latest_price = ticker.history(period='1d')['Close'].iloc[-1]
        except IndexError:
            continue

        company_name = ticker.info.get('longName', 'Unknown')
        shares = int(budget_per_stock // latest_price)
        invested_amount = shares * latest_price
        leftover -= invested_amount

        portfolio_data.append({
            "Company Name": company_name,
            "Ticker": stock,
            "Shares": shares,
            "Latest Price ($)": round(latest_price, 2)
        })

    portfolio_df = pd.DataFrame(portfolio_data)
    return portfolio_df, leftover
