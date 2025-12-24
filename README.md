# WhatsApp LLM Chat Handler

A FastAPI-based webhook handler for processing WhatsApp messages and integrating them with an LLM chat system.

## Features Implemented (Steps 1-6)

✅ **Payload Preprocessing**: Extracts and validates data from WhatsApp webhook payloads
✅ **User Contact Handling**: Checks if user exists, creates new user if not found
✅ **Chat Handling**: Manages chat sessions with time window logic (7 days default)
✅ **Message Handling**: Stores user messages and LLM responses with conversation history
✅ **WhatsApp Sending**: Sends LLM responses back to users via WhatsApp API
✅ **LLM Integration**: Real AI responses using conversation history and crop data
✅ **Database Integration**: Supabase client for all database operations
✅ **Webhook Processing**: Complete webhook endpoint with signature verification

## Project Structure

```
├── main.py                 # FastAPI webhook server
├── supabase_client.py     # Database operations
├── whatsapp_handler.py    # WhatsApp message processing
├── utils.py               # WhatsApp sending utilities
├── llm.py                 # LLM integration and crop data processing
├── test_llm.py            # LLM testing script
├── test_webhook.py        # Test script for webhook processing
├── sendingmessagestest.py # WhatsApp message sending tests
├── crop/                  # Crop data directory
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Environment Variables

Create a `.env` file with the following variables:

```env
# WhatsApp API Configuration
SHARED_SECRET=your_shared_secret_here
AISENSY_BASE_URL=https://api.aisensy.com/campaign/v1
PROJECT_ID=your_project_id_here
PROJECT_API_PWD=your_project_api_password_here

# Server Configuration
HOST=0.0.0.0
PORT=8000

# Supabase Configuration
SUPABASE_URL=your_supabase_url_here
SUPABASE_ANON_KEY=your_supabase_anon_key_here

# Chat Window Configuration
window_seconds=168

# LLM Configuration
LLM_API_KEY=your_llm_api_key_here
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL_NAME=gemini-2.5-flash
CROP_DIR=./crop
LLM_DEBUG=False

# Test Configuration
TEST_PHONE_NUMBER=12017370359
TEST_MESSAGE=hiiii
```

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up your environment variables in `.env` file

3. Run the server:
```bash
python main.py
```

## Testing

Run the webhook test:
```bash
python test_webhook.py
```

Run the message sending test:
```bash
python sendingmessagestest.py
```
Run the WhatsApp:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```
## API Endpoints

- `POST /` - Webhook endpoint for incoming WhatsApp messages
- `POST /send-message` - Send WhatsApp messages
- `POST /send-simple-message` - Simple message sending endpoint

## Database Schema

The system expects the following Supabase tables:

### Users Table
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    phone_country_code VARCHAR(10),
    phone_number VARCHAR(20),
    phone_e164 VARCHAR(25) UNIQUE,
    name VARCHAR(255),
    contact_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Chats Table
```sql
CREATE TABLE chats (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Messages Table
```sql
CREATE TABLE messages (
    id SERIAL PRIMARY KEY,
    chat_id INTEGER REFERENCES chats(id),
    direction INTEGER, -- 0: inbound, 1: outbound
    message_type INTEGER, -- 0: text
    text TEXT,
    whatsapp_message_id VARCHAR(255),
    received_at TIMESTAMP,
    related_message_id INTEGER REFERENCES messages(id),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

## Current Implementation Status

### ✅ Completed (Steps 1-6)
- Payload preprocessing and data extraction
- User contact handling (check exists, create if not)
- Chat handling with time window logic (7 days default)
- Message storage and retrieval with conversation history
- WhatsApp message sending back to users
- Real LLM integration with conversation history and crop data
- Database integration with Supabase
- Webhook endpoint with signature verification
- Comprehensive logging and error handling

### 🔄 Next Steps (Future Implementation)
- Advanced conversation management
- Message retry logic for failed sends
- Performance optimization
- Error recovery mechanisms
- Multi-language support
- Advanced crop data analytics

## Usage Example

When a WhatsApp message is received, the webhook will:

1. **Preprocess** the payload to extract phone number, user name, message content, etc.
2. **Check** if the user exists in the database
3. **Create** a new user if not found
4. **Check** for existing chats within the time window (7 days default)
5. **Create** a new chat if none exists or if the last chat is outside the window
6. **Retrieve** existing messages for conversation context
7. **Store** the user's message in the database
8. **Generate** an LLM response using conversation history and crop data
9. **Send** the LLM response back to the user via WhatsApp
10. **Store** the LLM response in the database with WhatsApp message ID
11. **Update** the chat timestamp

The system will log:
- "User exists" if the user is found
- "User added" if a new user is created
- Chat creation and message processing details
- WhatsApp sending success/failure status
- Complete processing summary with all IDs and statuses

## Error Handling

The system includes comprehensive error handling for:
- Invalid payloads
- Database connection issues
- Missing required fields
- User creation conflicts

All errors are logged with detailed information for debugging.
