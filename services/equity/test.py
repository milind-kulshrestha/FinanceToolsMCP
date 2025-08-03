from openbb import obb

def get_historical_data():
    # Example: Retrieve daily historical prices for Apple Inc. (AAPL)
    result = obb.equity.price.historical(
        symbol="AAPL",              # Ticker symbol
        start_date="2025-07-30",    # Start date (YYYY-MM-DD)
        end_date="2025-08-01",      # End date (YYYY-MM-DD)
        interval="1d",              # Data interval (e.g., "1d", "1wk", "1mo")
        adjusted=True,              # Use adjusted prices if available
        currency="USD",             # Output currency
        prepost=True,               # Include pre/post-market data (if supported)
        provider="fmp"         # Data provider (e.g., "yfinance", "fmp", "polygon")
    )

    df = result.to_df()
    print(df)
    return df
get_historical_data()