#!/usr/bin/env python3
"""Compare a Label Studio export of the agreement sample with the gold test set.

Usage: python score_agreement.py data/test.jsonl agreement_export.json
"""
import csv, json, re, sys
from collections import Counter

TOKEN = re.compile(r"\w+(?:[-‑’'`]\w+)*|[^\w\s]")
STRIP = " \t\n.,;:!?\"'“”„«»()[]…"
TYPES = ["PER", "ORG", "LOC", "MISC"]


def spans_from_bio(tags):
    out, s, lab = set(), None, None
    for i, t in enumerate(tags + ["O"]):
        if s is not None and not (t.startswith("I-") and t[2:] == lab):
            out.add((s, i, lab)); s = None
        if t.startswith("B-") or (t.startswith("I-") and s is None):
            s, lab = i, t[2:]
    return out


def load_export(path):
    res = {}
    for t in json.load(open(path, encoding="utf-8")):
        anns = [a for a in t.get("annotations", []) if not a.get("was_cancelled")]
        text = t["data"]["text"]
        toks = [(m.start(), m.end()) for m in TOKEN.finditer(text)]
        spans = set()
        if anns:
            a = max(anns, key=lambda a: a.get("updated_at") or "")
            for r in a["result"]:
                if r.get("type") != "labels":
                    continue
                s, e = r["value"]["start"], r["value"]["end"]
                while s < e and text[s] in STRIP: s += 1
                while e > s and text[e - 1] in STRIP: e -= 1
                idx = [i for i, (ts, te) in enumerate(toks) if te > s and ts < e]
                if idx:
                    spans.add((idx[0], idx[-1] + 1, r["value"]["labels"][0]))
        res[t["data"]["id"]] = {"spans": spans, "n": len(toks), "text": text}
    return res


def prf(gold, pred):
    tp = len(gold & pred)
    p = tp / len(pred) if pred else 1.0
    r = tp / len(gold) if gold else 1.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def kappa(x, y):
    n = len(x); po = sum(a == b for a, b in zip(x, y)) / n
    cx, cy = Counter(x), Counter(y)
    pe = sum(cx[k] * cy[k] for k in cx) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def to_bio(spans, n):
    tags = ["O"] * n
    for s, e, lab in spans:
        tags[s] = "B-" + lab
        for i in range(s + 1, e): tags[i] = "I-" + lab
    return tags


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    gold = {}
    for l in open(sys.argv[1], encoding="utf-8"):
        g = json.loads(l); gold[g["id"]] = g
    ann = load_export(sys.argv[2])
    ids = [i for i in ann if i in gold]
    unknown = [i for i in ann if i not in gold]
    if unknown:
        print(f"WARNING: {len(unknown)} exported sentences are not in the gold file (ignored)")
    for i in ids:
        if ann[i]["n"] != len(gold[i]["tokens"]):
            sys.exit(f"Token mismatch in {i}: was the text changed in Label Studio?")
    G = {(i,) + s for i in ids for s in spans_from_bio(gold[i]["ner_tags"])}
    A = {(i,) + s for i in ids for s in ann[i]["spans"]}
    print(f"Sentences compared: {len(ids)} | gold entities: {len(G)} | annotated entities: {len(A)}\n")

    rows = []
    p, r, f = prf(G, A); rows.append(("Exact span F1, all types", f, p, r))
    for t in TYPES:
        g = {x for x in G if x[3] == t}; a = {x for x in A if x[3] == t}
        if g or a:
            p, r, f = prf(g, a); rows.append((f"   {t} (gold {len(g)}, annotated {len(a)})", f, p, r))
    g3 = {x for x in G if x[3] != "MISC"}; a3 = {x for x in A if x[3] != "MISC"}
    p, r, f = prf(g3, a3); rows.append(("Exact span F1, PER+ORG+LOC", f, p, r))
    strip = lambda S: {x[:3] for x in S}
    p, r, f = prf(strip(G), strip(A)); rows.append(("Boundary-only F1 (type ignored)", f, p, r))
    hit_p = sum(any(g[0] == q[0] and g[3] == q[3] and g[1] < q[2] and q[1] < g[2] for g in G) for q in A)
    hit_g = sum(any(g[0] == q[0] and g[3] == q[3] and g[1] < q[2] and q[1] < g[2] for q in A) for g in G)
    po = hit_p / len(A) if A else 1.0; ro = hit_g / len(G) if G else 1.0
    rows.append(("Overlap F1 (same type, spans overlap)", 2 * po * ro / (po + ro) if po + ro else 0.0, po, ro))
    xg, xa = [], []
    for i in ids:
        xg += gold[i]["ner_tags"]; xa += to_bio(ann[i]["spans"], ann[i]["n"])
    print(f"{'Measure':45s} {'F1':>6s} {'P':>6s} {'R':>6s}")
    for name, f, p, r in rows:
        print(f"{name:45s} {f:6.3f} {p:6.3f} {r:6.3f}")
    print(f"{'Cohen kappa (word-level BIO)':45s} {kappa(xg, xa):6.3f}")
    print("\n(P = share of the annotator's spans found in gold; R = share of gold spans the annotator found.)")

    with open("agreement_differences.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "where", "start_token", "end_token", "type", "span_text", "sentence"])
        for x in sorted(G - A):
            toks = gold[x[0]]["tokens"]
            w.writerow([x[0], "gold only", x[1], x[2], x[3], " ".join(toks[x[1]:x[2]]), " ".join(toks)])
        for x in sorted(A - G):
            toks = gold[x[0]]["tokens"]
            w.writerow([x[0], "annotator only", x[1], x[2], x[3], " ".join(toks[x[1]:x[2]]), " ".join(toks)])
    print(f"\nWrote agreement_differences.csv ({len(G - A) + len(A - G)} rows). Open it in a text editor or")
    print("LibreOffice with UTF-8 import; do not save it from Excel.")


if __name__ == "__main__":
    main()
