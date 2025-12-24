from llm import generate_reply
import os

history = [
    {'id': 39, 'chat_id': 4, 'direction': 0, 'message_type': 0, 'text': 'Hello', 'translated_text': None},
    {'id': 40, 'chat_id': 4, 'direction': 1, 'message_type': 0, 'text': 'hi', 'translated_text': None, 'related_message_id': 39},
]

last_message = "what crops are available in the database?"

result = generate_reply(
    history=history,
    last_message=last_message,
    api_key=os.getenv("LLM_API_KEY"),           # or OPENROUTER_API_KEY
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    model_name="gemini-2.5-flash",
    crop_dir="./crop",
    debug=True,  # set False in prod
)

print(result["answer"])
#print(result["resolved_crop"], result["used_files"])
# print(result["logs"])
