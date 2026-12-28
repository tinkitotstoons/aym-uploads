#!/usr/bin/env python3
"""Fill a plan's title hashtags, tags and description hashtags (owner, 28 Dec 2026: 4 fixed hashtags in every title, 50 in all). All 3 channels.
Before: plan.json has title, description, topic_tags (2-4, main search phrase first) and topic_hashtags (2, with #).
Run:    python3 fill_tags.py <aym|tt|adi> <short|long> <plan.json> [category-tags.json]
After:  title = its words + the channel's 4 fixed hashtags (max 100 characters; too long = stops, shorten the words)
        tags = topic + channel name + category list (470-499 characters)
        the description's last line = 2 topic + channel + (#Shorts) + the most used hashtags of the niche = 46; with the title exactly 50.
        Running it again gives the same result."""
import json, os, re, sys, zlib
HT = re.compile(r"#\w+", re.U)
def cost(L): return sum(len(t) + (2 if " " in t else 0) for t in L) + max(0, len(L) - 1)
def size(t): return len(t.encode("utf-16-le")) // 2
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
    C, L = P[ch], P["limits"]
    words = re.sub(r"\s+", " ", HT.sub("", J["title"])).strip(); seed = zlib.crc32(words.encode("utf-8"))
    title = words + " " + " ".join(C["hashtags_title"])
    if size(title) > 100: sys.exit("TITLE TOO LONG: %d characters with the 4 hashtags; shorten the words by %d" % (size(title), size(title) - 100))
    J["title"] = title
    body, tail = body_and_line(J["description"])
    if HT.findall(body): sys.exit("hashtag inside the description text: take it out")
    tt = J.get("topic_tags") or [t for t in J.get("tags", []) if t.lower() not in ("shorts", C["name_tag"].lower())][:4]
    pool = {h.lower() for h in C["hashtags_title"] + C["hashtags_ranked"] + [C["hashtag_name"], "#Shorts"]}
    th = [h for h in (J.get("topic_hashtags") or tail) if h.lower() not in pool][:L["topic_hashtags"]]
    J["topic_tags"], J["topic_hashtags"] = tt, th
    want = uniq(tt + [C["name_tag"]] + ([C["short_tag"]] if kind == "short" else []) + C["tags_core"] + turn(C["tags_rotate"], seed))
    tags = []
    for t in want:
        if cost(tags + [t]) <= L["tags_max_chars"]: tags.append(t)
    old = {r.get("tag", "").lower(): r for r in J.get("tags_research", []) if isinstance(r, dict)}
    J["tags"], J["tags_chars"] = tags, cost(tags)
    J["tags_research"] = [old.get(t.lower()) or {"tag": t, "volume": "suggest", "competition": None, "source": "category-list"} for t in tags]
    line = uniq(th + [C["hashtag_name"]] + (["#Shorts"] if kind == "short" else []) + C["hashtags_ranked"])[:L["hashtags_description"]]
    J["description"] = body + "\n\n" + " ".join(line)
    n = len(J["description"].encode("utf-8"))
    if n > L["description_max_bytes"]: sys.exit("DESCRIPTION TOO LONG: %d bytes, max %d: shorten the text" % (n, L["description_max_bytes"]))
    return J
if __name__ == "__main__":
    ch, kind, p = sys.argv[1:4]
    pool = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "category-tags.json")
    P = json.load(open(pool, encoding="utf-8")); J = fill(ch, kind, json.load(open(p, encoding="utf-8")), P)
    json.dump(J, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = len(HT.findall(J["title"])) + len(HT.findall(J["description"]))
    print("%s | title %d characters | tags %d = %d chars | hashtags title+description %d | description %d bytes" % (p, size(J["title"]), len(J["tags"]), J["tags_chars"], n, len(J["description"].encode("utf-8"))))
