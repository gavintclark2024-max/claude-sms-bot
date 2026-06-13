import os
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import anthropic

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
conversations = {}

SYSTEM_PROMPT = """You are a helpful personal assistant for a family. You can help with:
- Writing documents, essays, reports
- Answering questions and explaining concepts
- Making to-do lists and planning
- General advice and information
- Creative tasks like brainstorming ideas

Be warm, friendly, and concise. Keep responses under 1500 characters when possible since this is SMS."""

@app.route("/sms", methods=["POST"])
def sms_reply():
    sender = request.form.get("From", "unknown")
    body = request.form.get("Body", "").strip()
    
    if sender not in conversations:
        conversations[sender] = []
    
    conversations[sender].append({"role": "user", "content": body})
    
    # Keep last 20 messages
    if len(conversations[sender]) > 20:
        conversations[sender] = conversations[sender][-20:]
    
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=conversations[sender]
    )
    
    reply_text = response.content[0].text
    conversations[sender].append({"role": "assistant", "content": reply_text})
    
    resp = MessagingResponse()
    
    # Split long messages
    if len(reply_text) > 1600:
        chunks = [reply_text[i:i+1600] for i in range(0, len(reply_text), 1600)]
        for chunk in chunks:
            resp.message(chunk)
    else:
        resp.message(reply_text)
    
    return str(resp)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
