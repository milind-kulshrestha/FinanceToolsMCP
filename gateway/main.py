"""
MCP Financial Gateway
Main gateway controller for routing MCP requests to domain-specific financial services.
"""
import os
import yaml
import httpx
import logging
import asyncio
from fastmcp import FastMCP, Context
from typing import Dict, Any, List, Optional
from datetime import datetime
from starlette.requests import Request
from starlette.responses import JSONResponse

# Service configuration
SERVICE_NAME = os.getenv("SERVICE_NAME", "financial-gateway")
SERVICE_PORT = int(os.getenv("GATEWAY_PORT", 8000))

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(SERVICE_NAME)

# Initialize FastMCP
mcp = FastMCP(SERVICE_NAME)

# Load gateway configuration
def load_config():
    try:
        with open("config/gateway.yaml", "r") as file:
            return yaml.safe_load(file)
    except Exception as e:
        logger.error(f"Error loading configuration: {str(e)}")
        return {"services": {}, "gateway": {"host": "0.0.0.0", "port": SERVICE_PORT}}
    
config = load_config()
services = config.get("services", {})
gateway_config = config.get("gateway", {})

# Map of service clients
service_clients = {}

@mcp.tool
async def gateway_status(ctx: Context = None) -> dict:
    """Get the status of the financial gateway and its services.
    
    Returns:
        Gateway status information
    """
    if ctx:
        await ctx.info("Checking gateway status")
        
    return {
        "name": SERVICE_NAME,
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat(),
        "services": list(services.keys())
    }

@mcp.tool
async def health_check(ctx: Context = None) -> dict:
    """Check the health status of all connected services.
    
    Returns:
        Health status of the gateway and all services
    """
    if ctx:
        await ctx.info("Checking health of all services")
        
    service_status = {}
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        for service_name, service_info in services.items():
            try:
                if ctx:
                    await ctx.info(f"Checking health of {service_name}")
                    
                health_endpoint = service_info.get("health_endpoint", "/health")
                url = f"{service_info['url']}{health_endpoint}"
                response = await client.get(url)
                
                if response.status_code == 200:
                    service_status[service_name] = "healthy"
                else:
                    service_status[service_name] = f"unhealthy - status {response.status_code}"
                    if ctx:
                        await ctx.warning(f"Service {service_name} returned status code {response.status_code}")
            except Exception as e:
                error_msg = str(e)
                service_status[service_name] = f"unhealthy - {error_msg}"
                if ctx:
                    await ctx.error(f"Failed to connect to {service_name}: {error_msg}")
    
    overall_status = "healthy" if all(v == "healthy" for v in service_status.values()) else "degraded"
    if ctx:
        if overall_status == "healthy":
            await ctx.info("All services are healthy")
        else:
            await ctx.warning("Some services are unhealthy")
            
    return {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "services": service_status
    }

@mcp.custom_route("/health", methods=["GET"])
async def health_endpoint(request: Request) -> JSONResponse:
    """HTTP health endpoint for Docker health checks and monitoring."""
    logger.info("Health check endpoint called via HTTP")
    
    # Start with gateway status
    health_data = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "gateway": "running",
        "services": {}
    }
    
    # Check services health
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            for service_name, service_info in services.items():
                try:
                    health_endpoint = service_info.get("health_endpoint", "/health")
                    url = f"{service_info['url']}{health_endpoint}"
                    response = await client.get(url)
                    
                    if response.status_code == 200:
                        health_data["services"][service_name] = "healthy"
                    else:
                        health_data["services"][service_name] = "degraded"
                        health_data["status"] = "degraded"  # Overall status degraded if any service is degraded
                except Exception:
                    health_data["services"][service_name] = "unavailable"
                    health_data["status"] = "degraded"
    except Exception as e:
        health_data["status"] = "error"
        health_data["error"] = str(e)
    
    return JSONResponse(health_data)

async def setup_service_clients():
    """Initialize FastMCP clients for all services."""
    for service_name, service_info in services.items():
        try:
            # For each service, create a FastMCP client connecting to its SSE endpoint
            service_url = f"{service_info['url']}/sse"
            logger.info(f"Setting up client for {service_name} at {service_url}")
            
            # Store the service URL for later client creation
            service_clients[service_name] = service_url
        except Exception as e:
            logger.error(f"Error setting up client for {service_name}: {str(e)}")

@mcp.tool
async def list_available_tools(ctx: Context = None) -> dict:
    """List all available financial data tools across all services.
    
    Returns:
        Dictionary mapping tool names to descriptions
    """
    if ctx:
        await ctx.info("Gathering tools from all services")
        
    all_tools = {}
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        for service_name, service_info in services.items():
            try:
                if ctx:
                    await ctx.info(f"Fetching tools from {service_name}")
                    
                url = f"{service_info['url']}/tools"
                response = await client.get(url)
                
                if response.status_code == 200:
                    service_tools = response.json()
                    all_tools.update(service_tools)
                    if ctx:
                        await ctx.info(f"Found {len(service_tools)} tools in {service_name}")
                else:
                    if ctx:
                        await ctx.warning(f"Failed to fetch tools from {service_name}: status {response.status_code}")
            except Exception as e:
                error_msg = str(e)
                logger.error(f"Error fetching tools from {service_name}: {error_msg}")
                if ctx:
                    await ctx.error(f"Error fetching tools from {service_name}: {error_msg}")
    
    return all_tools

@mcp.tool
async def list_services(ctx: Context = None) -> dict:
    """List all registered financial data services.
    
    Returns:
        Dictionary of service information
    """
    if ctx:
        await ctx.info("Listing all registered services")
        
    return {
        name: {
            "provider": info.get("provider"),
            "description": info.get("description"),
            "priority": info.get("priority", 99)
        } for name, info in services.items()
    }

# Tool to service mapping
TOOL_SERVICE_MAP = {
    # Equity service tools
    "get_stock_price": "equity-service",
    "get_analyst_consensus": "equity-service",
    "get_income_statement": "equity-service",
    "get_balance_sheet": "equity-service",
    "get_cash_flow": "equity-service",
    "get_filings": "equity-service",
    
    # Add other service tool mappings as needed
    # Economy service tools
    # "get_gdp": "economy-service",
    # "get_inflation": "economy-service",
    
    # Crypto service tools
    # "get_crypto_price": "crypto-service",
    
    # ETF service tools
    # "get_etf_holdings": "etf-service",
}

# Dynamic router for all service calls
@mcp.tool("*")
async def dynamic_route(tool_name: str, params: dict = None, ctx: Context = None) -> dict:
    """Dynamic router that forwards requests to the appropriate service.
    
    Args:
        tool_name: Name of the tool to call
        params: Parameters to pass to the tool
        ctx: Optional context for logging
    
    Returns:
        Response from the service or error message
    """
    if ctx:
        await ctx.info(f"Routing request for tool: {tool_name} with params: {params}")
    
    # Default to params being an empty dict if None
    params = params or {}
    
    # Get the service for this tool
    service_name = TOOL_SERVICE_MAP.get(tool_name)
    if not service_name:
        error_msg = f"Unknown tool: {tool_name}"
        if ctx:
            await ctx.error(error_msg)
        return {"error": error_msg}
    
    from fastmcp import Client
    
    try:
        # Get service URL
        service_url = service_clients.get(service_name)
        if not service_url:
            error_msg = f"{service_name} not available"
            if ctx:
                await ctx.error(error_msg)
            return {"error": error_msg}
            
        # Forward the request to the appropriate service
        async with Client(service_url) as client:
            if ctx:
                await ctx.info(f"Forwarding request to {service_name}")
            return await client.call_tool(tool_name, params)
    except Exception as e:
        error_msg = f"Failed to call {tool_name}: {str(e)}"
        if ctx:
            await ctx.error(error_msg)
        return {"error": error_msg}

# Initialize service clients and run server
if __name__ == "__main__":
    print(f"Starting {SERVICE_NAME} on port {SERVICE_PORT}...")
    
    # Set up service clients before starting
    asyncio.run(setup_service_clients())
    
    # Run the server with HTTP transport to expose REST endpoints for health checks
    mcp.run(transport="http", host="0.0.0.0", port=SERVICE_PORT)
