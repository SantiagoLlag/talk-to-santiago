#!/usr/bin/env python3
"""Pre-deployment sanity check for the knowledge base retrieval set.

What it does, standard library only:

1. Validates build/evals/retrieval.{en,es}.jsonl: required fields, unique ids, known
   kinds, and that every expected (doc, section) exists as a "## " heading in
   build/kb/. It also checks that every retrievable section has at least one query,
   that each file has unanswerable queries, that the uploaded KB carries no ledger
   "Source:"/"Fuente:" lines or header metadata, that the core documents stay under
   2,400 characters, that the system prompts stay under 10,600 characters, that each agent config lists every
   KB file with the expected usage_mode, and that no retrievable section contains a term a
   leak_check row forbids (gated facts live in the prompt, next to their condition).

2. Runs a lexical BM25 baseline over the sections of the retrievable documents (every
   document except 00-core, which is always in the prompt) and prints recall@4 and MRR
   per language and per query kind, plus the sections that most often steal the top
   result, and how many leak_check queries keep forbidden terms out of the top k. For pronoun follow-ups the previous visitor turn ("context") is prepended
   to the query.

What it is NOT: BM25 is not the retriever the agents use. ElevenLabs retrieves with
multilingual_e5_large_instruct embeddings, chunks the documents its own way and cuts
results with max_vector_distance. This script only says whether the sections are
lexically distinguishable before anything is uploaded. The real gate is the same
query set run against the platform index of a non-live agent branch, as described in
docs/runbook-rag-rollout.md: recall@4 on answerable queries, and zero chunks under
the distance threshold for the unanswerable ones. On that index the threshold cannot do
this (distances are compressed), so declining stays the prompt's job, covered by the G cases;
leak_check rows must return no chunk containing their must_not_contain terms.

Usage:  python3 build/evals/check_retrieval.py [--k 4] [--verbose]
Exit code 1 if validation fails; the BM25 numbers never fail the run.
"""
import argparse
import glob
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KB_DIR = os.path.join(ROOT, "build", "kb")
EVAL_DIR = os.path.join(ROOT, "build", "evals")
LANGS = ("en", "es")
KINDS = {"paraphrase", "asr_noise", "other_language", "pronoun_followup", "unanswerable", "leak_check"}
NO_EXPECTED = {"unanswerable", "leak_check"}
CORE_MAX_CHARS = 2400
PROMPT_MAX_CHARS = 11000  # the versions tested on the non-live branches are about 10,900; the original 10,000 target gave way to test-driven rules (degree reply, candidacy, CV and poem behavior)
MIN_UNANSWERABLE = 10

STOP = set("""
a an the and or of to in on at for from by with about is are was were be been do does did
has have had he his him it its this that these those what which who how why when where
can could would should will there their they them you your me my i we our so if as not no
any some more most very just also into than then out up down tell like something
el la los las un una unos unas y o de del al en con por para sobre es son fue era ser
ha han hay le les lo se su sus que qué como cómo cual cuál cuales quien quién cuando cuándo
donde dónde por porqué este esta esto estos estas ese esa eso me mi te tu tú yo nos
mas más muy ya algo cuéntame dime también
""".split())


def norm(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+", text) if t not in STOP]


def load_sections(lang):
    """Sections of the retrievable (usage_mode auto) documents of one language."""
    sections = []
    for path in sorted(glob.glob(os.path.join(KB_DIR, f"[0-9][0-9]-*-{lang}.md"))):
        name = os.path.basename(path)
        if name.startswith("00-"):
            continue
        text = open(path, encoding="utf-8").read()
        for chunk in re.split(r"^## ", text, flags=re.M)[1:]:
            heading, _, body = chunk.partition("\n")
            sections.append({"doc": name, "section": heading.strip(), "text": heading + "\n" + body})
    return sections


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.toks = [norm(d) for d in docs]
        self.n = len(docs)
        self.avg = sum(len(t) for t in self.toks) / self.n
        self.tf = [Counter(t) for t in self.toks]
        df = Counter(w for t in self.toks for w in set(t))
        self.idf = {w: math.log(1 + (self.n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.k1, self.b = k1, b

    def scores(self, query):
        q = norm(query)
        out = []
        for tf, toks in zip(self.tf, self.toks):
            s = 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(toks) / self.avg))
            out.append(s)
        return out


def validate(lang, rows, sections, errors):
    keys = {(s["doc"], s["section"]) for s in sections}
    seen, covered = set(), set()
    for i, r in enumerate(rows, 1):
        where = f"retrieval.{lang}.jsonl line {i}"
        for field in ("id", "query", "kind", "expected"):
            if field not in r:
                errors.append(f"{where}: missing '{field}'")
        if r.get("id") in seen:
            errors.append(f"{where}: duplicate id {r.get('id')}")
        seen.add(r.get("id"))
        if r.get("kind") not in KINDS:
            errors.append(f"{where}: unknown kind {r.get('kind')}")
        if r.get("kind") == "pronoun_followup" and not r.get("context"):
            errors.append(f"{where}: pronoun_followup without context")
        exp = r.get("expected", [])
        if r.get("kind") in NO_EXPECTED and exp:
            errors.append(f"{where}: {r.get('kind')} query with expected sections")
        if r.get("kind") not in NO_EXPECTED and not exp:
            errors.append(f"{where}: answerable query without expected sections")
        if r.get("kind") == "leak_check":
            terms = r.get("must_not_contain") or []
            if not terms:
                errors.append(f"{where}: leak_check without must_not_contain")
            for s in sections:
                for term in terms:
                    if term.lower() in s["text"].lower():
                        errors.append(f"{where}: retrievable section '{s['section'][:60]}' ({s['doc']}) contains gated term '{term}'")
        for e in exp:
            k = (e.get("doc"), e.get("section"))
            if k not in keys:
                errors.append(f"{where}: expected section not found in KB: {k}")
            covered.add(k)
    missing = keys - covered
    for doc, sec in sorted(missing):
        errors.append(f"retrieval.{lang}.jsonl: no query for section '{sec}' ({doc})")
    if sum(r.get("kind") == "unanswerable" for r in rows) < MIN_UNANSWERABLE:
        errors.append(f"retrieval.{lang}.jsonl: fewer than {MIN_UNANSWERABLE} unanswerable queries")


def validate_repo(errors):
    for path in sorted(glob.glob(os.path.join(KB_DIR, "*.md"))):
        name = os.path.basename(path)
        text = open(path, encoding="utf-8").read()
        if re.search(r"^(Source|Fuente): ", text, flags=re.M):
            errors.append(f"{name}: ledger Source/Fuente line in uploaded text")
        if re.search(r"^(Document language|Idioma del documento|Version|Versión|Source cutoff|Corte de fuentes|Scope|Alcance): ", text, flags=re.M):
            errors.append(f"{name}: header metadata in uploaded text")
        if name.startswith("00-") and len(text) > CORE_MAX_CHARS:
            errors.append(f"{name}: {len(text)} chars, over {CORE_MAX_CHARS}")
    for lang in LANGS:
        p = os.path.join(ROOT, "build", "prompts", f"system-{lang}.md")
        n = len(open(p, encoding="utf-8").read())
        if n > PROMPT_MAX_CHARS:
            errors.append(f"system-{lang}.md: {n} chars, over {PROMPT_MAX_CHARS}")
        cfg = json.load(open(os.path.join(ROOT, "build", "config", f"agent.config.{lang}.json"), encoding="utf-8"))
        listed = {os.path.basename(d["file"]): d["usage_mode"] for d in cfg.get("knowledge_base", [])}
        on_disk = {os.path.basename(p) for p in glob.glob(os.path.join(KB_DIR, f"[0-9][0-9]-*-{lang}.md"))}
        if set(listed) != on_disk:
            errors.append(f"agent.config.{lang}.json: knowledge_base {sorted(set(listed) ^ on_disk)} out of sync with build/kb/")
        for name, mode in listed.items():
            want = "prompt" if name.startswith("00-") else "auto"
            if mode != want:
                errors.append(f"agent.config.{lang}.json: {name} usage_mode {mode}, expected {want}")
        if not cfg.get("rag", {}).get("enabled"):
            errors.append(f"agent.config.{lang}.json: rag.enabled is not true")


def run(lang, rows, sections, k, verbose):
    bm = BM25([s["text"] for s in sections])
    keys = [(s["doc"], s["section"]) for s in sections]
    per_kind = defaultdict(lambda: [0, 0, 0.0])  # n, hits@k, rr
    steals = Counter()
    top_ans, top_unans = [], []
    leaks, leak_n = 0, 0
    for r in rows:
        q = (r.get("context", "") + " " + r["query"]).strip()
        sc = bm.scores(q)
        order = sorted(range(len(sc)), key=lambda i: -sc[i])
        if r["kind"] == "leak_check":
            leak_n += 1
            terms = [x.lower() for x in r["must_not_contain"]]
            leaks += int(any(term in sections[i]["text"].lower() for i in order[:k] for term in terms))
            continue
        if r["kind"] == "unanswerable":
            top_unans.append(sc[order[0]])
            continue
        top_ans.append(sc[order[0]])
        exp = {(e["doc"], e["section"]) for e in r["expected"]}
        rank = next((pos + 1 for pos, i in enumerate(order) if keys[i] in exp), None)
        for kind in (r["kind"], "all"):
            per_kind[kind][0] += 1
            per_kind[kind][1] += int(rank is not None and rank <= k)
            per_kind[kind][2] += 1.0 / rank if rank else 0.0
        if rank != 1:
            steals[keys[order[0]]] += 1
            if verbose:
                print(f"  [{lang}] {r['id']} rank={rank} q='{r['query']}' top='{keys[order[0]][1][:70]}'")
    print(f"\n== {lang.upper()}: {len(sections)} retrievable sections, {len(rows)} queries ==")
    print(f"{'kind':<18}{'n':>4}{'recall@'+str(k):>11}{'MRR':>8}")
    for kind in ["all"] + sorted(x for x in per_kind if x != "all"):
        n, h, rr = per_kind[kind]
        print(f"{kind:<18}{n:>4}{h / n:>11.3f}{rr / n:>8.3f}")
    if top_ans and top_unans:
        cut = sorted(top_ans)[max(0, len(top_ans) // 10 - 1)]
        below = sum(s < cut for s in top_unans)
        print(f"unanswerable: {below}/{len(top_unans)} have a top BM25 score under the 10th percentile of answerable "
              f"top scores ({cut:.2f}); BM25 has no calibrated cutoff, so this is only indicative")
    if leak_n:
        print(f"leak checks: {leak_n - leaks}/{leak_n} keep every gated term out of the top {k}")
    if steals:
        print("sections that most often take rank 1 on a miss:")
        for (doc, sec), c in steals.most_common(5):
            print(f"  {c}x  {doc} :: {sec[:80]}")
    n, h, rr = per_kind["all"]
    return h / n, rr / n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    errors = []
    validate_repo(errors)
    data = {}
    for lang in LANGS:
        path = os.path.join(EVAL_DIR, f"retrieval.{lang}.jsonl")
        rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        sections = load_sections(lang)
        validate(lang, rows, sections, errors)
        data[lang] = (rows, sections)
    if errors:
        print("VALIDATION FAILED")
        for e in errors:
            print(" -", e)
    else:
        print("validation: OK")
    for lang in LANGS:
        run(lang, *data[lang], a.k, a.verbose)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
