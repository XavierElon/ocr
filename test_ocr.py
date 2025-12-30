#!/usr/bin/env python3
"""
Test script for OCR service with Gemini.
Usage: 
  python test_ocr.py <image_url>
  python test_ocr.py <local_file_path>
  python test_ocr.py --list-assets  # List test images in backend/assets
"""

import asyncio
import sys
import os
from pathlib import Path
from ocr_processor import OcrProcessor

async def test_ocr_with_file(image_path: str):
    """Test the OCR processor with a local file."""
    print(f"Testing OCR with local file: {image_path}\n")
    
    if not os.path.exists(image_path):
        print(f"❌ Error: File not found: {image_path}")
        return None
    
    processor = OcrProcessor()
    
    try:
        # Read the file
        with open(image_path, 'rb') as f:
            image_bytes = f.read()
        
        # Preprocess and extract text for fallback
        image = processor.preprocess_image(image_bytes)
        text = processor.extract_text(image)
        
        print("=== OCR Extracted Text (for reference) ===")
        print(text)
        print("=== End OCR Text ===\n")
        
        # Use Gemini to parse
        result = await processor.parse_receipt_data_with_gemini(image_bytes, text)
        
        print("\n" + "="*50)
        print("OCR RESULT:")
        print("="*50)
        print(f"Vendor: {result.vendor_name}")
        print(f"Total: ${result.total_amount:.2f} {result.currency}")
        print(f"Date: {result.purchase_date}")
        print(f"\nItems ({len(result.items)}):")
        for i, item in enumerate(result.items, 1):
            print(f"  {i}. {item.name}")
            print(f"     Qty: {item.quantity}, Price: ${item.unit_price:.2f}")
        print("="*50)
        
        return result
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

async def test_ocr(image_url: str):
    """Test the OCR processor with a given image URL."""
    print(f"Testing OCR with image: {image_url}\n")
    
    processor = OcrProcessor()
    
    try:
        result = await processor.process_image_url(image_url)
        
        print("\n" + "="*50)
        print("OCR RESULT:")
        print("="*50)
        print(f"Vendor: {result.vendor_name}")
        print(f"Total: ${result.total_amount:.2f} {result.currency}")
        print(f"Date: {result.purchase_date}")
        print(f"\nItems ({len(result.items)}):")
        for i, item in enumerate(result.items, 1):
            print(f"  {i}. {item.name}")
            print(f"     Qty: {item.quantity}, Price: ${item.unit_price:.2f}")
        print("="*50)
        
        return result
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def list_assets():
    """List available test images in backend/assets."""
    assets_dir = Path(__file__).parent.parent / "backend" / "assets"
    
    if not assets_dir.exists():
        print(f"❌ Assets directory not found: {assets_dir}")
        return
    
    image_files = list(assets_dir.glob("*.jpg")) + list(assets_dir.glob("*.png")) + list(assets_dir.glob("*.jpeg"))
    
    if not image_files:
        print(f"❌ No image files found in {assets_dir}")
        return
    
    print(f"Available test images in {assets_dir}:")
    print()
    for i, img_file in enumerate(sorted(image_files), 1):
        print(f"  {i}. {img_file.name}")
        print(f"     Path: {img_file}")
        print(f"     Use: python test_ocr.py {img_file}")
        print()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_ocr.py <image_url_or_path>")
        print("\nOptions:")
        print("  --list-assets              List available test images")
        print("  <image_url>               Test with a URL")
        print("  <local_file_path>         Test with a local file")
        print("\nExamples:")
        print("  python test_ocr.py --list-assets")
        print("  python test_ocr.py ../backend/assets/test1.jpg")
        print("  python test_ocr.py https://example.com/receipt.jpg")
        sys.exit(1)
    
    arg = sys.argv[1]
    
    if arg == "--list-assets":
        list_assets()
    elif os.path.exists(arg) or arg.startswith("../") or arg.startswith("./"):
        # Local file path
        asyncio.run(test_ocr_with_file(arg))
    else:
        # URL
        asyncio.run(test_ocr(arg))

