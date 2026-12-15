"""Step 5: suggest metadata for a NEW part, check for duplicates, ask a human to approve.

This is the pattern consultants call "human in the loop": the AI drafts, checks
and explains; the engineer approves or rejects. Approved parts are appended to
new_parts_approved.csv (it never edits parts.csv).
Run:  python src/05_classify_new_part.py "socket cap screw m6 20 long blk"
"""
import csv
import json
import sys

from common import CHAT_DEPLOYMENT, ROOT, load_parts, openai_client

CATEGORIES = sorted({p["category"] for p in load_parts()})

PROMPT = f"""You classify new mechanical parts for a PDM system.
Return JSON with keys: description (rewritten to the naming convention
'<Type> <Size> x <Length> <Material/Grade> <Finish>' where it applies), category (one of
{CATEGORIES}), material, finish, confidence (0-1), notes (one short sentence).
Do not invent dimensions that are not in the input."""


def suggest(raw_description, client):
    response = client.chat.completions.create(
        model=CHAT_DEPLOYMENT, temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": PROMPT},
                  {"role": "user", "content": raw_description}],
    )
    return json.loads(response.choices[0].message.content)


def main():
    raw = " ".join(sys.argv[1:]) or "socket cap screw m6 20 long blk"
    client = openai_client()
    proposal = suggest(raw, client)
    print("\nAI proposal:\n" + json.dumps(proposal, indent=2))

    # Duplicate check reuses step 2's hybrid search.
    from importlib import import_module
    matches = import_module("02_search_parts").search_parts(proposal["description"], top=3)
    if matches:
        print("\nPossible existing parts - reuse one of these instead?")
        for m in matches:
            print(f"  {m['part_number']}  {m['title']}  [{m['status']}]")

    decision = input("\nApprove as a NEW part? (y/n): ").strip().lower()
    if decision != "y":
        print("Not created. Good call if an existing part fits.")
        return
    out = ROOT / "new_parts_approved.csv"
    is_new_file = not out.exists()
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["raw_input", "description", "category", "material",
                                          "finish", "confidence", "notes"])
        if is_new_file:
            w.writeheader()
        w.writerow({"raw_input": raw, **{k: proposal.get(k, "") for k in w.fieldnames[1:]}})
    print(f"Saved to {out.name} for document control to release.")


if __name__ == "__main__":
    main()
