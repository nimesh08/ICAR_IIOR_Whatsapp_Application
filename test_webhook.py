#!/usr/bin/env python3
"""
Test script for WhatsApp webhook handler
Tests the payload preprocessing and user contact handling
"""

import asyncio
import json
import os
from whatsapp_handler import whatsapp_handler

# Note: Environment variables should be loaded by the main application

# Sample webhook payload for testing
SAMPLE_PAYLOAD = {
    "id": "68f3ee746094f4e7a2e24033",
    "created_at": "2025-10-18T19:45:56.269Z",
    "topic": "message.sender.user",
    "project_id": "68db705a59ce340d4bebf34f",
    "delivery_attempt": "1",
    "data": {
        "message": {
            "type": "message",
            "id": "68f3ee74f288940f96c48b7f",
            "meta_data": [],
            "project_id": "68db705a59ce340d4bebf34f",
            "phone_number": "919110787380",
            "contact_id": "68ea5824ea00d70f9990d537",
            "campaign": None,
            "sender": "USER",
            "message_content": {
                "text": "hi"
            },
            "message_type": "TEXT",
            "status": "DELIVERED",
            "is_HSM": False,
            "chatbot_response": None,
            "agent_id": None,
            "sent_at": 1760816754000,
            "delivered_at": 1760816754000,
            "read_at": None,
            "failureResponse": {},
            "userName": "ch nimesh",
            "countryCode": "91",
            "submitted_message_id": "",
            "message_price": 0,
            "deductionType": None,
            "mau_details": None,
            "whatsapp_conversation_details": None,
            "context": None,
            "messageId": "wamid.HBgMOTE5MTEwNzg3MzgwFQIAEhgUM0YwRkNBQ0E3RDU2MDhEQTA3MEIA"
        }
    }
}

async def test_payload_preprocessing():
    """Test payload preprocessing"""
    print("🧪 Testing Payload Preprocessing")
    print("=" * 50)
    
    try:
        processed_data = whatsapp_handler.preprocess_payload(SAMPLE_PAYLOAD)
        
        print("✅ Payload preprocessing successful!")
        print(f"📱 Phone E164: {processed_data['phone_e164']}")
        print(f"👤 User Name: {processed_data['user_name']}")
        print(f"💬 Message: {processed_data['text_content']}")
        print(f"🆔 Message ID: {processed_data['message_id']}")
        print(f"⏰ Sent At: {processed_data['sent_at']}")
        
        return processed_data
        
    except Exception as e:
        print(f"❌ Error in payload preprocessing: {str(e)}")
        return None

async def test_user_contact_handling(processed_data):
    """Test user contact handling"""
    print("\n🧪 Testing User Contact Handling")
    print("=" * 50)
    
    try:
        user_result = await whatsapp_handler.handle_user_contact(processed_data)
        
        print("✅ User contact handling successful!")
        print(f"👤 User ID: {user_result['user']['id']}")
        print(f"📱 Phone: {user_result['user']['phone_e164']}")
        print(f"🆕 Created New User: {user_result['created_new_user']}")
        print(f"📊 Status: {user_result['status']}")
        
        return user_result
        
    except Exception as e:
        print(f"❌ Error in user contact handling: {str(e)}")
        return None

async def test_chat_handling(user_id):
    """Test chat handling"""
    print("\n🧪 Testing Chat Handling")
    print("=" * 50)
    
    try:
        # Create a sample processed data for testing
        processed_data = {
            'phone_e164': '+919110787380',
            'text_content': 'Test message for chat handling',
            'message_id': 'test_message_id_123',
            'sent_at': '2025-01-18T19:45:56Z'
        }
        
        chat_result = await whatsapp_handler.handle_chat(user_id, processed_data)
        
        print("✅ Chat handling successful!")
        print(f"💬 Chat ID: {chat_result['chat']['id']}")
        print(f"🆕 Created New Chat: {chat_result['created_new_chat']}")
        print(f"📊 Chat Status: {chat_result['status']}")
        
        return chat_result
        
    except Exception as e:
        print(f"❌ Error in chat handling: {str(e)}")
        return None

async def test_message_handling(chat_id):
    """Test message handling"""
    print("\n🧪 Testing Message Handling")
    print("=" * 50)
    
    try:
        # Create a sample processed data for testing
        processed_data = {
            'phone_e164': '919110787380',
            'text_content': 'Test message for message handling',
            'message_id': 'test_message_id_456',
            'sent_at': '2025-01-18T19:45:56Z'
        }
        
        message_result = await whatsapp_handler.handle_messages(chat_id, processed_data)
        
        print("✅ Message handling successful!")
        print(f"📝 User Message ID: {message_result['user_message_id']}")
        print(f"🤖 LLM Message ID: {message_result['llm_message_id']}")
        print(f"💬 LLM Response: {message_result['llm_response']}")
        print(f"📤 WhatsApp Send: {'✅ Success' if message_result['whatsapp_send_success'] else '❌ Failed'}")
        if message_result['whatsapp_message_id']:
            print(f"🆔 WhatsApp Message ID: {message_result['whatsapp_message_id']}")
        if message_result.get('whatsapp_send_error'):
            print(f"❌ WhatsApp Error: {message_result['whatsapp_send_error']}")
        print(f"📚 Existing Messages: {message_result['existing_messages_count']}")
        print(f"🔄 Chat Updated: {message_result['chat_updated']}")
        
        return message_result
        
    except Exception as e:
        print(f"❌ Error in message handling: {str(e)}")
        return None

async def test_full_webhook_processing():
    """Test full webhook processing"""
    print("\n🧪 Testing Full Webhook Processing")
    print("=" * 50)
    
    try:
        result = await whatsapp_handler.process_webhook(SAMPLE_PAYLOAD)
        
        print("✅ Full webhook processing successful!")
        print(f"👤 User ID: {result['user_id']}")
        print(f"💬 Chat ID: {result['chat_id']}")
        print(f"📱 Phone: {result['phone_e164']}")
        print(f"👤 User Name: {result['user_name']}")
        print(f"💬 Message: {result['message_text']}")
        print(f"🤖 LLM Response: {result['llm_response']}")
        print(f"📤 WhatsApp Send: {'✅ Success' if result['whatsapp_send_success'] else '❌ Failed'}")
        if result['whatsapp_message_id']:
            print(f"🆔 WhatsApp Message ID: {result['whatsapp_message_id']}")
        if result.get('whatsapp_send_error'):
            print(f"❌ WhatsApp Error: {result['whatsapp_send_error']}")
        print(f"🆕 Created New User: {result['created_new_user']}")
        print(f"🆕 Created New Chat: {result['created_new_chat']}")
        print(f"📊 User Status: {result['user_status']}")
        print(f"📊 Chat Status: {result['chat_status']}")
        print(f"📚 History Count: {result['existing_messages_count']}")
        print(f"⏰ Window Hours: {result['window_seconds']}")
        
        return result
        
    except Exception as e:
        print(f"❌ Error in full webhook processing: {str(e)}")
        return None

async def main():
    """Main test function"""
    print("🚀 WhatsApp Webhook Handler Test Suite")
    print("=" * 60)
    
    # Test 1: Payload preprocessing
    processed_data = await test_payload_preprocessing()
    if not processed_data:
        print("❌ Payload preprocessing failed. Stopping tests.")
        return
    
    # Test 2: User contact handling
    user_result = await test_user_contact_handling(processed_data)
    if not user_result:
        print("❌ User contact handling failed. Stopping tests.")
        return
    
    # Test 3: Chat handling
    chat_result = await test_chat_handling(user_result['user']['id'])
    if not chat_result:
        print("❌ Chat handling failed. Stopping tests.")
        return
    
    # Test 4: Message handling
    message_result = await test_message_handling(chat_result['chat']['id'])
    if not message_result:
        print("❌ Message handling failed. Stopping tests.")
        return
    
    # Test 5: Full webhook processing
    full_result = await test_full_webhook_processing()
    if not full_result:
        print("❌ Full webhook processing failed.")
        return
    
    print("\n🎉 All tests completed successfully!")
    print("=" * 60)
    print("📊 Test Summary:")
    print(f"   ✅ Payload preprocessing")
    print(f"   ✅ User contact handling")
    print(f"   ✅ Chat handling")
    print(f"   ✅ Message handling")
    print(f"   ✅ Full webhook processing")

if __name__ == "__main__":
    asyncio.run(main())
