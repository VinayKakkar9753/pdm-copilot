"""Step 2: find existing parts by describing them in plain English.

Hybrid search = keyword match + vector (meaning) match, so "25 mil keyed drive shaft"
still finds "Drive shaft 25mm dia x 600mm keyed both ends".
Run:  python src/02_search_parts.py "bearing for a 25mm shaft"
"""
import sys

from azure.search.documents.models import VectorizedQuery

from common import embed, search_client


def search_parts(query, top=5, include_obsolete=False):
    vector = embed([query])[0]
    flt = "doc_type eq 'part'"
    if not include_obsolete:
        flt += " and status ne 'Obsolete'"
    return list(search_client().search(
        search_text=query,
        vector_queries=[VectorizedQuery(vector=vector, k_nearest_neighbors=top,
                                        fields="content_vector")],
        filter=flt, top=top,
        select=["part_number", "title", "category", "material", "status", "project"],
    ))


def main():
    query = " ".join(sys.argv[1:]) or "bearing for a 25mm shaft"
    print(f"\nSearch: {query}\n")
    for r in search_parts(query):
        print(f"  {r['part_number']:<10} {r['title'][len(r['part_number']) + 1:]:<55} "
              f"[{r['status']}]  score {r['@search.score']:.3f}")


if __name__ == "__main__":
    main()
