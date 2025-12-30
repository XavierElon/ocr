#!/usr/bin/env python3
"""
Simple HTTP server to serve test images from backend/assets.
This allows testing with local files via URL.

Usage:
    python serve_assets.py
    
Then use: http://localhost:8000/test1.jpg
"""

import http.server
import socketserver
import os
from pathlib import Path

# Get the assets directory
assets_dir = Path(__file__).parent.parent / "backend" / "assets"

if not assets_dir.exists():
    print(f"❌ Assets directory not found: {assets_dir}")
    exit(1)

PORT = 8000

class AssetsHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(assets_dir), **kwargs)
    
    def log_message(self, format, *args):
        # Custom log format
        print(f"[{self.log_date_time_string()}] {args[0]}")

if __name__ == "__main__":
    os.chdir(assets_dir)
    
    with socketserver.TCPServer(("", PORT), AssetsHandler) as httpd:
        print(f"🚀 Serving test images from {assets_dir}")
        print(f"📡 Server running at http://localhost:{PORT}/")
        print(f"\nAvailable images:")
        for img in sorted(assets_dir.glob("*.jpg")):
            print(f"  - http://localhost:{PORT}/{img.name}")
        print(f"\nPress Ctrl+C to stop")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Server stopped")

