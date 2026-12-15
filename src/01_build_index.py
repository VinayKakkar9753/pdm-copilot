"""Step 1: create the Azure AI Search index and load parts + engineering documents.

One index holds both kinds of record (doc_type = "part" or "doc"), each with an
embedding vector, so later steps can run hybrid (keyword + vector) search.
Run:  python src/01_build_index.py
"""
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration, SearchableField, SearchField, SearchFieldDataType,
    SearchIndex, SimpleField, VectorSearch, VectorSearchProfile,
)

from common import (EMBED_DIMENSIONS, SEARCH_INDEX, embed, index_client, load_doc_chunks,
                    load_parts, openai_client, part_text, search_client)


def build_index():
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SimpleField(name="doc_type", type=SearchFieldDataType.String, filterable=True),
        SearchableField(name="title", type=SearchFieldDataType.String),
        SearchableField(name="content", type=SearchFieldDataType.String),
        SimpleField(name="part_number", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="category", type=SearchFieldDataType.String, filterable=True,
                    facetable=True),
        SimpleField(name="material", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="status", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="project", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="source", type=SearchFieldDataType.String),
        SearchField(name="content_vector",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True, vector_search_dimensions=EMBED_DIMENSIONS,
                    vector_search_profile_name="default-profile"),
    ]
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
        profiles=[VectorSearchProfile(name="default-profile",
                                      algorithm_configuration_name="hnsw")],
    )
    index_client().create_or_update_index(
        SearchIndex(name=SEARCH_INDEX, fields=fields, vector_search=vector_search))
    print(f"Index '{SEARCH_INDEX}' is ready.")


def build_records():
    records = []
    for p in load_parts():
        records.append({
            "id": p["part_number"], "doc_type": "part",
            "title": f"{p['part_number']} {p['description']}",
            "content": (f"{part_text(p)} Revision {p['revision']}. Mass {p['mass_kg']} kg. "
                        f"Supplier {p['supplier']}. Used on {p['project']}. "
                        f"Status {p['status']}."),
            "part_number": p["part_number"], "category": p["category"],
            "material": p["material"], "status": p["status"], "project": p["project"],
            "source": "parts.csv",
        })
    for i, c in enumerate(load_doc_chunks()):
        records.append({
            "id": f"doc-{i:03d}", "doc_type": "doc",
            "title": f"{c['title']} - {c['section']}", "content": c["content"],
            "source": c["source"],
        })
    return records


def main():
    build_index()
    records = build_records()
    vectors = embed([f"{r['title']}\n{r['content']}" for r in records], openai_client())
    for record, vector in zip(records, vectors):
        record["content_vector"] = vector
    results = search_client().upload_documents(records)
    ok = sum(1 for r in results if r.succeeded)
    print(f"Uploaded {ok}/{len(records)} records "
          f"({sum(r['doc_type'] == 'part' for r in records)} parts, "
          f"{sum(r['doc_type'] == 'doc' for r in records)} document sections).")


if __name__ == "__main__":
    main()
