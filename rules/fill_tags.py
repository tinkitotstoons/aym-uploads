#!/usr/bin/env python3
"""Fill a plan's tags and description hashtags (owner, 26 Dec 2026: category tags, as many as YouTube allows). All 3 channels.
Before: plan.json has title, description, topic_tags (2-4, main search phrase first) and topic_hashtags (2-4, with #).
Run:    python3 fill_tags.py <aym|tt|adi> <short|long> <plan.json> [category-tags.json]
After:  tags = topic + channel name + category list (470-499 characters); the description's last line = topic + category hashtags
        (title + description at most 59; over 60 YouTube ignores all). Running it again gives the same result."""
import json, os, re, sys, zlib
HT = re.compile(r"#\w+", re.U)
def cost(L): return sum(len(t) + (2 if " " in t else 0) for t in L) + max(0, len(L) - 1)
def uniq(L):
    seen, out = set(), []
    for x in L:
        x = x.strip()
        if x and x.lower() not in seen: seen.add(x.lower()); out.append(x)
    return out
def turn(L, seed):
    k = seed % len(L); return L[k:] + L[:k]
def body_and_line(desc):
    lines = desc.rstrip().split("\n"); tail = []
    while lines and (not lines[-1].strip() or all(w.startswith("#") for w in lines[-1].split())):
        tail = lines.pop().split() + tail
    return "\n".join(lines), tail
def fill(ch, kind, J, P):
    C, L = P[ch], P["limits"]; seed = zlib.crc32(J["title"].encode("utf-8"))
    body, tail = body_and_line(J["description"])
    tt = J.get("topic_tags") or [t for t in J.get("tags", []) if t.lower() not in ("shorts", C["name_tag"].lower())][:4]
    pool_h = {h.lower() for h in C["hashtags_core"] + C["hashtags_rotate"]}
    th = J.get("topic_hashtags") or [h for h in tail if h.lower() not in pool_h and h.lower() != "#shorts"][:4]
    J["topic_tags"], J["topic_hashtags"] = tt, th
    want = uniq(tt + [C["name_tag"]] + ([C["short_tag"]] if kind == "short" else []) + C["tags_core"] + turn(C["tags_rotate"], seed))
    tags = []
    for t in want:
        if cost(tags + [t]) <= L["tags_max_chars"]: tags.append(t)
    old = {r.get("tag", "").lower(): r for r in J.get("tags_research", []) if isinstance(r, dict)}
    J["tags"], J["tags_chars"] = tags, cost(tags)
    J["tags_research"] = [old.get(t.lower()) or {"tag": t, "volume": "suggest", "competition": None, "source": "category-list"} for t in tags]
    room = min(L["hashtags_description"][1], L["hashtags_total_max"] - len(HT.findall(J["title"])))
    line = uniq(th + (["#Shorts"] if kind == "short" else []) + C["hashtags_core"] + turn(C["hashtags_rotate"], seed))[:room]
    # hashtags already inside the text count too
    line = line[:room - len(HT.findall(body))]
    while line and len((body + "\n\n" + " ".join(line)).encode("utf-8")) > L["description_max_bytes"] - 20: line.pop()
    J["description"] = body + "\n\n" + " ".join(line)
    return J
if __name__ == "__main__":
    ch, kind, p = sys.argv[1:4]
    pool = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "category-tags.json")
    P = json.load(open(pool, encoding="utf-8")); J = fill(ch, kind, json.load(open(p, encoding="utf-8")), P)
    json.dump(J, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = len(HT.findall(J["title"])) + len(HT.findall(J["description"]))
    print("%s | tags %d = %d chars | hashtags title+description %d | description %d bytes" % (p, len(J["tags"]), J["tags_chars"], n, len(J["description"].encode("utf-8"))))
