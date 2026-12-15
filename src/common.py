"""Shared helpers: settings, Azure clients, data loading and embeddings.

Auth: if AZURE_OPENAI_API_KEY / AZURE_SEARCH_API_KEY are set, keys are used.
Otherwise the scripts sign in with Microsoft Entra ID (DefaultAzureCredential),
which is the recommended, keyless option. Run `az login` first.
"""
import csv
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
load_dotenv(ROOT / ".env")

OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
CHAT_DEPLOYMENT = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-4.1-mini")
EMBED_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBED_DEPLOYMENT", "text-embedding-3-small")
EMBED_DIMENSIONS = int(os.getenv("EMBED_DIMENSIONS", "1536"))

SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "")
SEARCH_API_KEY = os.getenv("AZURE_SEARCH_API_KEY", "")
SEARCH_INDEX = os.getenv("AZURE_SEARCH_INDEX", "pdm-copilot")


def _require(name, value):
    if not value:
        raise SystemExit(f"Missing setting {name}. Copy .env.example to .env and fill it in.")


def _credential():
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential()


def openai_client():
    from openai import AzureOpenAI

    _require("AZURE_OPENAI_ENDPOINT", OPENAI_ENDPOINT)
    if OPENAI_API_KEY:
        return AzureOpenAI(azure_endpoint=OPENAI_ENDPOINT, api_key=OPENAI_API_KEY,
                           api_version=OPENAI_API_VERSION)
    from azure.identity import get_bearer_token_provider

    token_provider = get_bearer_token_provider(
        _credential(), "https://cognitiveservices.azure.com/.default")
    return AzureOpenAI(azure_endpoint=OPENAI_ENDPOINT, azure_ad_token_provider=token_provider,
                       api_version=OPENAI_API_VERSION)


def _search_credential():
    from azure.core.credentials import AzureKeyCredential

    _require("AZURE_SEARCH_ENDPOINT", SEARCH_ENDPOINT)
    return AzureKeyCredential(SEARCH_API_KEY) if SEARCH_API_KEY else _credential()


def search_client():
    from azure.search.documents import SearchClient

    return SearchClient(SEARCH_ENDPOINT, SEARCH_INDEX, _search_credential())


def index_client():
    from azure.search.documents.indexes import SearchIndexClient

    return SearchIndexClient(SEARCH_ENDPOINT, _search_credential())


def embed(texts, client=None):
    """Return one embedding vector per input text (batched)."""
    client = client or openai_client()
    vectors = []
    for start in range(0, len(texts), 16):
        batch = texts[start:start + 16]
        response = client.embeddings.create(model=EMBED_DEPLOYMENT, input=batch)
        vectors.extend(item.embedding for item in response.data)
    return vectors


def load_parts():
    with open(DATA_DIR / "parts.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def part_text(part):
    """The text that represents a part for embedding and search."""
    return (f"{part['description']}. Category: {part['category']}. Material: {part['material']}. "
            f"Finish: {part['finish']}.")


def load_doc_chunks():
    """Split each markdown document into chunks at its '## ' headings."""
    chunks = []
    for path in sorted((DATA_DIR / "docs").glob("*.md")):
        title, section, lines = path.stem, "Introduction", []
        text = path.read_text(encoding="utf-8")

        def flush():
            body = "\n".join(lines).strip()
            if body:
                chunks.append({"source": path.name, "title": title, "section": section,
                               "content": body})

        for line in text.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                flush()
                section, lines = line[3:].strip(), []
            else:
                lines.append(line)
        flush()
    return chunks
