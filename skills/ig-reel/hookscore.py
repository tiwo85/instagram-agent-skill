#!/usr/bin/env python3
"""
hookscore.py - score the first line of a Reel on the five things strong hooks
have in common, and rank a batch of them against each other.

What this is:  five local heuristics, computed on your machine from the text
alone. They measure properties that hooks which hold attention tend to share -
a length you can say in under three seconds, a concrete marker, something at stake,
the payload at the front rather than the back, and a viewer to aim it at.

What this is NOT:  a view predictor. It was tested against 74 real short-form
hooks, transcribed from the first three seconds of the top eight and bottom
eight performers on five channels. Separating a real hook from a deliberately
bad one it does well: AUC 0.83, and 9 of 10 written-to-be-bad hooks scored
below the real median. Separating a good creator's hits from that same
creator's misses it barely does at all: AUC 0.56, where 0.50 is a coin flip.

So use it for what it measured well. It catches greetings, preambles, hooks
with nothing concrete in them and hooks that take five seconds to say. It will
not tell you which of two decent hooks will travel, and nothing that reads text
can, because that is decided by your face, your edit, your audio and who
Instagram shows it to. Trust the retention graph over this script.

Each check returns 0 to 100. Higher is better.

Usage
  python3 hookscore.py hooks.txt              # one hook per line, ranked
  python3 hookscore.py --hook "I lost $18,000 on one missing contract."
  pbpaste | python3 hookscore.py -
  python3 hookscore.py hooks.txt --json
  python3 hookscore.py hooks.txt --lang de     # force German (default: auto)

Language
  German hooks get their own word lists: tension words ("nie", "vergessen",
  "kein"), spoken numbers ("drei", "zwanzig"), euro amounts, "du/ihr/euch"
  as viewer address, "wir/ich" as first person, German greetings and
  preambles. German capitalises every noun, so a capital letter alone does
  not count as a name there: a capitalised word only counts when it stands
  without an article in front ("mit Wilma", not "das Vorzelt"). --lang auto
  picks German when the text reads German and English otherwise, and English
  scoring is exactly what it was before.
"""

import argparse
import json
import re
import statistics
import sys

WORD_RE = re.compile(r"[A-Za-z0-9À-ÖØ-öø-ÿ$€%'’-]+")
NUMBER_RE = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?"                       # money, whole
    r"|\b\d[\d,]*(?:\.\d+)?\s?"                      # a figure, with or
    r"(?:%|k\b|x\b|hrs?\b|hours?\b|mins?\b|minutes?\b"  # without a unit
    r"|days?\b|weeks?\b|months?\b|years?\b)?",
    re.IGNORECASE)
PROPER_RE = re.compile(r"(?<!^)\b[A-Z][a-z]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")

# Spoken hooks say their numbers out loud. "Zero dollars" and "twenty grand"
# are as concrete as "$0" and "$20,000", and counting only digits missed them.
# "one" and "first" are deliberately absent: they are filler far more often
# than they are a quantity.
SPOKEN_NUMBERS = {
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
    "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
    "billion", "dozen", "half", "twice", "triple",
}
MONEY_WORDS = {
    "dollars", "dollar", "bucks", "grand", "percent", "cents",
    "millionaire", "billionaire", "revenue", "profit", "salary", "rent",
}

# Words that put something on the line. A hook with none of these is a
# statement; a hook with one is a reason to keep watching.
STAKES = {
    "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
    "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
    "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
    "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
    "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
    "saved", "first",
    "banned", "illegal", "worst", "hate", "hated", "wasted", "waste", "scam",
    "lie", "lied", "lying", "truth", "secret", "hidden", "stole", "stolen",
    "before", "until", "instead", "but", "except", "unless", "problem",
    "risk", "danger", "warning", "regret", "wish", "should", "shouldn't",
    "still", "already", "only", "without", "versus", "vs", "actually",
}

# Openers that spend the first second saying nothing.
WEAK_OPENERS = [
    "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright",
    "welcome", "today", "basically", "honestly", "look", "listen", "um",
    "just", "let", "lets", "let's", "i wanted", "i want", "one of",
    "have you", "did you", "do you", "are you", "in this", "in today",
    "the thing", "a lot", "there is", "there are", "this is", "it is",
    "as a", "when it", "if you've", "you know",
]

# Imperatives that earn the front position.
IMPERATIVES = {
    "stop", "steal", "copy", "delete", "try", "watch", "read", "save",
    "use", "build", "make", "write", "send", "take", "start", "quit",
    "never", "always", "don't", "dont", "do", "put", "run", "check",
}

DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll)"),
     "Opens with \"stop scrolling\". Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome )"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE,
     "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE,
     "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]


# ---------------------------------------------------------------------------
# German. Same five properties, German words. Tuned on DACH family/camping
# hooks; edit freely, it is meant to be yours.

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
    low = text.lower()
    toks = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", low)
    de = sum(t in DE_HINT_WORDS or bool(re.search(r"[äöüß]", t)) for t in toks)
    en = sum(t in EN_HINT_WORDS for t in toks)
    return "de" if de > en else "en"


DE_NUMBER_RE = re.compile(
    r"€\s?\d[\d.]*(?:,\d+)?"                                  # €18.000
    r"|\b\d[\d.]*(?:,\d+)?\s?"                                # a figure, with or
    r"(?:€|%|euro\b|prozent\b|x\b|std\b|stunden?\b|min\b|minuten?\b"  # without a unit
    r"|sek\b|sekunden?\b|tagen?\b|tage\b|wochen?\b|monaten?\b|monate\b"
    r"|jahren?\b|jahre\b|km\b|kilometer\b|grad\b|meter\b|liter\b|kinder\b)?",
    re.IGNORECASE)

# "ein/eine" and "erste" left out for the same reason as "one" and "first".
DE_SPOKEN_NUMBERS = {
    "null", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun",
    "zehn", "elf", "zwölf", "fünfzehn", "zwanzig", "dreißig", "vierzig",
    "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig", "hundert",
    "tausend", "million", "millionen", "dutzend", "halb", "halbe", "halben",
    "doppelt", "zweimal", "dreimal", "viermal", "fünfmal", "zehnmal",
    "hundertmal", "tausendmal",
}
DE_MONEY_WORDS = {
    "euro", "cent", "prozent", "franken", "miete", "gehalt", "geld",
    "kosten", "preis", "rechnung", "stellplatz", "stellplatzgebühr",
}

DE_STAKES = {
    "nie", "niemals", "nicht", "nich", "kein", "keine", "keinen", "keiner",
    "keinem", "niemand", "nichts", "nix", "falsch", "fehler", "verloren",
    "verlieren", "verliert", "kaputt", "pleite", "gescheitert", "scheitern",
    "aufgegeben", "aufgeben", "vergessen", "vergisst", "vergaß", "verpasst",
    "stopp", "stop", "verboten", "schlimmste", "schlimmsten", "hasse",
    "hassen", "gehasst", "verschwendet", "verschwende", "geheimnis",
    "wahrheit", "lüge", "gelogen", "problem", "probleme", "risiko",
    "gefahr", "warnung", "bereut", "bereue", "bereuen", "sollte", "solltest",
    "solltet", "noch", "schon", "nur", "ohne", "statt", "stattdessen",
    "aber", "außer", "bevor", "bis", "eigentlich", "gratis", "kostenlos",
    "umsonst", "bezahlt", "gekostet", "kostet", "gespart", "teuer",
    "panik", "streit", "eskaliert", "schief", "schiefgegangen",
    "festgefahren", "stecken", "steckengeblieben", "spät", "fail", "fails",
    "gegen", "versus", "vs",
}

DE_WEAK_OPENERS = [
    "also", "ok", "okay", "hey", "hi", "hallo", "hallöchen", "leute", "moin",
    "servus", "willkommen", "heute", "grundsätzlich", "ehrlich gesagt",
    "ganz ehrlich", "einfach", "ähm", "äh", "ich wollte", "ich möchte",
    "lass uns", "lasst uns", "habt ihr", "hast du", "wusstest du",
    "wusstet ihr", "in diesem", "im heutigen", "eine der", "einer der",
    "das ist", "es ist", "es gibt", "wenn es", "als großfamilie",
    "ihr wisst", "du weißt",
]

DE_IMPERATIVES = {
    "hör", "hört", "stopp", "klau", "kopier", "lösch", "probier", "versuch",
    "schau", "schaut", "guck", "guckt", "lies", "speicher", "nutz", "bau",
    "mach", "macht", "schreib", "schreibt", "schick", "nimm", "nehmt",
    "starte", "fang", "nie", "niemals", "immer", "merk", "merkt", "pack",
    "packt", "vergiss", "vergesst", "spar", "kauf", "kauft", "plan", "fahr",
}

DE_DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:hör|hört)\s+auf\s+zu\s+scrollen|^\s*(?:nicht|bitte nicht)\s+(?:weiter)?scrollen"),
     "Öffnet mit \"hör auf zu scrollen\". Wer um Aufmerksamkeit bittet, hat sie noch nicht verdient."),
    (re.compile(r"(?i)\bin (?:diesem|dem heutigen|unserem|meinem) (?:video|reel|beitrag|post)\b"
                r"|\b(?:ich zeige|wir zeigen|zeige ich|zeigen wir) (?:euch|dir|ihnen)\b"),
     "Video-Vorrede. Streichen und direkt mit der Pointe einsteigen."),
    (re.compile(r"(?i)^\s*(?:hallo|hallöchen|hey|hi|servus|moin|willkommen|grüß gott|guten (?:morgen|tag|abend))\b"),
     "Begrüßung. Niemand scrollt durch den Feed, um begrüßt zu werden."),
]

# Capitalised words that are not names: every German noun has a capital,
# so only a capitalised word with no article in front counts as concrete,
# and the abstract ones never do.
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
    "Ihr", "Ihre", "Ihnen", "Ich", "Wir", "Du", "Langeweile", "Urlaub",
}
DE_CAP_RE = re.compile(r"\b[A-ZÄÖÜ][a-zäöüß]{2,}\b")
DE_ABSTRACT_SUFFIX = re.compile(r"(?:heit|keit|ung|ungen|schaft|nis|ismus|tät)$")
DE_TOKEN_RE = re.compile(r"[\wÀ-ÿ€$%'’-]+|[.!?:;\n]")


def de_names(text):
    """Capitalised words that read as names or concrete things in German."""
    toks = DE_TOKEN_RE.findall(text)
    found = []
    for i, tok in enumerate(toks):
        if not DE_CAP_RE.fullmatch(tok) or tok in DE_ABSTRACT or DE_ABSTRACT_SUFFIX.search(tok):
            continue
        prev = toks[i - 1] if i else "."
        if prev in ".!?:;\n":
            continue                     # sentence start: every word has a capital
        if prev.lower() in DE_DETERMINERS or prev[0].isdigit():
            continue                     # "das Vorzelt", "45 Minuten"
        prev2 = toks[i - 2].lower() if i > 1 else ""
        if prev2 in DE_DETERMINERS and re.search(r"(?:e|en|er|es|em)$", prev):
            continue                     # "das alte Vorzelt"
        found.append(tok)
    return found


LEX = {
    "en": {
        "number_re": NUMBER_RE, "spoken": SPOKEN_NUMBERS, "money": MONEY_WORDS,
        "stakes": STAKES, "weak": WEAK_OPENERS, "imperatives": IMPERATIVES,
        "dealbreakers": DEALBREAKERS, "wps": 2.75,
    },
    "de": {
        "number_re": DE_NUMBER_RE, "spoken": DE_SPOKEN_NUMBERS, "money": DE_MONEY_WORDS,
        "stakes": DE_STAKES, "weak": DE_WEAK_OPENERS, "imperatives": DE_IMPERATIVES,
        # English bait shows up in German Reels too ("Stop scrolling").
        "dealbreakers": DEALBREAKERS + DE_DEALBREAKERS, "wps": 2.4,
    },
}


def clamp(n):
    return max(0.0, min(100.0, n))


def words(text, lang="en"):
    # "$18,000" is one word when it is spoken, so it is one word here too.
    # German writes it "18.000".
    sep = r"(?<=\d)[,.](?=\d{3}\b)" if lang == "de" else r"(?<=\d),(?=\d)"
    return WORD_RE.findall(re.sub(sep, "", text))


def norm(w):
    return w.lower().strip("'’")


def check_length(text, lang="en"):
    """A hook has to land before the thumb moves. Roughly two seconds."""
    w = words(text, lang)
    n = len(w)
    secs = n / LEX[lang]["wps"]           # ~165 wpm English, ~145 wpm German
    chars = len(text.strip())
    if 5 <= n <= 12:
        score = 100.0
    elif n < 5:
        score = clamp(100 - (5 - n) * 20)
    else:
        score = clamp(100 - (n - 12) * 11)
    if chars > 60:                       # two lines of big on-screen text
        score -= 12
    return clamp(score), f"{n} words, {chars} chars, ~{secs:.1f}s spoken (want 5-12 words)"


def check_specificity(text, lang="en"):
    """One concrete thing beats three abstract ones."""
    L = LEX[lang]
    nums = [n.strip() for n in L["number_re"].findall(text) if n.strip()]
    propers = set(de_names(text)) if lang == "de" else set(PROPER_RE.findall(text))
    low = [norm(w) for w in words(text, lang)]
    spoken = [w for w in low if w in L["spoken"] or w in L["money"]]
    hits = len(nums) + len(propers) + len(spoken)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    return score, (f"{hits} concrete marker(s)" + (f": {found}" if found else
                   " - no number, no name, nothing checkable"))


def check_stakes(text, lang="en"):
    """Tension, cost, negation. Something the viewer might lose."""
    w = [norm(x) for x in words(text, lang)]
    hits = [x for x in w if x in LEX[lang]["stakes"]]
    markers = sorted(set(hits))
    if re.search(r"\$\s?\d", text) or (lang == "de" and re.search(r"€\s?\d|\d\s?(?:€|euro\b)", text, re.I)):
        markers.append("a price")
    if lang == "de" and re.search(r"(?i)\bhör(?:t)? (?:endlich )?auf\b", text):
        markers.append("hör auf")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    detail = f"{n} tension marker(s)" + (f": {', '.join(markers[:4])}" if markers else
                                         " - nothing is at stake in this line")
    return clamp(score), detail


def check_frontload(text, lang="en"):
    """The interesting word cannot be in position nine."""
    L = LEX[lang]
    w = words(text, lang)
    if not w:
        return 0.0, "empty"
    low = [norm(x) for x in w]
    opener = " ".join(low[:2])
    penalty = 0
    hit_opener = None
    for weak in L["weak"]:
        if opener.startswith(weak) or low[0] == weak:
            penalty, hit_opener = 30, weak
            break
    names = set(de_names(text)) if lang == "de" else None
    payload = None
    for i, token in enumerate(low):
        is_name = (w[i] in names) if lang == "de" else (i and PROPER_RE.match(w[i]))
        if (token in L["stakes"] or token in L["spoken"] or token in L["money"]
                or L["number_re"].match(w[i]) or is_name):
            payload = i
            break
    if payload is None:
        base = 30.0
        where = "no payload word anywhere in the line"
    elif payload <= 3:
        base = 100.0
        where = f"payload at word {payload + 1}"
    elif payload <= 6:
        base = 70.0
        where = f"payload at word {payload + 1}, could move forward"
    else:
        base = 40.0
        where = f"payload at word {payload + 1}, too late"
    detail = where + (f"; weak opener \"{hit_opener}\"" if hit_opener else "")
    return clamp(base - penalty), detail


DE_VIEWER_RE = re.compile(
    r"\b(?:du|dich|dir|dein|deine|deinen|deinem|deiner|deins|ihr|euch|euer|"
    r"eure|euren|eurem|eurer)\b", re.IGNORECASE)
DE_FORMAL_RE = re.compile(r"(?<![.!?:]\s)(?<!^)\b(?:Sie|Ihnen)\b")
DE_FIRST_RE = re.compile(
    r"\b(?:ich|mich|mir|mein|meine|meinen|meinem|meiner|wir|uns|unser|unsere|"
    r"unseren|unserem|unserer)\b", re.IGNORECASE)


def check_address(text, lang="en"):
    """Aimed at one viewer, or floating in the air."""
    low = text.lower()
    w = [norm(x) for x in words(text, lang)]
    if lang == "de":
        if DE_VIEWER_RE.search(text) or DE_FORMAL_RE.search(text):
            return 100.0, "speaks to the viewer (du/ihr/euch)"
        if w and w[0] in LEX["de"]["imperatives"]:
            return 90.0, f"imperative opener (\"{w[0]}\")"
        if DE_FIRST_RE.search(text):
            return 70.0, "first person (wir/ich), no viewer named"
        return 35.0, "third person, nobody in the room"
    if re.search(r"\b(you|your|you're|youre|yourself)\b", low):
        return 100.0, "speaks to the viewer"
    if w and w[0] in IMPERATIVES:
        return 90.0, f"imperative opener (\"{w[0]}\")"
    if re.search(r"\b(i|my|me|we|our)\b", low):
        return 70.0, "first person, no viewer named"
    return 35.0, "third person, nobody in the room"


CHECKS = ["LENGTH", "SPECIFICITY", "STAKES", "FRONTLOAD", "ADDRESS"]


def run(text, lang="en"):
    results = {
        "LENGTH": check_length(text, lang),
        "SPECIFICITY": check_specificity(text, lang),
        "STAKES": check_stakes(text, lang),
        "FRONTLOAD": check_frontload(text, lang),
        "ADDRESS": check_address(text, lang),
    }
    flags = [msg for pattern, msg in LEX[lang]["dealbreakers"] if pattern.search(text)]
    scores = [results[c][0] for c in CHECKS]
    # The weakest property caps the hook, same logic as detect.py: one bad
    # property is enough for the thumb to keep moving.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15
    overall = clamp(overall)
    verdict = "STRONG" if overall >= 70 and min(scores) >= 55 and not flags else (
        "OK" if overall >= 50 else "WEAK")
    return results, overall, verdict, flags


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render_one(text, results, overall, verdict, flags, out=sys.stdout):
    print("\nHOOK SCORE", file=out)
    print("=" * 62, file=out)
    print(f"  \"{text.strip()}\"\n", file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'HOOK SCORE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    for f in flags:
        print(f"\n  DEALBREAKER  {f}", file=out)
    if verdict != "STRONG":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  Weakest property: {weakest}. Fix that one and re-run.", file=out)
    print("", file=out)


def render_table(rows, out=sys.stdout):
    print("\nHOOK RANKING\n" + "=" * 78, file=out)
    for i, r in enumerate(rows, 1):
        mark = "->" if i == 1 else "  "
        hook = r["hook"] if len(r["hook"]) <= 62 else r["hook"][:59] + "..."
        print(f"{mark} {r['score']:5.1f} {r['verdict']:<7} {hook}", file=out)
        print(f"        weakest: {r['weakest']} ({r['checks'][r['weakest']]['score']:.0f})", file=out)
        for f in r["flags"]:
            print(f"        dealbreaker: {f}", file=out)
    print("\nShoot the top one. If the top one is under 50, none of these are the hook.\n",
          file=out)


def main():
    ap = argparse.ArgumentParser(description="Score a Reel hook on five properties.")
    ap.add_argument("input", nargs="?", default="-", help="file with one hook per line, or -")
    ap.add_argument("--hook", help="score a single hook given on the command line")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lang", choices=["auto", "en", "de"], default="auto",
                    help="language of the hooks (default: auto-detect)")
    args = ap.parse_args()

    if args.hook:
        lines = [args.hook]
    else:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        print("nothing to score", file=sys.stderr)
        sys.exit(2)

    # One language for the whole batch: short hooks carry too few words to
    # judge one at a time.
    lang = args.lang if args.lang != "auto" else detect_lang("\n".join(lines))

    payload = []
    for line in lines:
        results, overall, verdict, flags = run(line, lang)
        payload.append({
            "hook": line,
            "lang": lang,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "weakest": min(CHECKS, key=lambda c: results[c][0]),
            "flags": flags,
            "score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if len(payload) > 1 else payload[0], indent=2, ensure_ascii=False))
        return

    if len(payload) == 1:
        results, overall, verdict, flags = run(lines[0], lang)
        render_one(lines[0], results, overall, verdict, flags)
    else:
        render_table(sorted(payload, key=lambda r: -r["score"]))

    sys.exit(0 if max(p["score"] for p in payload) >= 70 else 1)


if __name__ == "__main__":
    main()
