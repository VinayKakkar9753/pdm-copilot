"""Step 4: ask engineering questions, answered from your parts and standards (RAG).

Retrieves the most relevant parts and document sections, then asks the chat model
to answer ONLY from them, citing sources in [brackets]. If the answer isn't in the
data, it should say so rather than guess.
Run:  python src/04_ask_copilot.py "Which fastener should I use on a washdown mixer?"
"""
import sys

from azure.search.documents.models import VectorizedQuery

from common import CHAT_DEPLOYMENT, embed, openai_client, search_client

SYSTEM_PROMPT = """You are a PDM copilot for a mechanical design team.
Answer using ONLY the sources provided. Cite each fact with its source id in square
brackets, e.g. [MP-10001] or [doc-003]. Prefer existing released parts over creating
new ones, and never recommend parts with status Obsolete. If the sources do not
contain the answer, say so and suggest who to ask. Keep answers short and practical."""


def retrieve(question, client, top=8):
    vector = embed([question], client)[0]
    results = search_client().search(
        search_text=question,
        vector_queries=[VectorizedQuery(vector=vector, k_nearest_neighbors=top,
                                        fields="content_vector")],
        top=top, select=["id", "title", "content", "doc_type"],
    )
    return [f"[{r['id']}] ({r['doc_type']}) {r['title']}: {r['content']}" for r in results]


def ask(question):
    client = openai_client()
    sources = retrieve(question, client)
    response = client.chat.completions.create(
        model=CHAT_DEPLOYMENT,
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Sources:\n" + "\n".join(sources)
             + f"\n\nQuestion: {question}"},
        ],
    )
    return response.choices[0].message.content, sources


def main():
    question = " ".join(sys.argv[1:]) or "Which fastener should I use on a washdown mixer?"
    answer, sources = ask(question)
    print(f"\nQ: {question}\n\n{answer}\n")
    print("Retrieved sources:")
    for s in sources:
        print("  " + s[:110])


if __name__ == "__main__":
    main()
