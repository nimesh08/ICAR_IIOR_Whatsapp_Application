"""
Supabase client for database interactions
Handles all database operations for the WhatsApp LLM Chat Handler
"""

import os
from supabase import create_client, Client
from typing import Optional, Dict, Any, List
import logging
import dotenv
dotenv.load_dotenv()
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SupabaseClient:
    """Supabase client wrapper for database operations"""
    
    def __init__(self):
        """Initialize Supabase client with environment variables"""
        self.url = os.getenv('SUPABASE_URL')
        self.key = os.getenv('SUPABASE_ANON_KEY')
        
        if not self.url or not self.key:
            print(self.url, self.key)
            raise ValueError("SUPABASE_URL and SUPABASE_ANON_KEY must be set in environment variables")
        
        self.supabase: Client = create_client(self.url, self.key)
        logger.info("✅ Supabase client initialized successfully")
    
    async def get_user_by_phone(self, phone_e164: str) -> Optional[Dict[str, Any]]:
        """
        Get user by phone number (E164 format)
        
        Args:
            phone_e164: Phone number in E164 format (e.g., '+919110787380')
            
        Returns:
            User data if found, None otherwise
        """
        try:
            response = self.supabase.table('users').select('*').eq('phone_e164', phone_e164).execute()
            
            if response.data and len(response.data) > 0:
                logger.info(f"✅ User found: {phone_e164}")
                return response.data[0]
            else:
                logger.info(f"ℹ️ User not found: {phone_e164}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting user by phone: {str(e)}")
            raise
    
    async def create_user(self, phone_country_code: str, phone_number: str, 
                         phone_e164: str, name: str, contact_id: str) -> Dict[str, Any]:
        """
        Create a new user
        
        Args:
            phone_country_code: Country code (e.g., '91')
            phone_number: Phone number without country code (e.g., '919110787380')
            phone_e164: Phone number in E164 format (e.g., '+919110787380')
            name: User name
            contact_id: WhatsApp contact ID
            
        Returns:
            Created user data
        """
        try:
            user_data = {
                'phone_country_code': phone_country_code,
                'phone_number': phone_number,
                'phone_e164': phone_e164,
                'name': name,
                'contact_id': contact_id
            }
            
            response = self.supabase.table('users').insert(user_data).execute()
            
            if response.data and len(response.data) > 0:
                logger.info(f"✅ User created successfully: {phone_e164}")
                return response.data[0]
            else:
                raise Exception("Failed to create user - no data returned")
                
        except Exception as e:
            logger.error(f"❌ Error creating user: {str(e)}")
            raise
    
    async def get_latest_chat(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Get the most recent chat for a user
        
        Args:
            user_id: User ID
            
        Returns:
            Latest chat data if found, None otherwise
        """
        try:
            response = self.supabase.table('chats').select('*').eq('user_id', user_id).order('updated_at', desc=True).limit(1).execute()
            
            if response.data and len(response.data) > 0:
                logger.info(f"✅ Latest chat found for user {user_id}")
                return response.data[0]
            else:
                logger.info(f"ℹ️ No chat found for user {user_id}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting latest chat: {str(e)}")
            raise
    
    async def create_chat(self, user_id: int) -> Dict[str, Any]:
        """
        Create a new chat for a user
        
        Args:
            user_id: User ID
            
        Returns:
            Created chat data
        """
        try:
            chat_data = {
                'user_id': user_id
            }
            
            response = self.supabase.table('chats').insert(chat_data).execute()
            
            if response.data and len(response.data) > 0:
                logger.info(f"✅ Chat created successfully for user {user_id}")
                return response.data[0]
            else:
                raise Exception("Failed to create chat - no data returned")
                
        except Exception as e:
            logger.error(f"❌ Error creating chat: {str(e)}")
            raise
    
    async def get_chat_messages(self, chat_id: int) -> List[Dict[str, Any]]:
        """
        Get all messages for a chat
        
        Args:
            chat_id: Chat ID
            
        Returns:
            List of messages ordered by created_at
        """
        try:
            response = self.supabase.table('messages').select('*').eq('chat_id', chat_id).order('created_at', desc=False).execute()
            
            logger.info(f"✅ Retrieved {len(response.data)} messages for chat {chat_id}")
            return response.data
            
        except Exception as e:
            logger.error(f"❌ Error getting chat messages: {str(e)}")
            raise
    
    async def insert_message(self, chat_id: int, direction: int, message_type: int, 
                           text: str, whatsapp_message_id: Optional[str] = None,
                           received_at: Optional[str] = None, 
                           related_message_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Insert a new message
        
        Args:
            chat_id: Chat ID
            direction: Message direction (0 = inbound, 1 = outbound)
            message_type: Message type (0 = text)
            text: Message text
            whatsapp_message_id: WhatsApp message ID (for inbound messages)
            received_at: Received timestamp (for inbound messages)
            related_message_id: Related message ID (for outbound messages)
            
        Returns:
            Created message data
        """
        try:
            message_data = {
                'chat_id': chat_id,
                'direction': direction,
                'message_type': message_type,
                'text': text
            }
            
            if whatsapp_message_id:
                message_data['whatsapp_message_id'] = whatsapp_message_id
            if received_at:
                message_data['received_at'] = received_at
            if related_message_id:
                message_data['related_message_id'] = related_message_id
            
            response = self.supabase.table('messages').insert(message_data).execute()
            
            if response.data and len(response.data) > 0:
                logger.info(f"✅ Message inserted successfully for chat {chat_id}")
                return response.data[0]
            else:
                raise Exception("Failed to insert message - no data returned")
                
        except Exception as e:
            logger.error(f"❌ Error inserting message: {str(e)}")
            raise
    
    async def update_chat_timestamp(self, chat_id: int) -> Dict[str, Any]:
        """
        Update chat timestamp
        
        Args:
            chat_id: Chat ID
            
        Returns:
            Updated chat data
        """
        try:
            response = self.supabase.table('chats').update({'updated_at': 'now()'}).eq('id', chat_id).execute()
            
            if response.data and len(response.data) > 0:
                logger.info(f"✅ Chat timestamp updated for chat {chat_id}")
                return response.data[0]
            else:
                raise Exception("Failed to update chat timestamp - no data returned")
                
        except Exception as e:
            logger.error(f"❌ Error updating chat timestamp: {str(e)}")
            raise

# Global instance
supabase_client = SupabaseClient()
