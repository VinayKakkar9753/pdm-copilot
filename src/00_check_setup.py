"""Checks .env settings and tests each Azure connection. Keys are never printed in full."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c

def mask(v):
    return f"{v[:4]}... ({len(v)} chars)" if v else "EMPTY"

print("\n--- Settings in .env ---")
print("OpenAI endpoint :", c.OPENAI_ENDPOINT or "EMPTY")
print("OpenAI key      :", mask(c.OPENAI_API_KEY))
print("Chat deployment :", c.CHAT_DEPLOYMENT)
print("Embed deployment:", c.EMBED_DEPLOYMENT)
print("Search endpoint :", c.SEARCH_ENDPOINT or "EMPTY")
print("Search key      :", mask(c.SEARCH_API_KEY))

problems = []
if "<" in c.OPENAI_ENDPOINT or "YOUR" in c.OPENAI_ENDPOINT:
    problems.append("OpenAI endpoint still has a placeholder")
if "<" in c.SEARCH_ENDPOINT or "YOUR" in c.SEARCH_ENDPOINT:
    problems.append("Search endpoint still has a placeholder")
for name, key in [("OpenAI key", c.OPENAI_API_KEY), ("Search key", c.SEARCH_API_KEY)]:
    if key != key.strip() or key.startswith(('"', "'")):
        problems.append(f"{name} has spaces or quotes around it")
for p in problems:
    print("PROBLEM:", p)

print("\n--- Testing connections ---")
try:
    vec = c.embed(["test"])[0]
    print(f"OK   Embeddings work ({len(vec)} numbers)")
except Exception as e:
    print("FAIL Embeddings:", str(e)[:300])
try:
    r = c.openai_client().chat.completions.create(
        model=c.CHAT_DEPLOYMENT, max_tokens=10,
        messages=[{"role": "user", "content": "Say OK"}])
    print("OK   Chat model replied:", r.choices[0].message.content)
except Exception as e:
    print("FAIL Chat:", str(e)[:300])
try:
    stats = c.index_client().get_service_statistics()
    print("OK   AI Search connected")
except Exception as e:
    print("FAIL AI Search:", str(e)[:300])