from pydantic import BaseModel, Field
from typing import List
from datetime import datetime

# Request model - what the backend sends to the OCR service
class OcrRequest(BaseModel):
    image_url: str = Field(..., description="URL of the image to process")
    
# Item Model - individual receipt items
class OcrItem(BaseModel):
    name: str
    quantity: int
    unit_price: float


class OcrResponse(BaseModel):
    vendor_name: str
    total_amount: float
    currency: str
    purchase_date: str
    items: List[OcrItem]