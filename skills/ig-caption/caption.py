#!/usr/bin/env python3
"""
caption.py - lint an Instagram caption and show exactly what the feed shows
before the "... more".

Instagram gives a caption about 125 characters in the feed and hides the rest
behind a tap. Almost every caption that fails, fails there: the hook is in
sentence three, or the first line is a greeting, or the whole thing opens on a
hashtag. This prints the visible window as a box so you can read it the way a
scrolling stranger does, then checks the eight things that are worth checking.

The 125-character cut is an approximation. The real number moves with the
device, the font size and where your line breaks fall, which is exactly why
you want a margin rather than a caption engineered to end at 125. Change it
with --truncate if you want to test a tighter one.

Usage
  python3 caption.py caption.txt
  python3 caption.py caption.txt --keywords "proposal software,client contract"
  pbpaste | python3 caption.py -
  python3 caption.py caption.txt --json
  python3 caption.py caption.txt --lang de     # force German (default: auto)

Language
  German captions get German calls to action ("Schreibt es in die
  Kommentare", "Speichert euch das"), German generic hashtags (#fürdich),
  umlauts in hashtags, euro amounts and spoken numbers as concrete markers.
  Because German capitalises every noun, a capital letter only counts as a
  name when the word stands without an article ("mit Wilma", not "das
  Vorzelt"). --lang auto picks German when the caption reads German.
"""

import argparse
import json
import re
import sys
import textwrap

LIMIT = 2200             # Instagram's hard caption limit.
TRUNCATE = 125           # Roughly where the feed cuts to "... more".
HASHTAG_LIMIT = 5        # Instagram's cap per post or reel since 18 Dec 2025,
                         # down from 30. Announced by the @Creators account:
                         # "using fewer (up to 5) more targeted hashtags,
                         # rather than many generic ones, can improve both your
                         # content's performance and people's experience".

HASHTAG_RE = re.compile(r"(?:^|\s)(#\w+)")         # \w: umlauts are part of a tag
MENTION_RE = re.compile(r"(?:^|\s)(@[A-Za-z0-9_.]+)")
LINK_RE = re.compile(r"https?://\S+|\bwww\.\S+|\b[a-z0-9-]+\.(?:com|co|io|net|org|ai|app|de|at|ch)/\S*",
                     re.IGNORECASE)
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿←-⇿️]")
CONCRETE_RE = re.compile(r"\$\s?\d|\b\d[\d,.]*\b|(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)

ASKS = [
    (re.compile(r"(?i)\bcomment (?:the word |\")?[A-Z0-9]{2,}\b"), "comment a keyword"),
    (re.compile(r"(?i)\b(?:dm|message) me\b"), "DM me"),
    (re.compile(r"(?i)\bsave (?:this|it)\b"), "save this"),
    (re.compile(r"(?i)\bshare (?:this|it)\b"), "share this"),
    (re.compile(r"(?i)\bfollow (?:me|for)\b"), "follow"),
    (re.compile(r"(?i)\blink in (?:my )?bio\b"), "link in bio"),
    (re.compile(r"(?i)\b(?:swipe|tap) (?:through|left|right|for|to)\b"), "swipe or tap"),
    (re.compile(r"(?i)\btell me\b|\bwhat would you\b|\bwhich one\b"), "answer a question"),
]

FILLER_TAGS = {"#viral", "#fyp", "#explore", "#explorepage", "#foryou", "#foryoupage",
               "#trending", "#instagood", "#love", "#follow", "#like4like", "#reels",
               "#reelsinstagram", "#viralreels", "#instadaily"}


# ---------------------------------------------------------------------------
# German

DE_HINT_WORDS = {
    "und", "nicht", "ich", "wir", "du", "ihr", "der", "die", "das", "ist",
    "ein", "eine", "einen", "mit", "auf", "für", "den", "dem", "zu", "von",
    "sich", "auch", "noch", "nur", "wenn", "aber", "haben", "hat", "sind",
    "kein", "keine", "uns", "unser", "unsere", "euch", "mal", "schon", "wie",
    "nach", "beim", "im", "zum", "zur", "dass", "oder", "wird", "wurde",
    "nie", "niemand", "nichts", "dich", "dir", "mich", "mir", "doch", "halt",
}
EN_HINT_WORDS = {
    "the", "and", "you", "your", "is", "are", "to", "of", "it", "that",
    "this", "with", "for", "not", "my", "we", "i", "have", "don't", "never",
    "how", "what", "why", "just", "on", "at", "be", "was", "they", "me",
    "our", "i'm", "it's", "can't", "from", "about", "who", "will",
}


def detect_lang(text):
    """'de' when the text reads German, else 'en'. Ties stay English."""
    low = HASHTAG_RE.sub(" ", text).lower()
    toks = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", low)
    de = sum(t in DE_HINT_WORDS or bool(re.search(r"[äöüß]", t)) for t in toks)
    en = sum(t in EN_HINT_WORDS for t in toks)
    return "de" if de > en else "en"


DE_NUMBER_RE = re.compile(r"€\s?\d|\b\d[\d.,]*\b")
DE_SPOKEN_RE = re.compile(
    r"(?i)\b(?:null|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|"
    r"zwanzig|dreißig|vierzig|fünfzig|hundert|tausend|dutzend|zweimal|dreimal|"
    r"euro|prozent)\b")
DE_DETERMINERS = {
    "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem",
    "einer", "eines", "kein", "keine", "keinen", "keinem", "keiner", "mein",
    "meine", "meinen", "meinem", "meiner", "dein", "deine", "deinen",
    "deinem", "deiner", "unser", "unsere", "unseren", "unserem", "unserer",
    "euer", "eure", "euren", "eurem", "eurer", "ihr", "ihre", "ihren",
    "ihrem", "ihrer", "sein", "seine", "seinen", "seinem", "seiner",
    "dieser", "diese", "dieses", "diesen", "diesem", "jeder", "jede",
    "jedes", "jeden", "jedem", "alle", "allen", "aller", "im", "am", "zum",
    "zur", "beim", "vom", "ins", "ans", "aufs", "unterm", "überm", "hinterm",
    "vorm", "welche", "welcher", "welches", "viele", "vielen", "manche",
    "kaum", "null", "zwei", "drei", "vier", "fünf",
}
DE_ABSTRACT = {
    "Abenteuer", "Freiheit", "Leben", "Moment", "Momente", "Erinnerung",
    "Erinnerungen", "Zeit", "Tipp", "Tipps", "Ding", "Dinge", "Sache",
    "Sachen", "Welt", "Natur", "Reise", "Glück", "Liebe", "Alltag", "Teil",
    "Art", "Weise", "Video", "Reel", "Post", "Beitrag", "Plan", "Idee",
    "Ideen", "Gefühl", "Lebensgefühl", "Inspiration", "Erlebnis",
    "Erlebnisse", "Spaß", "Lieben", "Leute", "Heute", "Morgen", "Ende",
    "Anfang", "Problem", "Probleme", "Fehler", "Chaos", "Wahrheit", "Sie",
    "Ihr", "Ihre", "Ihnen", "Ich", "Wir", "Du", "Langeweile", "Urlaub", "Kommentare", "Kommentaren",
}
DE_CAP_RE = re.compile(r"\b[A-ZÄÖÜ][a-zäöüß]{2,}\b")
DE_ABSTRACT_SUFFIX = re.compile(r"(?:heit|keit|ung|ungen|schaft|nis|ismus|tät)$")
DE_TOKEN_RE = re.compile(r"#\w+|[\wÀ-ÿ€$%'’-]+|[.!?:;\n]")


def de_names(text):
    """Capitalised words that read as names or concrete things in German."""
    toks = DE_TOKEN_RE.findall(text)
    found = []
    for i, tok in enumerate(toks):
        if not DE_CAP_RE.fullmatch(tok) or tok in DE_ABSTRACT or DE_ABSTRACT_SUFFIX.search(tok):
            continue
        prev = toks[i - 1] if i else "."
        if prev in ".!?:;\n":
            continue
        if prev.lower() in DE_DETERMINERS or prev[0].isdigit():
            continue
        prev2 = toks[i - 2].lower() if i > 1 else ""
        if prev2 in DE_DETERMINERS and re.search(r"(?:e|en|er|es|em)$", prev):
            continue
        found.append(tok)
    return found


def concrete_markers(text, lang="en"):
    if lang != "de":
        return CONCRETE_RE.findall(text)
    return DE_NUMBER_RE.findall(text) + DE_SPOKEN_RE.findall(text) + de_names(text)


DE_ASKS = [
    # A question to the reader and "in die Kommentare" are one ask: comment.
    (re.compile(r"(?i)\b(?:schreib|schreibt|sagt|sag|verratet|verrat|erzählt|erzähl)\b[^.!?\n]{0,30}"
                r"\b(?:kommentare?n?|unten|uns|mir|mal)\b"
                r"|\b(?:was|wie|wer|welche[rsn]?|wo|wann)\b[^.!?\n]{0,60}\b(?:ihr|euch|eure[rnm]?|du|dir|dich|deine?[rnm]?)\b[^.!?\n]*\?"
                r"|\b(?:kommentier|kommentiert)\b|\bkommentiere?\s+(?:das wort|mit)\b"),
     "kommentieren / Frage beantworten"),
    (re.compile(r"(?i)\b(?:schreib|schreibt|schick|schickt)\s+(?:uns|mir)\s+(?:eine?\s+)?(?:dm|nachricht|pn)\b"),
     "DM schreiben"),
    (re.compile(r"(?i)\b(?:speicher|speichert|speichere)\b[^.!?\n]{0,20}\b(?:das|den|dir|euch|es|ihn)\b"),
     "speichern"),
    (re.compile(r"(?i)\b(?:teil|teilt|schick|schickt)\b[^.!?\n]{0,25}\b(?:das|den|es|ihn)\b[^.!?\n]{0,30}\b(?:an|mit)\b"),
     "teilen"),
    (re.compile(r"(?i)\b(?:folg|folgt|folge)\s+(?:uns|mir|für)\b"), "folgen"),
    (re.compile(r"(?i)\blink\s+in\s+(?:der|unserer|meiner)\s+bio\b"), "Link in Bio"),
    (re.compile(r"(?i)\b(?:wisch|wischt|swipe|swipt)\b"), "wischen"),
]

DE_FILLER_TAGS = {"#fürdich", "#fuerdich", "#fürdichseite", "#fy", "#viral",
                  "#trend", "#deutschland", "#instadeutschland", "#urlaub",
                  "#reisen", "#liebe", "#familie", "#folgen", "#reelsdeutschland"}


def visible_window(text, cut):
    """What the feed shows. Instagram cuts mid-word, so this does too."""
    flat = text.strip()
    return flat if len(flat) <= cut else flat[:cut]


def render_box(window, truncated, out=sys.stdout, width=52):
    print("\n  WHAT THE FEED SHOWS", file=out)
    print("  +" + "-" * (width + 2) + "+", file=out)
    lines = []
    for raw in window.split("\n"):
        lines.extend(textwrap.wrap(raw, width) or [""])
    for line in lines[:8]:
        print(f"  | {line:<{width}} |", file=out)
    tail = "... more" if truncated else "(whole caption fits)"
    print("  +" + "-" * (width + 2 - len(tail) - 2) + f" {tail} " + "+", file=out)


def analyse(text, cut=TRUNCATE, keywords=None, lang="auto"):
    text = text.rstrip()
    if lang == "auto":
        lang = detect_lang(text)
    stripped = text.strip()
    chars = len(stripped)
    lines = [l for l in stripped.split("\n")]
    first_line = lines[0].strip() if lines else ""
    tags = HASHTAG_RE.findall(stripped)
    mentions = MENTION_RE.findall(stripped)
    links = LINK_RE.findall(stripped)
    emoji = EMOJI_RE.findall(stripped)
    window = visible_window(stripped, cut)
    truncated = chars > cut
    ask_list = ASKS + DE_ASKS if lang == "de" else ASKS
    asks = [name for pattern, name in ask_list if pattern.search(stripped)]
    filler_tags = FILLER_TAGS | DE_FILLER_TAGS if lang == "de" else FILLER_TAGS
    filler = [t for t in tags if t.lower() in filler_tags]
    keywords = [k.strip() for k in (keywords or []) if k.strip()]

    checks = []

    def add(name, status, detail):
        checks.append({"check": name, "status": status, "detail": detail})

    add("LENGTH", "FAIL" if chars > LIMIT else "PASS",
        f"{chars} / {LIMIT} characters" + (f", {chars - LIMIT} over the limit"
                                           if chars > LIMIT else ""))

    if not first_line:
        add("FIRST LINE", "FAIL", "the caption opens on a blank line")
    elif first_line.startswith("#") or first_line.startswith("@"):
        add("FIRST LINE", "FAIL",
            "opens on a hashtag or a mention, which is the one position worth a sentence")
    elif len(first_line) > cut:
        add("FIRST LINE", "WARN",
            f"{len(first_line)} characters, so it gets cut at {cut} mid-thought. "
            "Fine if the cut is a cliffhanger, bad if it is a subordinate clause")
    else:
        add("FIRST LINE", "PASS", f"{len(first_line)} characters, lands whole")

    # The feed cuts mid-word; a half word ("Wil") is not a name.
    whole = re.sub(r"\w+$", "", window) if truncated and stripped[len(window):len(window) + 1].isalnum() else window
    concrete = concrete_markers(whole, lang)
    add("HOOK IS CONCRETE", "PASS" if concrete else "WARN",
        f"{len(concrete)} number(s) or name(s) in the visible window"
        + (f": {', '.join(concrete[:3])}" if concrete and lang == "de" else "")
        + ("" if concrete else " - nothing checkable before the tap"))

    if len(tags) > HASHTAG_LIMIT:
        add("HASHTAGS", "FAIL", f"{len(tags)} tags, over Instagram's cap of {HASHTAG_LIMIT}. "
                                "Tags past the fifth do not count and the block reads as old")
    elif len(tags) == HASHTAG_LIMIT and filler:
        add("HASHTAGS", "WARN", f"{len(tags)} tags, at the cap, and "
                                f"{len(filler)} of them generic. Spend the five on topics")
    elif filler:
        add("HASHTAGS", "WARN", f"{len(tags)} tags, {len(filler)} of them generic "
                                f"({', '.join(filler[:3])}). Those describe nothing")
    else:
        add("HASHTAGS", "PASS", f"{len(tags)} tag(s)" + (f": {' '.join(tags)}" if tags else ""))

    if not tags:
        add("TAG PLACEMENT", "PASS", "no tags to place")
    elif any(re.search(r"(?:^|\s)" + re.escape(t) + r"\b", window) for t in tags):
        add("TAG PLACEMENT", "WARN", "a hashtag is inside the visible window, "
                                     "spending feed space on a label")
    else:
        add("TAG PLACEMENT", "PASS", "tags are below the fold")

    add("LINKS", "WARN" if links else "PASS",
        f"{len(links)} link(s) in the caption, and captions are not clickable. "
        f"Move it to the bio or the DM" if links else "no dead links in the body")

    if len(asks) == 1:
        add("ONE ASK", "PASS", f"one call to action: {asks[0]}")
    elif not asks:
        add("ONE ASK", "WARN", "no call to action. Decide what this post is for")
    else:
        add("ONE ASK", "WARN", f"{len(asks)} asks ({', '.join(asks)}). "
                               "Two asks is the same as none")

    density = len(emoji) * 100 / max(chars, 1)
    add("EMOJI", "WARN" if density > 4 else "PASS",
        f"{len(emoji)} emoji, {density:.1f} per 100 characters"
        + (" - reads as decoration" if density > 4 else ""))

    if keywords:
        low = stripped.lower()
        found = [k for k in keywords if k.lower() in low]
        missing = [k for k in keywords if k.lower() not in low]
        in_window = [k for k in found if k.lower() in window.lower()]
        status = "PASS" if not missing else ("WARN" if found else "FAIL")
        add("SEARCH TERMS", status,
            f"{len(found)}/{len(keywords)} present"
            + (f", {len(in_window)} in the visible window" if found else "")
            + (f". Missing: {', '.join(missing)}" if missing else ""))

    fails = sum(1 for c in checks if c["status"] == "FAIL")
    warns = sum(1 for c in checks if c["status"] == "WARN")
    verdict = "FIX" if fails else ("REVIEW" if warns else "READY")

    return {
        "lang": lang,
        "characters": chars, "limit": LIMIT, "truncate_at": cut,
        "visible": window, "truncated": truncated,
        "first_line_chars": len(first_line),
        "hashtags": tags, "mentions": mentions, "links": links,
        "emoji": len(emoji), "asks": asks,
        "checks": checks, "verdict": verdict,
    }


def render(a, out=sys.stdout):
    head = (f"CAPTION LINT  ·  {a['characters']} / {a['limit']} chars  ·  "
            f"{len(a['hashtags'])} hashtags  ·  {len(a['asks'])} ask(s)")
    print("\n" + head, file=out)
    print("=" * max(len(head), 62), file=out)
    render_box(a["visible"], a["truncated"], out=out)
    print("", file=out)
    for c in a["checks"]:
        print(f"  {c['status']:<5} {c['check']:<17} {c['detail']}", file=out)
    print("-" * max(len(head), 62), file=out)
    print(f"  VERDICT  {a['verdict']}\n", file=out)


def main():
    ap = argparse.ArgumentParser(description="Lint an Instagram caption.")
    ap.add_argument("input", nargs="?", default="-", help="caption file, or - for stdin")
    ap.add_argument("--truncate", type=int, default=TRUNCATE,
                    help=f"characters shown before '... more' (default {TRUNCATE})")
    ap.add_argument("--keywords", default="", help="comma-separated terms you want to be found for")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lang", choices=["auto", "en", "de"], default="auto",
                    help="language of the caption (default: auto-detect)")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    a = analyse(raw, cut=args.truncate, keywords=args.keywords.split(","), lang=args.lang)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0 if a["verdict"] == "READY" else 1)


if __name__ == "__main__":
    main()
