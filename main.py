from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from models import OcrRequest, OcrResponse
from ocr_processor import OcrProcessor
import traceback

app = FastAPI(title="Acarus OCR Service", description="Extracts text and data from receipts using OCR", version="1.0.0")

# Add CORS middleware - allows frontend to call this API

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, you should specify the allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create OCR processor instance
ocr_processor = OcrProcessor()

@app.get("/health")
async def health_check():
    return "OCR Service is running"

@app.post("/process", response_model=OcrResponse)
async def process_receipt(request: OcrRequest):
    """
    Main endpoint - processes receipt image from URL.
        
    - Takes JSON body with image_url
    - Downloads and processes the image
    - Returns structured receipt data
    """
    try:
        # Process the receipt image - this does all the OCR work
        result = await ocr_processor.process_image_url(request.image_url)
        return result
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")
    
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8081, reload=True)