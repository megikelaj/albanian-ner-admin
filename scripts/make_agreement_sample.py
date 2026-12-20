#!/usr/bin/env python3
"""Draw a stratified sample of 100 test sentences for a second annotator
and write a Label Studio import file with the text only.

Usage: python make_agreement_sample.py data/test.jsonl test_700.tsv
"""
import csv, json, random, sys
from collections import defaultdict

SEED, N_ENT, N_EMPTY = 20261219, 70, 30
MIN_COUNTRY = {"XK": 15, "MK": 8}
MIN_MISC = 12


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    gold = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
    text = {r["id"]: r for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"), delimiter="\t")}
    rnd = random.Random(SEED)

    has_ent = lambda g: any(t != "O" for t in g["ner_tags"])
    has_misc = lambda g: "B-MISC" in g["ner_tags"]
    pool = defaultdict(list)
    for g in gold:
        pool[(g["country"], has_ent(g))].append(g)
    for v in pool.values():
        rnd.shuffle(v)

    chosen = []
    for c, k in MIN_COUNTRY.items():
        k_ent = round(k * N_ENT / (N_ENT + N_EMPTY))
        chosen += pool[(c, True)][:k_ent] + pool[(c, False)][:k - k_ent]
    ids = {g["id"] for g in chosen}
    misc = [g for g in gold if has_misc(g) and g["id"] not in ids]
    rnd.shuffle(misc)
    need = MIN_MISC - sum(has_misc(g) for g in chosen)
    chosen += misc[:max(0, need)]
    ids = {g["id"] for g in chosen}
    rest_ent = [g for g in pool[("AL", True)] if g["id"] not in ids]
    rest_empty = [g for g in pool[("AL", False)] if g["id"] not in ids]
    chosen += rest_ent[:N_ENT - sum(has_ent(g) for g in chosen)]
    chosen += rest_empty[:N_EMPTY - sum(not has_ent(g) for g in chosen)]
    rnd.shuffle(chosen)

    tasks = [{"data": {"id": g["id"], "text": text[g["id"]]["text"],
                        "country": g["country"], "doc_type": g["doc_type"]}} for g in chosen]
    json.dump(tasks, open("agreement_100_import.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open("agreement_100_ids.txt", "w").write("\n".join(g["id"] for g in chosen) + "\n")

    n_ent = sum(has_ent(g) for g in chosen)
    by_c = defaultdict(int)
    for g in chosen:
        by_c[g["country"]] += 1
    ents = defaultdict(int)
    for g in chosen:
        for t in g["ner_tags"]:
            if t.startswith("B-"):
                ents[t[2:]] += 1
    print(f"{len(chosen)} sentences: {n_ent} with entities, {len(chosen) - n_ent} without")
    print("by country:", dict(by_c))
    print("gold entities in the sample:", dict(ents), "total", sum(ents.values()))
    print("wrote agreement_100_import.json and agreement_100_ids.txt")


if __name__ == "__main__":
    main()
