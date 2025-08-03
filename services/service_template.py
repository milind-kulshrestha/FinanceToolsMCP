"""
Base template for all financial services using FastMCP and OpenBB
"""
from fastmcp import FastMCP
from openbb import obb
import httpx
import asyncio
from fastapi import FastAPI, Request
from datetime import datetime
from typing import Dict, Any, List, Optional
import os
import logging

class FinancialMCPService:
    def __init__(self, name: str, domain: str, port: int):
        self.mcp = FastMCP(name=name)
        self.domain = domain
        self.port = port
        self.app = FastAPI(title=f"{name.title()} MCP Service")
        self.obb = obb
        
        # Configure logging
        logging.basicConfig(
            level=os.getenv("LOG_LEVEL", "INFO"),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        self.logger = logging.getLogger(name)
        
        # Initialize services
        self.setup_api_endpoints()
        self.setup_tools()
        self.setup_resources()
        
    def setup_api_endpoints(self):
        """Setup FastAPI endpoints"""
        
        @self.app.get("/")
        async def root():
            return {
                "service": self.domain,
                "status": "running",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        @self.app.get("/health")
        async def health_check():
            obb_available = True
            try:
                # Simple test to see if OpenBB is working
                self.obb.equity
            except Exception:
                obb_available = False
                
            return {
                "status": "healthy",
                "service": self.domain,
                "timestamp": datetime.utcnow().isoformat(),
                "openbb_status": "connected" if obb_available else "disconnected"
            }
            
        @self.app.get("/tools")
        async def get_tools():
            """Return all available tools for this service"""
            return {
                name: description
                for name, description in self.mcp.get_tools().items()
            }
        
    def setup_tools(self):
        """Register domain-specific tools"""
        # To be implemented by specific services
        pass
        
    def setup_resources(self):
        """Register domain-specific resources"""
        # To be implemented by specific services
        pass
        
    async def run_server(self, host="0.0.0.0"):
        """Start the MCP server"""
        await self.mcp.run(host=host, port=self.port)
