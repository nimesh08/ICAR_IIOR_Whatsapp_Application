#!/usr/bin/env python3
"""
Test script to send WhatsApp message by importing functions from main.py
"""

import asyncio
import os
from dotenv import load_dotenv

# Import the send function from utils.py
from utils import send_whatsapp_message

# Load environment variables
load_dotenv()

# Configuration
TEST_PHONE = os.getenv('TEST_PHONE_NUMBER', '12017370359')
TEST_MESSAGE = os.getenv('TEST_MESSAGE', 'hiiii')

async def send_test_message():
    """Send a test message to the configured phone number"""
    
    print("🧪 Testing WhatsApp Message Sending")
    print(f"📱 Target Phone: {TEST_PHONE}")
    print(f"💬 Message: {TEST_MESSAGE}")
    print("-" * 50)
    
    try:
        print("📤 Sending message...")
        
        # Call the function directly from main.py
        result = await send_whatsapp_message(
            phone_number=TEST_PHONE,
            message=TEST_MESSAGE,
            message_type="text"
        )
        
        if result["success"]:
            print("✅ Message sent successfully!")
            print(f"📋 Response: {result['data']}")
            print(f"🆔 Message ID: {result['message_id']}")
        else:
            print(f"❌ Failed to send message: {result['error']}")
            
    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")

async def test_different_message_types():
    """Test different message types"""
    
    print("\n🧪 Testing Different Message Types")
    print("-" * 50)
    
    test_cases = [
        {
            "name": "Text Message",
            "phone_number": TEST_PHONE,
            "message": "Hello! This is a text message test.",
            "message_type": "text"
        },
        {
            "name": "Image Message",
            "phone_number": TEST_PHONE,
            "message": "https://via.placeholder.com/300x200.png?text=Test+Image",
            "message_type": "image"
        },
        {
            "name": "Document Message",
            "phone_number": TEST_PHONE,
            "message": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
            "message_type": "document"
        },
        {
            "name": "Audio Message",
            "phone_number": TEST_PHONE,
            "message": "https://actions.google.com/sounds/v1/alarms/digital_watch_alarm_long.ogg",
            "message_type": "audio"
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📤 Testing: {test_case['name']}")
        
        try:
            result = await send_whatsapp_message(
                phone_number=test_case['phone_number'],
                message=test_case['message'],
                message_type=test_case['message_type']
            )
            
            if result["success"]:
                print(f"✅ {test_case['name']} sent successfully!")
                print(f"🆔 Message ID: {result['message_id']}")
            else:
                print(f"❌ {test_case['name']} failed: {result['error']}")
                
        except Exception as e:
            print(f"❌ Error testing {test_case['name']}: {str(e)}")

def main():
    """Main function to run tests"""
    print("🚀 WhatsApp Message Test Suite")
    print("=" * 50)
    
    # Run the basic test
    asyncio.run(send_test_message())
    
    # Ask user if they want to test other message types
    print("\n" + "=" * 50)
    user_input = input("🤔 Do you want to test other message types? (y/n): ").lower().strip()
    
    if user_input in ['y', 'yes']:
        asyncio.run(test_different_message_types())
    
    print("\n🎉 Test completed!")

if __name__ == "__main__":
    main()
