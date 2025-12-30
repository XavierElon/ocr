#!/bin/bash
# Test script for OCR API endpoint
# Usage: ./test_api.sh <image_url>

if [ -z "$1" ]; then
    echo "Usage: ./test_api.sh <image_url>"
    echo ""
    echo "Example:"
    echo "  ./test_api.sh https://example.com/receipt.jpg"
    exit 1
fi

IMAGE_URL="$1"
API_URL="http://localhost:8081/process"

echo "Testing OCR API with image: $IMAGE_URL"
echo ""

curl -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -d "{\"image_url\": \"$IMAGE_URL\"}" \
  | python3 -m json.tool

echo ""

