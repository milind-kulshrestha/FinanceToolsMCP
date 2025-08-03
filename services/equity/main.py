"""
Equity MCP Service
Provides stock market data, fundamentals, company analysis, and earnings information.
"""
import os
import asyncio
import logging
from fastmcp import FastMCP, Context
from datetime import datetime, timedelta
from openbb import obb
from typing import Dict, Any, List, Optional

# Service configuration
SERVICE_NAME = os.getenv("SERVICE_NAME", "equity-service")
SERVICE_PORT = int(os.getenv("SERVICE_PORT", 8001))

# Initialize service
mcp = FastMCP(SERVICE_NAME)

# Stock price data
@mcp.tool
async def get_stock_price(ticker: str, start_date: str = None, end_date: str = None, interval: str = "1d", ctx: Context = None) -> dict:
    """Get current/historical stock prices.
    
    Args:
        ticker: Stock ticker symbol
        start_date: Start date in YYYY-MM-DD format (default: depends on end_date/period)
        end_date: End date in YYYY-MM-DD format (default: today)
        interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)
    
    Returns:
        Historical price data for the specified ticker
    """
    if ctx:
        await ctx.info(f"Fetching stock price data for {ticker}")
        
    # Provider fallback implementation
    providers = ["yfinance", "fmp", "polygon"]
    
    for provider in providers:
        try:
            if ctx:
                await ctx.info(f"Trying provider: {provider}")
            # Set default end_date to today if not provided
            if end_date is None:
                end_date = datetime.now().strftime('%Y-%m-%d')
            # If start_date is not provided but end_date is, default to 1 week of data
            if start_date is None:
                start_date = (datetime.strptime(end_date, '%Y-%m-%d') - timedelta(days=7)).strftime('%Y-%m-%d')
            if ctx:
                await ctx.info(f"Fetching data from {start_date} to {end_date} with interval {interval}")
            # Prepare argument dictionary for logging
            call_args = {
                'symbol': ticker,
                'start_date': start_date,
                'end_date': end_date,
                'interval': interval,
                'adjusted': True,
                'provider': provider
            }
            result = await asyncio.to_thread(
                obb.equity.price.historical,
                **call_args
            )
            return result.model_dump()
        except Exception as e:
            # Log full argument set and exception for debugging
            error_msg = f"Provider {provider} failed with args {call_args}: {e}"
            if ctx:
                await ctx.warning(error_msg)
            else:
                print(error_msg)
            continue
    # If all providers fail
    error_msg = f"All providers failed to retrieve stock price data for {ticker}"
    if ctx:
        await ctx.error(error_msg)
    return {"error": error_msg}
    
# Company information
@mcp.tool
async def get_analyst_consensus(ticker: str, ctx: Context = None) -> dict:
    """Get analyst consensus estimates for a stock.
    
    Args:
        ticker: Stock ticker symbol
    
    Returns:
        Analyst consensus estimates including target price, recommendations, and ratings
    """
    if ctx:
        await ctx.info(f"Fetching analyst consensus for {ticker}")
        
    # Provider fallback implementation
    providers = ["fmp", "polygon", "intrinio"]
    
    for provider in providers:
        try:
            if ctx:
                await ctx.info(f"Trying provider: {provider}")
                
            result = await asyncio.to_thread(
                obb.equity.estimates.consensus,
                symbol=ticker,
                provider=provider
            )
            return result.model_dump()
        except Exception as e:
            if ctx:
                await ctx.warning(f"Provider {provider} failed for consensus data: {e}")
            continue
    
    # If all providers fail
    error_msg = f"All providers failed to retrieve analyst consensus for {ticker}"
    if ctx:
        await ctx.error(error_msg)
    return {"error": error_msg}
    
# Financial statements
@mcp.tool
async def get_income_statement(ticker: str, period: str = "annual", quarter: int = 0, fiscal_year: int = None, limit: int = 5, offset: int = 0, growth: bool = False, trailing: bool = False, ctx: Context = None) -> dict:
    """Get company income statement.
    
    Args:
        ticker: Stock ticker symbol
        period: Time period, options: ['annual', 'quarterly', 'trailing']
        quarter: Quarter (0, 1, 2, or 3), where 0 means all quarters
        fiscal_year: Fiscal year
        limit: Number of statements to return
        offset: Number of statements to skip
        growth: Whether to return data as growth rates
        trailing: Whether to return trailing twelve months (TTM) data
    
    Returns:
        Income statement data
    """
    if ctx:
        await ctx.info(f"Fetching income statement for {ticker}")
        
    # Provider fallback implementation
    providers = ["fmp", "polygon", "intrinio"]
    
    for provider in providers:
        try:
            if ctx:
                await ctx.info(f"Trying provider: {provider}")
                
            result = await asyncio.to_thread(
                obb.equity.fundamental.income,  # Correct function name per documentation
                symbol=ticker,                 # Use named parameter 'symbol' 
                period=period, 
                quarter=quarter,
                fiscal_year=fiscal_year,
                limit=limit,
                offset=offset,
                growth=growth,
                trailing=trailing,
                provider=provider
            )
            return result.model_dump()
        except Exception as e:
            if ctx:
                await ctx.warning(f"Provider {provider} failed: {e}")
            continue
    
    # If all providers fail
    error_msg = f"All providers failed to retrieve income statement for {ticker}"
    if ctx:
        await ctx.error(error_msg)
    return {"error": error_msg}
            
@mcp.tool
async def get_balance_sheet(ticker: str, period: str = "annual", quarter: int = 0, fiscal_year: int = None, limit: int = 5, offset: int = 0, growth: bool = False, trailing: bool = False, ctx: Context = None) -> dict:
    """Get company balance sheet.
    
    Args:
        ticker: Stock ticker symbol
        period: Time period, options: ['annual', 'quarterly', 'trailing']
        quarter: Quarter (0, 1, 2, or 3), where 0 means all quarters
        fiscal_year: Fiscal year
        limit: Number of statements to return
        offset: Number of statements to skip
        growth: Whether to return data as growth rates
        trailing: Whether to return trailing twelve months (TTM) data
    
    Returns:
        Balance sheet data
    """
    if ctx:
        await ctx.info(f"Fetching balance sheet for {ticker}")
        
    # Provider fallback implementation
    providers = ["fmp", "polygon", "intrinio"]
    
    for provider in providers:
        try:
            if ctx:
                await ctx.info(f"Trying provider: {provider}")
                
            result = await asyncio.to_thread(
                obb.equity.fundamental.balance,  # Correct function name per documentation
                symbol=ticker,                  # Use named parameter 'symbol'
                period=period, 
                quarter=quarter,
                fiscal_year=fiscal_year,
                limit=limit,
                offset=offset,
                growth=growth,
                trailing=trailing,
                provider=provider
            )
            return result.model_dump()
        except Exception as e:
            if ctx:
                await ctx.warning(f"Provider {provider} failed: {e}")
            continue
    
    # If all providers fail
    error_msg = f"All providers failed to retrieve balance sheet for {ticker}"
    if ctx:
        await ctx.error(error_msg)
    return {"error": error_msg}
            
@mcp.tool
async def get_cash_flow(ticker: str, period: str = "annual", quarter: int = 0, fiscal_year: int = None, limit: int = 5, offset: int = 0, growth: bool = False, trailing: bool = False, ctx: Context = None) -> dict:
    """Get company cash flow statement.
    
    Args:
        ticker: Stock ticker symbol
        period: Time period, options: ['annual', 'quarterly', 'trailing']
        quarter: Quarter (0, 1, 2, or 3), where 0 means all quarters
        fiscal_year: Fiscal year
        limit: Number of statements to return
        offset: Number of statements to skip
        growth: Whether to return data as growth rates
        trailing: Whether to return trailing twelve months (TTM) data
    
    Returns:
        Cash flow statement data
    """
    if ctx:
        await ctx.info(f"Fetching cash flow statement for {ticker}")
        
    # Provider fallback implementation
    providers = ["fmp", "polygon", "intrinio"]
    
    for provider in providers:
        try:
            if ctx:
                await ctx.info(f"Trying provider: {provider}")
                
            result = await asyncio.to_thread(
                obb.equity.fundamental.cash,  # Correct function name per documentation
                symbol=ticker,                # Use named parameter 'symbol'
                period=period, 
                quarter=quarter,
                fiscal_year=fiscal_year,
                limit=limit,
                offset=offset,
                growth=growth,
                trailing=trailing,
                provider=provider
            )
            return result.model_dump()
        except Exception as e:
            if ctx:
                await ctx.warning(f"Provider {provider} failed: {e}")
            continue
    
    # If all providers fail
    error_msg = f"All providers failed to retrieve cash flow statement for {ticker}"
    if ctx:
        await ctx.error(error_msg)
    return {"error": error_msg}
    
# Company discovery
@mcp.tool
async def get_filings(ticker: str, form_type: str = None, start_date: str = None, end_date: str = None, limit: int = 20, offset: int = 0, ctx: Context = None) -> dict:
    """Get SEC filings for a company.
    
    Args:
        ticker: Stock ticker symbol
        form_type: Type of SEC form (e.g., '10-K', '10-Q', '8-K', etc.)
        start_date: Start date for filings in YYYY-MM-DD format
        end_date: End date for filings in YYYY-MM-DD format
        limit: Maximum number of filings to return
        offset: Number of filings to skip
    
    Returns:
        SEC filings data matching the criteria
    """
    if ctx:
        await ctx.info(f"Fetching SEC filings for {ticker}")
        
    # Provider fallback implementation
    providers = ["fmp", "sec", "polygon", "intrinio"]
    
    for provider in providers:
        try:
            if ctx:
                await ctx.info(f"Trying provider: {provider}")
                
            result = await asyncio.to_thread(
                obb.equity.fundamental.filings,
                symbol=ticker,
                form_type=form_type,
                start_date=start_date,
                end_date=end_date,
                limit=limit,
                offset=offset,
                provider=provider
            )
            return result.model_dump()
        except Exception as e:
            if ctx:
                await ctx.warning(f"Provider {provider} failed for filings data: {e}")
            continue
    
    # If all providers fail
    error_msg = f"All providers failed to retrieve SEC filings for {ticker}"
    if ctx:
        await ctx.error(error_msg)
    return {"error": error_msg}

