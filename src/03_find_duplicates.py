"""Step 3: flag likely duplicate part records.

Compares every pair of parts by embedding similarity (cosine). Pairs above the
threshold are likely duplicates, e.g. "Hex bolt M8 x 30 zinc plated grade 8.8"
and "BOLT HEX M8X30 ZP 8.8". Results go to duplicates_report.csv for an engineer
to review - the AI suggests, a human decides.
Run:  python src/03_find_duplicates.py --threshold 0.85
"""
import argparse
import csv
import math

from common import ROOT, embed, load_parts, part_text


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def find_duplicates(parts, vectors, threshold):
    pairs = []
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            score = cosine(vectors[i], vectors[j])
            if score >= threshold:
                pairs.append((score, parts[i], parts[j]))
    return sorted(pairs, key=lambda p: p[0], reverse=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold", type=float, default=0.85,
                        help="0-1; higher = stricter. Tune it by checking the results.")
    args = parser.parse_args()

    parts = load_parts()
    vectors = embed([part_text(p) for p in parts])
    pairs = find_duplicates(parts, vectors, args.threshold)

    out = ROOT / "duplicates_report.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["similarity", "part_a", "description_a", "part_b", "description_b",
                    "same_material", "reviewer_decision"])
        for score, a, b in pairs:
            w.writerow([f"{score:.3f}", a["part_number"], a["description"], b["part_number"],
                        b["description"], a["material"] == b["material"], ""])
            print(f"{score:.3f}  {a['part_number']} {a['description']}\n"
                  f"       {b['part_number']} {b['description']}\n")
    print(f"{len(pairs)} candidate pairs written to {out.name}")


if __name__ == "__main__":
    main()
