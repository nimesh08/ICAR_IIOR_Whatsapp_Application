"""
WhatsApp Message Handler
Handles incoming WhatsApp webhook payloads and processes them step by step
"""

import json
import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional
from supabase_client import supabase_client
from utils import send_whatsapp_message
from llm import generate_reply

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WhatsAppHandler:
    """Handles WhatsApp webhook payload processing"""
    
    def __init__(self):
        """Initialize the WhatsApp handler"""
        self.window_seconds = int(os.getenv('window_seconds', 86400))  # Default 1 days
        logger.info(f"✅ WhatsApp handler initialized with window: {self.window_seconds} hours")
    
    def preprocess_payload(self, notification: Dict[str, Any]) -> Dict[str, Any]:
        """
        Step 1: Extract and preprocess data from WhatsApp webhook payload
        
        Args:
            notification: Raw webhook payload
            
        Returns:
            Processed payload data
        """
        try:
            logger.info("🔄 Step 1: Preprocessing payload...")
            
            # Extract message data from the nested structure
            message_data = notification.get('data', {}).get('message', {})
            
            if not message_data:
                raise ValueError("Invalid payload: missing message data")
            
            # Extract required fields
            phone_number = message_data.get('phone_number')
            country_code = message_data.get('countryCode')
            user_name = message_data.get('userName', '')
            contact_id = message_data.get('contact_id')
            message_type = message_data.get('message_type')
            message_content = message_data.get('message_content', {})
            message_id = message_data.get('messageId')
            sent_at = message_data.get('sent_at')
            
            # Validate required fields
            if not phone_number:
                raise ValueError("Missing required field: phone_number")
            if not country_code:
                raise ValueError("Missing required field: countryCode")
            if not contact_id:
                raise ValueError("Missing required field: contact_id")
            if not message_id:
                raise ValueError("Missing required field: messageId")
            if not sent_at:
                raise ValueError("Missing required field: sent_at")
            
            # Create phone_e164 format
            phone_e164 = f"+{phone_number}"
            
            # Convert sent_at from epoch milliseconds to ISO timestamp
            sent_at_iso = datetime.fromtimestamp(sent_at / 1000).isoformat() + 'Z'
            
            # Extract text content
            text_content = message_content.get('text', '') if message_content else ''
            
            processed_data = {
                'phone_number': phone_number,
                'country_code': country_code,
                'phone_e164': phone_e164,
                'user_name': user_name,
                'contact_id': contact_id,
                'message_type': message_type,
                'text_content': text_content,
                'message_id': message_id,
                'sent_at': sent_at_iso,
                'original_payload': notification
            }
            
            logger.info(f"✅ Payload preprocessed successfully")
            logger.info(f"📱 Phone: {phone_e164}")
            logger.info(f"👤 User: {user_name}")
            logger.info(f"💬 Message: {text_content}")
            
            return processed_data
            
        except Exception as e:
            logger.error(f"❌ Error preprocessing payload: {str(e)}")
            raise
    
    async def handle_user_contact(self, processed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Step 2: Handle user contact - check if exists, create if not
        
        Args:
            processed_data: Preprocessed payload data
            
        Returns:
            User data and status
        """
        try:
            logger.info("🔄 Step 2: Handling user contact...")
            
            phone_e164 = processed_data['phone_e164']
            
            # Check if user exists
            existing_user = await supabase_client.get_user_by_phone(phone_e164)
            
            if existing_user:
                logger.info(f"✅ User found: {phone_e164}")
                print("User exists")
                return {
                    'user': existing_user,
                    'created_new_user': False,
                    'status': 'existing'
                }
            else:
                # Create new user
                logger.info(f"🔄 Creating new user: {phone_e164}")
                
                new_user = await supabase_client.create_user(
                    phone_country_code=processed_data['country_code'],
                    phone_number=processed_data['phone_number'],
                    phone_e164=processed_data['phone_e164'],
                    name=processed_data['user_name'],
                    contact_id=processed_data['contact_id']
                )
                
                logger.info(f"✅ User created: {phone_e164}")
                print("User added")
                
                return {
                    'user': new_user,
                    'created_new_user': True,
                    'status': 'created'
                }
                
        except Exception as e:
            logger.error(f"❌ Error handling user contact: {str(e)}")
            raise
    
    async def handle_chat(self, user_id: int, processed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Step 3: Handle chat - check existing chats and time window logic
        
        Args:
            user_id: User ID
            processed_data: Preprocessed payload data
            
        Returns:
            Chat data and status
        """
        try:
            logger.info("🔄 Step 3: Handling chat...")
            
            # Get the most recent chat for the user
            latest_chat = await supabase_client.get_latest_chat(user_id)
            
            if not latest_chat:
                # No existing chat, create a new one
                logger.info(f"🔄 No existing chat found for user {user_id}, creating new chat...")
                new_chat = await supabase_client.create_chat(user_id)
                
                logger.info(f"✅ New chat created: {new_chat['id']}")
                return {
                    'chat': new_chat,
                    'created_new_chat': True,
                    'status': 'new_chat'
                }
            else:
                # Check if chat is within time window
                from datetime import datetime, timedelta
                
                chat_updated_at = datetime.fromisoformat(latest_chat['updated_at'].replace('Z', '+00:00'))
                now = datetime.now(chat_updated_at.tzinfo)
                time_diff = now - chat_updated_at
                window_seconds = timedelta(seconds=self.window_seconds)
                
                if time_diff > window_seconds:
                    # Chat is outside window, create new chat
                    logger.info(f"🔄 Chat {latest_chat['id']} is outside window ({time_diff} > {window_seconds}), creating new chat...")
                    new_chat = await supabase_client.create_chat(user_id)
                    
                    logger.info(f"✅ New chat created: {new_chat['id']}")
                    return {
                        'chat': new_chat,
                        'created_new_chat': True,
                        'status': 'new_chat_outside_window'
                    }
                else:
                    # Chat is within window, use existing chat
                    logger.info(f"✅ Using existing chat {latest_chat['id']} (within window)")
                    return {
                        'chat': latest_chat,
                        'created_new_chat': False,
                        'status': 'existing_chat'
                    }
                    
        except Exception as e:
            logger.error(f"❌ Error handling chat: {str(e)}")
            raise
    
    async def handle_messages(self, chat_id: int, processed_data: Dict[str, Any],handle_messages:Dict[str, Any]) -> Dict[str, Any]:
        """
        Step 4: Handle messages - retrieve existing messages and insert new ones
        
        Args:
            chat_id: Chat ID
            processed_data: Preprocessed payload data
            
        Returns:
            Message handling result
        """
        try:
            logger.info("🔄 Step 4: Handling messages...")
            
            # Get existing messages for context
            existing_messages = await supabase_client.get_chat_messages(chat_id)
            logger.info(f"📚 Retrieved {len(existing_messages)} existing messages: {existing_messages}")

            
            # Insert user message
            logger.info("📝 Inserting user message...")
            user_message = await supabase_client.insert_message(
                chat_id=chat_id,
                direction=0,  # inbound
                message_type=0,  # text
                text=processed_data['text_content'],
                whatsapp_message_id=processed_data['message_id'],
                received_at=processed_data['sent_at']
            )
            
            logger.info(f"✅ User message inserted: {user_message['id']}")
            
            # Generate LLM response using the conversation history
            logger.info("🤖 Generating LLM response...")
            
            # Prepare history for LLM (convert to expected format)
            llm_history = []
            for msg in existing_messages:
                llm_history.append({
                    'id': msg['id'],
                    'chat_id': msg['chat_id'],
                    'direction': msg['direction'],
                    'message_type': msg['message_type'],
                    'text': msg['text'],
                    'translated_text': None
                })
            
            # Get the last message from user
            last_message = processed_data['text_content']
            
            # Generate LLM response
            try:
                llm_result = generate_reply(
                    history=llm_history,
                    last_message=last_message,
                    api_key=os.getenv('LLM_API_KEY'),
                    base_url=os.getenv('LLM_BASE_URL', 'https://generativelanguage.googleapis.com/v1beta/openai/'),
                    model_name=os.getenv('LLM_MODEL_NAME', 'gemini-2.5-flash'),
                    crop_dir=os.getenv('CROP_DIR', './crop'),
                    debug=os.getenv('LLM_DEBUG', 'False').lower() == 'true'
                )
                
                llm_response = llm_result.get('answer', 'Sorry, I could not generate a response.')
                logger.info(f"✅ LLM response generated: {llm_response[:100]}...")
                
            except Exception as e:
                logger.error(f"❌ Error generating LLM response: {str(e)}")
                llm_response = "Sorry, I encountered an error while processing your request."
                logger.info("🤖 Using fallback response due to LLM error")
            
            # Send LLM response via WhatsApp
            logger.info("📤 Sending LLM response via WhatsApp...")
            phone_number = processed_data['phone_number']  # Already in format like "919110787380"
            
            whatsapp_send_result = await send_whatsapp_message(
                phone_number=phone_number,
                message=llm_response,
                message_type="text"
            )
            
            if whatsapp_send_result['success']:
                whatsapp_message_id = whatsapp_send_result['message_id']
                logger.info(f"✅ WhatsApp message sent successfully: {whatsapp_message_id}")
            else:
                logger.error(f"❌ Failed to send WhatsApp message: {whatsapp_send_result['error']}")
                whatsapp_message_id = None  # Will be None if sending failed
            
            # Insert LLM response message with WhatsApp message ID
            logger.info("📝 Inserting LLM response message...")
            llm_message = await supabase_client.insert_message(
                chat_id=chat_id,
                direction=1,  # outbound
                message_type=0,  # text
                text=llm_response,
                whatsapp_message_id=whatsapp_message_id,
                related_message_id=user_message['id']
            )
            
            logger.info(f"✅ LLM message inserted: {llm_message['id']}")
            
            # Update chat timestamp
            logger.info("🔄 Updating chat timestamp...")
            await supabase_client.update_chat_timestamp(chat_id)
            
            return {
                'user_message_id': user_message['id'],
                'llm_message_id': llm_message['id'],
                'whatsapp_send_success': whatsapp_send_result['success'],
                'whatsapp_message_id': whatsapp_message_id,
                'whatsapp_send_error': whatsapp_send_result.get('error'),
                'existing_messages_count': len(existing_messages),
                'llm_response': llm_response,
                'chat_updated': True
            }
            
        except Exception as e:
            logger.error(f"❌ Error handling messages: {str(e)}")
            raise

    async def process_webhook(self, notification: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main method to process WhatsApp webhook payload
        
        Args:
            notification: Raw webhook payload
            
        Returns:
            Processing result
        """
        try:
            logger.info("🚀 Starting WhatsApp webhook processing...")
            
            # Step 1: Preprocess payload
            processed_data = self.preprocess_payload(notification)
            
            # Step 2: Handle user contact
            user_result = await self.handle_user_contact(processed_data)
            
            # Step 3: Handle chat
            chat_result = await self.handle_chat(user_result['user']['id'], processed_data)
            
            # Step 4: Handle messages
            message_result = await self.handle_messages(chat_result['chat']['id'], processed_data,notification)
            
            # Prepare comprehensive response
            result = {
                'user_id': user_result['user']['id'],
                'chat_id': chat_result['chat']['id'],
                'user_message_id': message_result['user_message_id'],
                'llm_message_id': message_result['llm_message_id'],
                'created_new_user': user_result['created_new_user'],
                'created_new_chat': chat_result['created_new_chat'],
                'user_status': user_result['status'],
                'chat_status': chat_result['status'],
                'phone_e164': processed_data['phone_e164'],
                'user_name': processed_data['user_name'],
                'message_text': processed_data['text_content'],
                'llm_response': message_result['llm_response'],
                'whatsapp_send_success': message_result['whatsapp_send_success'],
                'whatsapp_message_id': message_result['whatsapp_message_id'],
                'whatsapp_send_error': message_result.get('whatsapp_send_error'),
                'message_id': processed_data['message_id'],
                'sent_at': processed_data['sent_at'],
                'existing_messages_count': message_result['existing_messages_count'],
                'window_seconds': self.window_seconds
            }
            
            logger.info("✅ WhatsApp webhook processing completed successfully")
            logger.info(f"📊 Processing Summary:")
            logger.info(f"   👤 User: {result['user_id']} ({result['phone_e164']})")
            logger.info(f"   💬 Chat: {result['chat_id']}")
            logger.info(f"   📝 Messages: {result['user_message_id']} -> {result['llm_message_id']}")
            logger.info(f"   📤 WhatsApp Send: {'✅ Success' if result['whatsapp_send_success'] else '❌ Failed'}")
            if result['whatsapp_message_id']:
                logger.info(f"   🆔 WhatsApp Message ID: {result['whatsapp_message_id']}")
            if result.get('whatsapp_send_error'):
                logger.info(f"   ❌ WhatsApp Error: {result['whatsapp_send_error']}")
            logger.info(f"   🆕 New User: {result['created_new_user']}")
            logger.info(f"   🆕 New Chat: {result['created_new_chat']}")
            logger.info(f"   📚 History: {result['existing_messages_count']} messages")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error processing webhook: {str(e)}")
            raise

# Global instance
whatsapp_handler = WhatsAppHandler()
