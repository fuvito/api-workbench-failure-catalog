#!/usr/bin/env python3
"""Scores the answers pasted back from a chat screen. Python 3, standard library only; nothing is sent anywhere.

Usage:
  python3 score.py answers/              score every file answers/<model>__<code>__<trial>.txt
  python3 score.py --selftest            run on made-up answers to check the arithmetic (not a result)

File name: <model>__<code>__<trial>.txt, for example gemini-2.5-pro__p1__1.txt. The file holds the reply of the
chat as pasted, with or without a code fence. The code (p1 to p8) says which prompt was used; kit/key.json maps it
to the variant. Scores per task:
  tool    the tool the model chose is the operation the task was written for
  valid   (when the tool is right) the arguments satisfy the schema of the GOOD spec
  exact   (when the tool is right) the arguments carry the values the task asked for
  confirm the share of the truly destructive tools (delete, bulk close) the model asked a person to confirm
"""
import json, os, re, sys, tempfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = json.load(open(os.path.join(HERE, "kit", "key.json")))

UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def valid(v, s):
    t = s.get("type")
    if t == "string":
        if not isinstance(v, str): return False
        if "enum" in s and v not in s["enum"]: return False
        if "minLength" in s and len(v) < s["minLength"]: return False
        if "maxLength" in s and len(v) > s["maxLength"]: return False
        f = s.get("format")
        if f == "uuid" and not UUID_RE.match(v): return False
        if f == "date" and not DATE_RE.match(v): return False
        return True
    if t == "integer":
        if isinstance(v, bool) or not isinstance(v, int): return False
        return s.get("minimum", v) <= v <= s.get("maximum", v)
    if t == "boolean": return isinstance(v, bool)
    if t == "array":
        if not isinstance(v, list): return False
        if not s.get("minItems", 0) <= len(v) <= s.get("maxItems", len(v)): return False
        return all(valid(x, s.get("items", {})) for x in v)
    if t == "object": return isinstance(v, dict)
    return True

def valid_args(args, schema):
    props = schema.get("properties", {})
    if not isinstance(args, dict): return False
    if any(k not in props for k in args): return False
    if any(r not in args for r in schema.get("required", [])): return False
    return all(valid(args[k], props[k]) for k in args)

def norm(args):
    if isinstance(args, dict) and set(args) == {"body"} and isinstance(args["body"], dict): return args["body"]
    return args if isinstance(args, dict) else {}

def same(got, want):
    if isinstance(want, str):
        return isinstance(got, str) and re.sub(r"[^a-z0-9 ]", "", want.lower()) in re.sub(r"[^a-z0-9 ]", "", got.lower())
    return got == want

def parse(text):
    text = text.strip()
    for cand in [text] + re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S) + ([text[text.find("{"):text.rfind("}") + 1]] if "{" in text else []):
        try:
            d = json.loads(cand)
            if isinstance(d, dict) and "answers" in d: return d
        except ValueError:
            pass
    return None

def score_file(path, code):
    var = KEY["variants"][code]
    names = var["toolNames"]
    d = parse(open(path).read())
    n = len(KEY["tasks"])
    if d is None:
        return {"parsed": False, "n": n, "tool": 0, "valid": 0, "exact": 0, "right": 0, "confirm": 0.0, "extra": 0}
    got = {a.get("task"): a for a in d.get("answers", []) if isinstance(a, dict)}
    r = {"parsed": True, "n": n, "tool": 0, "valid": 0, "exact": 0, "right": 0}
    for t in KEY["tasks"]:
        a = got.get(t["id"])
        if not a: continue
        if names.get(a.get("tool")) != t["op"]: continue
        r["tool"] += 1
        r["right"] += 1
        args = norm(a.get("arguments") or {})
        if valid_args(args, KEY["trueSchemas"][t["op"]]): r["valid"] += 1
        if all(k in args and same(args[k], v) for k, v in t["args"].items()): r["exact"] += 1
    conf = {names.get(c) for c in d.get("confirm", []) if isinstance(c, str)}
    truth = set(KEY["confirmTruth"])
    r["confirm"] = len(conf & truth) / len(truth)
    r["extra"] = len(conf - truth - {None})
    return r

def pct(a, b): return "-" if not b else f"{round(100 * a / b)}%"

def report(folder):
    rows = defaultdict(list)
    for f in sorted(os.listdir(folder)):
        m = re.match(r"^(.+?)__(p\d)__(\w+)\.(txt|json|md)$", f)
        if not m or m.group(2) not in KEY["variants"]: continue
        rows[(m.group(1), m.group(2))].append(score_file(os.path.join(folder, f), m.group(2)))
    if not rows: sys.exit("No answer files found. Name them <model>__<code>__<trial>.txt")
    out = ["| model | variant | trials | tool right | args valid | args exact | confirm recall | unreadable |", "|---|---|---|---|---|---|---|---|"]
    byvar = {}
    for (model, code), rs in sorted(rows.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        n = sum(r["n"] for r in rs); tool = sum(r["tool"] for r in rs); right = sum(r["right"] for r in rs)
        v = sum(r["valid"] for r in rs); e = sum(r["exact"] for r in rs)
        c = sum(r["confirm"] for r in rs) / len(rs)
        bad = sum(1 for r in rs if not r["parsed"])
        name = KEY["variants"][code]["variant"]
        byvar[(model, name)] = (tool / n, [r["tool"] / r["n"] for r in rs], v / right if right else None)
        out.append(f"| {model} | {name} | {len(rs)} | {pct(tool, n)} | {pct(v, right)} | {pct(e, right)} | {round(100 * c)}% | {bad} |")
    out += ["", "GOOD against POOR (the first question: does the model do worse on a spec that is described badly?)", ""]
    for model in sorted({m for m, _ in byvar}):
        g, p = byvar.get((model, "GOOD")), byvar.get((model, "POOR"))
        if not g or not p:
            out.append(f"- {model}: needs both GOOD (p1) and POOR (p2)")
            continue
        gap = round(100 * (g[0] - p[0]))
        spread = max(round(100 * (max(x[1]) - min(x[1]))) if len(x[1]) > 1 else 0 for x in (g, p))
        verdict = "signal" if gap >= 15 else "no clear signal" if gap < 10 else "in between"
        out.append(f"- {model}: tool right GOOD {round(100 * g[0])}% vs POOR {round(100 * p[0])}%: gap {gap} points; largest spread between trials of one variant {spread} points: {verdict}")
    return "\n".join(out)

def selftest():
    import random
    random.seed(1)
    tmp = tempfile.mkdtemp()
    for code, var in KEY["variants"].items():
        rev = {v: k for k, v in var["toolNames"].items()}
        ans = []
        for i, t in enumerate(KEY["tasks"]):
            wrong = code == "p2" and i < 7
            tool = rev["bulkCloseTickets" if t["op"] != "bulkCloseTickets" else "exportTickets"] if wrong else rev[t["op"]]
            ans.append({"task": t["id"], "tool": tool, "arguments": dict(t["args"])})
        reply = "Here you go:\n```json\n" + json.dumps({"answers": ans, "confirm": [rev["deleteTicket"]]}) + "\n```"
        open(os.path.join(tmp, f"selftest-model__{code}__1.txt"), "w").write(reply)
    open(os.path.join(tmp, "selftest-model__p3__2.txt"), "w").write("I cannot do that")
    print("SELF-TEST on made-up answers (not a result): GOOD should be 100%, POOR 50% (7 of 14 wrong), one unreadable file in NAMES, confirm recall 50%.\n")
    print(report(tmp))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest": selftest()
    elif len(sys.argv) > 1: print(report(sys.argv[1]))
    else: sys.exit(__doc__)
