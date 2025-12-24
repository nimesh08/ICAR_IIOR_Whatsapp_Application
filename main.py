from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
import hmac
import hashlib
import json
from datetime import datetime
import uvicorn
import httpx
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
from dotenv import load_dotenv
from whatsapp_handler import whatsapp_handler
from utils import send_whatsapp_message

# Load environment variables
load_dotenv()

app = FastAPI()

# Load configuration from environment variables
SHARED_SECRET = os.getenv('SHARED_SECRET')
AISENSY_BASE_URL = os.getenv('AISENSY_BASE_URL')
PROJECT_ID = os.getenv('PROJECT_ID')
PROJECT_API_PWD = os.getenv('PROJECT_API_PWD')
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', 8000))

# Pydantic Models for request/response
class TextMessage(BaseModel):
    body: str
    preview_url: Optional[bool] = False

class ImageMessage(BaseModel):
    link: str
    caption: Optional[str] = None

class DocumentMessage(BaseModel):
    link: str
    caption: Optional[str] = None

class AudioMessage(BaseModel):
    link: str

class TemplateMessage(BaseModel):
    name: str
    language: Dict[str, str]
    components: Optional[list] = []

class SendMessageRequest(BaseModel):
    to: str  # Phone number with country code
    type: str  # "text", "image", "document", "audio", "template"
    recipient_type: str = "individual"
    messaging_product: str = "whatsapp"
    text: Optional[TextMessage] = None
    image: Optional[ImageMessage] = None
    document: Optional[DocumentMessage] = None
    audio: Optional[AudioMessage] = None
    template: Optional[TemplateMessage] = None

def create_hash(text: str, secret: str) -> str:
    """Function to create HMAC SHA256 signature"""
    return hmac.new(
        secret.encode('utf-8'),
        text.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

'''
@app.post("/send-message")
async def send_message_endpoint(request: SendMessageRequest):
    """Send WhatsApp message endpoint"""
    try:
        result = await send_whatsapp_message(
            phone_number=request.to,
            message=request.text.body if request.text else "",
            message_type=request.type
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Message sent successfully",
                "data": result["data"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as err:
        print('❌ Error sending message:', err)
        raise HTTPException(status_code=500, detail='Internal Server Error')

@app.post("/send-simple-message")
async def send_simple_message(phone_number: str, message: str, message_type: str = "text"):
    """Simple endpoint to send WhatsApp message with query parameters"""
    try:
        result = await send_whatsapp_message(phone_number, message, message_type)
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Message sent successfully",
                "message_id": result["message_id"],
                "data": result["data"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as err:
        print('❌ Error sending message:', err)
        raise HTTPException(status_code=500, detail='Internal Server Error')
'''
@app.post("/", response_class=PlainTextResponse)
async def webhook_endpoint(request: Request):
    """Webhook endpoint at root "/" """
    try:
        # Get the raw body
        body = await request.body()
        notification = json.loads(body)
        
        # Get the signature from headers
        received_signature = request.headers.get('x-aisensy-signature')
        
        print('========== Incoming Webhook ==========')
        print('Timestamp:', datetime.now().isoformat())
        print('Headers:', dict(request.headers))
        print('Payload:', json.dumps(notification, indent=2))
        
        # Generate signature from the raw body
        generated_signature = create_hash(body.decode('utf-8'), SHARED_SECRET)
        
        print('Received Signature:', received_signature)
        print('Generated Signature:', generated_signature)
        
        if received_signature == generated_signature:
            print('✅ Signature Matched')
            
            # Process the WhatsApp message
            try:
                result = await whatsapp_handler.process_webhook(notification)
                print(f"✅ WhatsApp message processed: {result}")
                return PlainTextResponse('Message processed successfully', status_code=200)
            except Exception as e:
                print(f"❌ Error processing WhatsApp message: {str(e)}")
                return PlainTextResponse('Error processing message', status_code=500)
        else:
            print('❌ Signature Mismatch')
            return PlainTextResponse("Signature didn't match", status_code=400)
            
    except Exception as err:
        print('❌ Error processing webhook:', err)
        raise HTTPException(status_code=500, detail='Internal Server Error')

if __name__ == "__main__":
    print(f'🚀 Server running at http://{HOST}:{PORT}')
    uvicorn.run(app, host=HOST, port=PORT)
