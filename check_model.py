"""Tests the model from .env with one tiny call. Never prints the key."""
import json, re, urllib.error, urllib.request

text = open(".env").read()
key = re.findall(r"^LLM_API_KEY=(.+)$", text, re.M)[-1].strip()
model = re.findall(r"^LLM_MODEL=(.+)$", text, re.M)[-1].strip()
body = json.dumps({"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5}).encode()
req = urllib.request.Request(
    "https://api.openai.com/v1/chat/completions", body,
    {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
)
print("model:", model)
try:
    print("status:", urllib.request.urlopen(req, timeout=30).status, "- the model answers")
except urllib.error.HTTPError as err:
    print("status:", err.code)
    print(err.read().decode()[:500])
except Exception as err:
    print("could not connect:", err)
