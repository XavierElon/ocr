import pytesseract
from PIL import Image
import cv2
import numpy as np
import httpx
import re
import os
from typing import Optional
from datetime import datetime
from models import OcrRequest, OcrResponse, OcrItem
import google.generativeai as genai
import json
from dotenv import load_dotenv

load_dotenv()

class OcrProcessor:
    def __init__(self):
        # Get API key from environment variable (now loaded from .env)
        api_key = os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')
        
        if api_key:
            genai.configure(api_key=api_key)
            self.gemini_model = genai.GenerativeModel('gemini-1.5-flash')
            print("✅ Gemini AI initialized")
        else:
            self.gemini_model = None
            print("⚠️  Warning: GOOGLE_API_KEY not found in .env file. AI parsing disabled.")
    
    async def download_image(self, image_url: str) -> bytes:
        async with httpx.AsyncClient() as client:
            response = await client.get(image_url)
            response.raise_for_status()
            return response.content
        
    def preprocess_image(self, image_bytes: bytes) -> Image.Image:
        """
        Preprocess image to improve OCR accuracy.
        """
        # Convert bytes to numpy array - FIXED TYPO: frombuffer not frombuffer
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise ValueError("Failed to decode image. Invalid image format.")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding - makes black text on white background
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Convert back to PIL Image
        pil_image = Image.fromarray(thresh)
        return pil_image
    
    def extract_text(self, image: Image.Image) -> str:
        """
        Extract text from image using Tesseract.
        """
        # Try with different OCR configurations for better results
        # PSM 6 = Assume uniform block of text
        # PSM 11 = Sparse text
        custom_config = r'--oem 3 --psm 6'
        
        try:
            text = pytesseract.image_to_string(image, config=custom_config)
        except:
            # Fallback to default
            text = pytesseract.image_to_string(image)
        
        return text

    def parse_receipt_data(self, text: str) -> OcrResponse:
        """
        Parse extracted text into structured receipt data.
        Improved to handle real receipt formats.
        """
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Debug: Print extracted text to see what OCR got
        print("=== OCR Extracted Text ===")
        print(text)
        print("=== End OCR Text ===\n")
        
        # Try to find vendor name - look for store names (usually in first few lines, all caps, or has "STORE")
        vendor_name = "Unknown Vendor"
        for i, line in enumerate(lines[:10]):  # Check first 10 lines
            # Look for common store indicators
            if any(keyword in line.upper() for keyword in ['STORE', 'SHOP', 'MARKET', 'COMPUTERS', 'TECH']):
                vendor_name = line.strip()
                break
            # Or if line is mostly uppercase and longer than 5 chars, likely a store name
            if line.isupper() and len(line) > 5 and i < 3:
                vendor_name = line.strip()
                break
        
        # If no good vendor found, use first non-empty line
        if vendor_name == "Unknown Vendor" and lines:
            vendor_name = lines[0]
        
        # Try to find total amount - look for "TOTAL" or "TOTAL:" with amount
        total_amount = 0.0
        currency = "USD"
        
        # Look for total in various formats
        for line in lines:
            line_upper = line.upper()
            # Look for "TOTAL" followed by amount
            if 'TOTAL' in line_upper:
                # Try to find amount after "TOTAL"
                # Pattern: TOTAL $18.50 or TOTAL: 18.50 or Total 18.50
                total_patterns = [
                    r'TOTAL[:\s]*\$?\s*(\d+\.\d{2})',  # TOTAL: $18.50
                    r'TOTAL[:\s]+(\d+\.\d{2})',        # TOTAL: 18.50
                    r'(\d+\.\d{2})\s*$',               # Amount at end of line with TOTAL
                ]
                
                for pattern in total_patterns:
                    match = re.search(pattern, line_upper)
                    if match:
                        total_amount = float(match.group(1))
                        if '$' in line:
                            currency = "USD"
                        break
                
                if total_amount > 0:
                    break
        
        # If no total found, look for largest amount (often the total)
        if total_amount == 0.0:
            amounts = []
            for line in lines:
                # Find all amounts in line
                matches = re.findall(r'(\d+\.\d{2})', line)
                for match in matches:
                    amount = float(match)
                    if amount > 0:
                        amounts.append(amount)
            
            if amounts:
                # Total is usually the largest amount
                total_amount = max(amounts)
        
        # Try to find purchase date
        purchase_date = datetime.utcnow().isoformat() + "Z"  # Default to now
        
        # Look for date patterns: MM/DD/YYYY, DD/MM/YYYY, YYYY-MM-DD
        date_patterns = [
            r'(\d{1,2})/(\d{1,2})/(\d{4})',  # MM/DD/YYYY or DD/MM/YYYY
            r'(\d{4})-(\d{1,2})-(\d{1,2})',  # YYYY-MM-DD
        ]
        
        for line in lines[:20]:  # Check first 20 lines for date
            for pattern in date_patterns:
                match = re.search(pattern, line)
                if match:
                    try:
                        if '/' in line:
                            # MM/DD/YYYY format
                            month, day, year = match.groups()
                            # Try to parse as date
                            date_obj = datetime(int(year), int(month), int(day))
                            purchase_date = date_obj.isoformat() + "Z"
                            break
                        elif '-' in line:
                            # YYYY-MM-DD format
                            year, month, day = match.groups()
                            date_obj = datetime(int(year), int(month), int(day))
                            purchase_date = date_obj.isoformat() + "Z"
                            break
                    except ValueError:
                        continue
            if purchase_date != datetime.utcnow().isoformat() + "Z":
                break
        
        # Try to find items - look for lines with item descriptions and prices
        items = []
        
        # Look for item lines (usually have description and price)
        for i, line in enumerate(lines):
            # Skip header lines and vendor name
            if i < 2 or any(keyword in line.upper() for keyword in ['ITEM', 'DESCRIPTION', 'QTY', 'PRICE', 'SUBTOTAL', 'TAX', 'TOTAL', 'TENDER']):
                continue
            
            # Look for price pattern in line
            price_matches = list(re.finditer(r'(\d+\.\d{2})', line))
            
            if price_matches:
                # Get the last price (usually the line total)
                last_price_match = price_matches[-1]
                price_value = float(last_price_match.group(1))
                
                # Skip if this looks like a total/subtotal/tax line
                line_upper = line.upper()
                if any(keyword in line_upper for keyword in ['TOTAL', 'SUBTOTAL', 'TAX', 'AMOUNT', 'CHANGE', 'CASH', 'CARD']):
                    continue
                
                # Extract item name (everything before the price)
                item_name = line[:last_price_match.start()].strip()
                
                # Clean up item name
                item_name = re.sub(r'^\d+\s+', '', item_name)  # Remove leading quantity
                item_name = re.sub(r'\s+', ' ', item_name)  # Normalize whitespace
                
                # Try to find quantity (number at start or in middle)
                qty_match = re.search(r'^(\d+)\s+', line)
                quantity = int(qty_match.group(1)) if qty_match else 1
                
                # Only add if we have a meaningful item name
                if item_name and len(item_name) > 2 and price_value > 0:
                    items.append(OcrItem(
                        name=item_name,
                        quantity=quantity,
                        unit_price=price_value
                    ))
        
        return OcrResponse(
            vendor_name=vendor_name,
            total_amount=total_amount,
            currency=currency,
            purchase_date=purchase_date,
            items=items
        )
        
    async def process_image_url(self, image_url: str) -> OcrResponse:
        """
        Main processing function - uses Gemini for intelligent parsing.
        """
        try:
            # Download image
            image_bytes = await self.download_image(image_url)
            
            # Extract text with OCR (for fallback/debugging)
            image = self.preprocess_image(image_bytes)
            text = self.extract_text(image)
            
            print("=== OCR Extracted Text (for reference) ===")
            print(text)
            print("=== End OCR Text ===\n")
            
            # Use Gemini to parse receipt (analyzes image directly!)
            receipt_data = await self.parse_receipt_data_with_gemini(image_bytes, text)
            
            return receipt_data
        except Exception as e:
            print(f"Error processing image: {str(e)}")
            raise
        
    async def parse_receipt_data_with_gemini(self, image_bytes: bytes, ocr_text: str) -> OcrResponse:
        """
        Use Google Gemini to intelligently parse receipt data from image.
        """
        if not self.gemini_model:
            return self.parse_receipt_data(ocr_text)
        
        # Convert image bytes to PIL Image for Gemini
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Failed to decode image")
        
        # Convert BGR to RGB for PIL
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(img_rgb)
        
        prompt = """Analyze this receipt image and extract structured data. Return ONLY valid JSON in this exact format:

{
  "vendor_name": "Store Name",
  "total_amount": 18.50,
  "currency": "USD",
  "purchase_date": "2025-11-29T13:29:21Z",
  "items": [
    {
      "name": "Item Description",
      "quantity": 1,
      "unit_price": 16.95
    }
  ]
}

Extract:
- vendor_name: The store/merchant name
- total_amount: The final total amount (number, not string)
- currency: Currency code (USD, EUR, etc.)
- purchase_date: Purchase date in ISO8601 format (YYYY-MM-DDTHH:MM:SSZ)
- items: Array of items with name, quantity (integer), and unit_price (number)

If you cannot determine a value, use:
- vendor_name: "Unknown Vendor"
- total_amount: 0.0
- currency: "USD"
- purchase_date: current date/time
- items: empty array

Return ONLY the JSON, no other text or markdown."""

        try:
            response = self.gemini_model.generate_content(
                [prompt, pil_image],
                generation_config={
                    "temperature": 0.1,
                    "response_mime_type": "application/json",
                }
            )
            
            # Parse the JSON response
            result_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if result_text.startswith("```json"):
                result_text = result_text[7:]
            elif result_text.startswith("```"):
                result_text = result_text[3:]
            if result_text.endswith("```"):
                result_text = result_text[:-3]
            result_text = result_text.strip()
            
            result_json = json.loads(result_text)
            
            # Convert to OcrResponse
            items = [
                OcrItem(
                    name=item.get("name", "Unknown Item"),
                    quantity=int(item.get("quantity", 1)),
                    unit_price=float(item.get("unit_price", 0.0))
                )
                for item in result_json.get("items", [])
            ]
            
            return OcrResponse(
                vendor_name=result_json.get("vendor_name", "Unknown Vendor"),
                total_amount=float(result_json.get("total_amount", 0.0)),
                currency=result_json.get("currency", "USD"),
                purchase_date=result_json.get("purchase_date", datetime.utcnow().isoformat() + "Z"),
                items=items
            )
            
        except Exception as e:
            print(f"Gemini parsing failed: {str(e)}")
            if 'response' in locals():
                print(f"Response was: {response.text}")
            print("Falling back to basic parsing")
            return self.parse_receipt_data(ocr_text)