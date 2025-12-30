# Testing the OCR Service with Gemini

This guide explains how to test the OCR service with Gemini AI integration.

## Prerequisites

1. **Google API Key**: You need a Google API key for Gemini AI

   - Get one from: https://makersuite.google.com/app/apikey
   - Or: https://aistudio.google.com/app/apikey

2. **Environment Setup**: Create a `.env` file in the `ocr/` directory:

   ```bash
   cd ocr/
   echo "GOOGLE_API_KEY=your_api_key_here" > .env
   ```

   Or use `GEMINI_API_KEY` instead of `GOOGLE_API_KEY`.

3. **Dependencies**: Make sure all dependencies are installed:
   ```bash
   source venv/bin/activate
   pip install -r requirements.txt
   ```

## Testing Methods

### Method 1: Test the Processor Directly (Recommended for Quick Testing)

This tests the OCR processor directly without starting the API server:

```bash
cd ocr/
source venv/bin/activate
python test_ocr.py <image_url>
```

**Example:**

```bash
python test_ocr.py https://example.com/receipt.jpg
```

This will:

- Download the image
- Process it with Gemini
- Print the extracted receipt data

### Method 2: Test via API Endpoint

1. **Start the OCR service:**

   ```bash
   cd ocr/
   source venv/bin/activate
   python main.py
   ```

   The service will start on `http://localhost:8081`

2. **In another terminal, test the API:**

   ```bash
   cd ocr/
   ./test_api.sh <image_url>
   ```

   Or use curl directly:

   ```bash
   curl -X POST "http://localhost:8081/process" \
     -H "Content-Type: application/json" \
     -d '{"image_url": "https://example.com/receipt.jpg"}' \
     | python3 -m json.tool
   ```

3. **Check health endpoint:**
   ```bash
   curl http://localhost:8081/health
   ```

### Method 3: Using Python Requests

```python
import requests

response = requests.post(
    "http://localhost:8081/process",
    json={"image_url": "https://example.com/receipt.jpg"}
)

print(response.json())
```

## Testing with Local Images

If you have a local receipt image, you can:

1. **Upload it to a public URL** (e.g., imgur, cloud storage)
2. **Use a local file server** (Python's built-in server):
   ```bash
   # In the directory with your image
   python3 -m http.server 8000
   # Then use: http://localhost:8000/your_image.jpg
   ```

## Expected Output

When successful, you should see:

```json
{
  "vendor_name": "Store Name",
  "total_amount": 18.5,
  "currency": "USD",
  "purchase_date": "2025-01-15T10:30:00Z",
  "items": [
    {
      "name": "Item Description",
      "quantity": 1,
      "unit_price": 16.95
    }
  ]
}
```

## Troubleshooting

1. **"GOOGLE_API_KEY not found"**:

   - Make sure `.env` file exists in `ocr/` directory
   - Check that the key is set correctly: `GOOGLE_API_KEY=your_key`

2. **"Gemini parsing failed"**:

   - Check your API key is valid
   - Check you have API quota/credits
   - The service will fall back to basic OCR parsing

3. **"Failed to decode image"**:

   - Ensure the image URL is accessible
   - Check the image format is supported (JPG, PNG, etc.)

4. **Connection errors**:
   - Make sure the OCR service is running on port 8081
   - Check firewall settings

## Testing Checklist

- [ ] `.env` file created with `GOOGLE_API_KEY`
- [ ] Virtual environment activated
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Test image URL is accessible
- [ ] OCR service starts without errors
- [ ] Health endpoint responds
- [ ] Process endpoint returns receipt data
