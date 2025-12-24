"""
Utility functions for WhatsApp operations
Contains WhatsApp message sending functionality
"""

import httpx
import os
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Load configuration from environment variables
AISENSY_BASE_URL = os.getenv('AISENSY_BASE_URL')
PROJECT_ID = os.getenv('PROJECT_ID')
PROJECT_API_PWD = os.getenv('PROJECT_API_PWD')

async def send_whatsapp_message(phone_number: str, message: str, message_type: str = "text") -> Dict[str, Any]:
    """
    Send WhatsApp message using AiSensy API
    
    Args:
        phone_number: Phone number with country code (e.g., "919110787380")
        message: Message content
        message_type: Type of message ("text", "image", "document", "audio", "template")
    
    Returns:
        Dict containing API response
    """
    url = f"{AISENSY_BASE_URL}/{PROJECT_ID}/messages"
    
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "X-AiSensy-Project-API-Pwd": PROJECT_API_PWD
    }
    
    # Prepare payload based on message type
    payload = {
        "to": phone_number,
        "type": message_type,
        "recipient_type": "individual",
        "messaging_product": "whatsapp"
    }
    
    if message_type == "text":
        payload["text"] = {
            "body": message,
            "preview_url": False
        }
    elif message_type == "image":
        payload["image"] = {
            "link": message,
            "caption": ""
        }
    elif message_type == "document":
        payload["document"] = {
            "link": message,
            "caption": ""
        }
    elif message_type == "audio":
        payload["audio"] = {
            "link": message
        }
    elif message_type == "template":
        # For template messages, you might need to parse the message differently
        # This is a basic implementation - adjust based on your template structure
        payload["template"] = {
            "name": message,
            "language": {"code": "en"}
        }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            
            result = response.json()
            print(f"✅ Message sent successfully to {phone_number}")
            print(f"Message ID: {result.get('messages', [{}])[0].get('id', 'N/A')}")
            
            return {
                "success": True,
                "data": result,
                "message_id": result.get('messages', [{}])[0].get('id', 'N/A')
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"HTTP error {e.response.status_code}: {e.response.text}"
        print(f"❌ Failed to send message: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "status_code": e.response.status_code
        }
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(f"❌ Failed to send message: {error_msg}")
        return {
            "success": False,
            "error": error_msg
        }
