#!/usr/bin/env python3
"""Validate every question pack in this repository.

Usage: python3 tools/validate.py [bank]   (default bank: clf)
Exits non-zero and prints the problems if anything is wrong.
"""
import json, re, sys, pathlib

DOMAINS = {
    "clf": {
        "Cloud Concepts",
        "Security and Compliance",
        "Cloud Technology and Services",
        "Billing, Pricing, and Support",
    },
    "saa": {
        "Design Secure Architectures",
        "Design Resilient Architectures",
        "Design High-Performing Architectures",
        "Design Cost-Optimized Architectures",
    },
}

# Judgement questions (see AUTHORING.md): kind, level and the shortest "given" per level.
KINDS = {"swap", "defect", "incident", "hearing"}
MIN_GIVEN = {1: 30, 2: 150, 3: 150}


def filled(v):
    return isinstance(v, str) and bool(v.strip())


def check_judgement(q, where):
    """Extra rules for a question that carries "kind"."""
    out = []
    kind, level = q.get("kind"), q.get("level")
    if kind not in KINDS:
        out.append(f"{where}: unknown kind {kind!r}")
    if type(level) is not int or level not in MIN_GIVEN:
        out.append(f"{where}: level must be 1, 2 or 3")
    else:
        if (level == 3) != (kind == "hearing"):
            out.append(f"{where}: level 3 and kind 'hearing' must go together")
        given = q.get("given")
        if not filled(given) or len(given) < MIN_GIVEN[level]:
            out.append(f"{where}: level {level} needs a 'given' of {MIN_GIVEN[level]}+ characters")
    if (kind == "swap") != filled(q.get("change")):
        out.append(f"{where}: 'change' is required for swap and not allowed otherwise")
    if isinstance(q.get("answer"), list) and len(q["answer"]) != 1:
        out.append(f"{where}: judgement questions have exactly one answer")
    en = q.get("en")
    if not isinstance(en, dict):
        out.append(f"{where}: missing en")
        return out
    for k in ("task_ja", "model"):
        if not filled(en.get(k)):
            out.append(f"{where}: en.{k} is missing")
    if filled(en.get("model")) and len(en["model"].split()) < 8:
        out.append(f"{where}: en.model needs 8+ words")
    checks = en.get("checks")
    if not isinstance(checks, list) or not 2 <= len(checks) <= 3 or not all(filled(c) for c in checks):
        out.append(f"{where}: en.checks needs 2 or 3 items")
    return out

def main():
    bank = sys.argv[1] if len(sys.argv) > 1 else "clf"
    if bank not in DOMAINS:
        sys.exit(f"unknown bank {bank!r}; use one of {', '.join(sorted(DOMAINS))}")
    root = pathlib.Path(__file__).resolve().parent.parent / bank
    index = json.loads((root / "index.json").read_text(encoding="utf-8"))
    problems, ids, total = [], {}, 0
    for name in index["packs"]:
        if not re.fullmatch(r"pack-\d{3}\.json", name):
            problems.append(f"{name}: file name must be pack-NNN.json")
            continue
        path = root / name
        if not path.exists():
            problems.append(f"{name}: listed in index.json but missing")
            continue
        pack = json.loads(path.read_text(encoding="utf-8"))
        for q in pack.get("questions", []):
            qid = q.get("id", "?")
            if q.get("retired"):
                continue
            total += 1
            where = f"{name}:{qid}"
            if qid in ids and ids[qid] != name:
                problems.append(f"{where}: id already used in {ids[qid]}")
            ids[qid] = name
            if not re.fullmatch(rf"{bank}-\d{{3,}}", str(qid)):
                problems.append(f"{where}: id must look like {bank}-001")
            if q.get("domain") not in DOMAINS[bank]:
                problems.append(f"{where}: unknown domain {q.get('domain')!r}")
            if "kind" in q:
                problems.extend(check_judgement(q, where))
            elif bank == "saa":
                problems.append(f"{where}: saa questions need kind")
            opts = q.get("options", [])
            ans = q.get("answer", [])
            if not isinstance(ans, list) or not ans or len(set(ans)) != len(ans):
                problems.append(f"{where}: answer must be a non-empty list without repeats")
                continue
            if not all(isinstance(a, int) and 0 <= a < len(opts) for a in ans):
                problems.append(f"{where}: answer index out of range")
            m = re.search(r"(\d)つ選べ", q.get("q", ""))
            if len(ans) > 1:
                if len(opts) < 5:
                    problems.append(f"{where}: multi-answer questions need 5+ options")
                if not m or int(m.group(1)) != len(ans):
                    problems.append(f"{where}: question text must end with 「{len(ans)}つ選べ。」")
            else:
                if len(opts) != 4:
                    problems.append(f"{where}: single-answer questions need exactly 4 options")
                if m:
                    problems.append(f"{where}: single-answer question says 「つ選べ」")
            for i, o in enumerate(opts):
                for k in ("text", "summary", "why", "use"):
                    if not isinstance(o, dict) or not o.get(k):
                        problems.append(f"{where}: option {i + 1} missing {k}")
            if not q.get("point"):
                problems.append(f"{where}: missing point")
            # clf packs from pack-008 on, and every saa pack, must carry both dates.
            if bank != "clf" or int(name[5:8]) >= 8:
                for k in ("added", "verified"):
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(q.get(k, ""))):
                        problems.append(f"{where}: {k} must be YYYY-MM-DD")
            docs = q.get("docs") or []
            if not docs or not all(re.match(r"https://(docs\.aws\.amazon\.com|aws\.amazon\.com|calculator\.aws|repost\.aws)/", u) for u in docs):
                problems.append(f"{where}: docs must be official AWS URLs")
    if problems:
        print("\n".join(problems))
        print(f"\n{len(problems)} problem(s)")
        sys.exit(1)
    highest = max(ids, key=lambda s: int(s.split("-")[1]), default="none")
    print(f"OK: {len(index['packs'])} packs, {total} questions, highest id {highest}")

if __name__ == "__main__":
    main()
