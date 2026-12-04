#!/usr/bin/env python3
"""Count and check a social.txt (see INSTRUCTIONS.txt, SOCIAL POSTS).

Usage: python3 count-social.py <social.txt> [--article <wordpress.html>] [--write]

Counts each section with [POST LINK] and [PDF LINK] counted as typed and
any real http/https URL counted as 23 characters (the X rule, used for
every platform so the counts are comparable). Checks the limits, hashtags,
headings, and placeholders, and prints one "Characters: N" value per
section. With --write it puts or refreshes the "Characters: N" line after
each section in the file. With --article it also checks each section is no
longer than the article's plain text. On X, either placeholder alone is
enough. Exit code 1 if any check fails.
"""
import html
import re
import sys

HEADINGS = ["Facebook:", "LinkedIn Personal:", "LinkedIn Company:", "X:"]
LIMITS = {"Facebook:": 63206, "LinkedIn Personal:": 3000, "LinkedIn Company:": 3000, "X:": 280}
LINK_LEN = 23
PLACEHOLDERS = ["[POST LINK]", "[PDF LINK]"]


def count(text: str) -> int:
    # Placeholders count as typed. A real http/https URL counts as 23.
    text = re.sub(r"https?://\S+", "x" * LINK_LEN, text)
    return len(text)


def parse(raw: str):
    lines = raw.replace("\r\n", "\n").split("\n")
    sections, current = [], None
    for line in lines:
        if line.strip() in HEADINGS:
            current = [line.strip(), []]
            sections.append(current)
        elif current is not None and not re.match(r"^\s*Characters:\s*\d+\s*$", line):
            current[1].append(line)
    return [(h, "\n".join(body).strip("\n")) for h, body in sections]


def article_text(path: str) -> str:
    raw = open(path, encoding="utf-8").read()
    raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    path = args[0]
    article = None
    if "--article" in args:
        article = article_text(args[args.index("--article") + 1])
    write = "--write" in args
    raw = open(path, encoding="utf-8").read()
    sections = parse(raw)
    problems = []
    if [h for h, _ in sections] != HEADINGS:
        problems.append(f"Headings must be exactly, in order: {', '.join(HEADINGS)} (found {[h for h, _ in sections]})")
    has_pdf = "[PDF LINK]" in raw
    out = []
    for h, body in sections:
        n = count(body)
        out.append((h, body, n))
        print(f"{h:<20} Characters: {n}  (limit {LIMITS.get(h, '?')})")
        if n > LIMITS.get(h, 0):
            problems.append(f"{h} is {n} characters, over the {LIMITS[h]} limit")
        if article is not None and n > len(article):
            problems.append(f"{h} ({n}) is longer than the article ({len(article)})")
        if h == "X:":
            if not any(p in body for p in PLACEHOLDERS):
                problems.append(f"{h} needs [POST LINK] or [PDF LINK] (either alone is fine)")
        else:
            if "[POST LINK]" not in body:
                problems.append(f"{h} is missing [POST LINK]")
            if has_pdf and "[PDF LINK]" not in body:
                problems.append(f"{h} is missing [PDF LINK] (other sections have it)")
        tags = re.findall(r"(?<![\w&])#\w+", body)
        if len(tags) > 3:
            problems.append(f"{h} has {len(tags)} hashtags (max 3)")
        if tags and not re.search(r"(#\w+\s*)+$", body.strip()):
            problems.append(f"{h}: hashtags must be at the end")
        if re.search(r"(\*\*|__|^#{1,6} |<[a-z/][^>]*>|\[[^\]]+\]\(https?://)", body, re.M):
            problems.append(f"{h} contains markdown or HTML")
        if re.search(r"https?://", body):
            problems.append(f"{h} contains a real URL; use [POST LINK] / [PDF LINK]")
    if write and sections:
        text = "\n\n".join(f"{h}\n{body}\nCharacters: {n}" for h, body, n in out) + "\n"
        open(path, "w", encoding="utf-8").write(text)
        print(f"Wrote Characters lines to {path}")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
