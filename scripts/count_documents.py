"""Count document mentions and job titles in the test set.

Usage: python count_documents.py data/test.jsonl
"""
import json, re, sys, collections
G = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
HEAD = re.compile(r"(Projektligj|Ligj|Buxhet|Strategji|Kod|Plan|Marrëveshj|Memorandum|Rregullor|Kart|Konvent|Vendim|Deklarat|Direktiv|Kushtetut|Program|Udhëzim|Protokoll|Traktat|Dekret|Statut|Rezolut)\w*")
POS = re.compile(r"(Ministr[aie]\w*|Kryeministr\w*|Zëvendëskryeministr\w*|Kryetar\w*|Zëvendëskryetar\w*|Sekretar\w*|Drejtor\w*|Presiden\w*|Avokat\w* i Popullit|Ambasador\w*|Deputet\w*)")
QUOTES = "\"“”„«»'"
heads, quoted, pos = collections.Counter(), 0, 0
doc_sents, pos_sents = set(), set()
for g in G:
    toks, tags = g["tokens"], g["ner_tags"]
    alpha = [t for t in toks if t.isalpha()]
    if alpha and sum(t.isupper() for t in alpha) / len(alpha) > 0.5:
        continue
    for i, t in enumerate(toks):
        m = HEAD.fullmatch(t)
        if m and t[0].isupper() and not t.isupper() and tags[i] == "O":
            heads[m.group(1)] += 1; doc_sents.add(g["id"])
        if t == "Për" and i > 0 and toks[i-1] in QUOTES and tags[i] == "O":
            before = toks[max(0, i-3):i-1]
            if not any(HEAD.fullmatch(b) for b in before):
                quoted += 1; doc_sents.add(g["id"])
        if POS.fullmatch(t) and t[0].isupper() and tags[i] == "O" and not t.startswith(("Ministri", "Ministrisë", "Ministria")) :
            pos += 1; pos_sents.add(g["id"])
        if t in ("Ministri", "Ministrin", "Ministrit", "Ministrja", "Ministren", "Ministres") and tags[i] == "O":
            pos += 1; pos_sents.add(g["id"])
misc = sum(t == "B-MISC" for g in G for t in g["ner_tags"])
print("capitalised document head nouns:", sum(heads.values()), dict(heads.most_common()))
print("quoted law titles without a document noun before them:", quoted)
print("document mentions in total:", sum(heads.values()) + quoted, "in", len(doc_sents), "sentences")
print("position mentions (capitalised, unlabelled):", pos, "in", len(pos_sents), "sentences")
print("gold MISC entities:", misc)
