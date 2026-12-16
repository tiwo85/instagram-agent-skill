"""
german.py - the German half of humanize.py and detect.py.

Both scripts import this from their own folder. It holds the three things
that differ between English and German drafts:

  - which slop.json entries apply ("lang": "de" only for German, entries
    without "lang" only for English, "lang": "any" for both),
  - how a lexicon entry becomes a regex (German adjectives inflect, so
    "inflect": true also matches unvergessliche/-en/-er/-es/-em),
  - the voice and concreteness markers (du/wir instead of you/we,
    "geht's/hab/nix/halt" instead of English contractions, and names that
    are not just any capitalised noun).
"""

import re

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
    low = re.sub(r"#\w+", " ", text).lower()
    toks = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", low)
    de = sum(t in DE_HINT_WORDS or bool(re.search(r"[äöüß]", t)) for t in toks)
    en = sum(t in EN_HINT_WORDS for t in toks)
    return "de" if de > en else "en"


def resolve_lang(lang, text):
    return detect_lang(text) if lang in (None, "auto") else lang


def applies(entry, lang):
    tag = entry.get("lang", "en")
    return tag == "any" or tag == lang


def entries(lex, kind, lang):
    """Lexicon entries of one kind (words, phrases, structures) for a language.

    German drafts also get the English structures: Denglisch bait ("Stop
    scrolling", a hashtag wall) shows up in German captions too, and an
    English regex cannot misfire on German words the way a replacement can.
    """
    if kind == "structures" and lang == "de":
        return list(lex[kind])
    return [e for e in lex[kind] if applies(e, lang)]


ADJ_ENDING = r"(e|en|er|es|em)?"


def entry_pattern(entry):
    body = re.escape(entry["find"]).replace(r"\ ", r"\s+")
    if entry.get("inflect"):
        body += ADJ_ENDING
    return re.compile(r"\b" + body + r"\b", re.IGNORECASE)


def entry_replacement(entry, match):
    """Replacement text before case matching. Carries an adjective ending over."""
    repl = entry["replace"]
    if entry.get("inflect") and repl and match.lastindex:
        repl += match.group(match.lastindex) or ""
    return repl


# Voice. German has few apostrophe contractions, so the casual markers are
# the short spoken forms and the particles people type on a phone.
DE_CASUAL = re.compile(
    r"\b\w+['’]s\b"                       # geht's, gibt's, war's, wie's
    r"|\b(?:hab|nen|ne|nem|nix|nich|isses|grad|gibts|gehts|halt|eh|mal|"
    r"ey|krass|okay|ok|joa|jo|nö|naja|tja|ups|oha)\b",
    re.IGNORECASE)
DE_PRONOUNS = re.compile(
    r"\b(?:ich|mich|mir|mein|meine|meinen|meinem|meiner|wir|uns|unser|unsere|"
    r"unseren|unserem|unserer|du|dich|dir|dein|deine|deinen|deinem|deiner|"
    r"ihr|euch|euer|eure|euren|eurem|eurer)\b", re.IGNORECASE)
DE_SPOKEN = re.compile(
    r"(?i)\b(?:null|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|"
    r"zwanzig|dreißig|vierzig|fünfzig|hundert|tausend|dutzend|zweimal|dreimal|"
    r"euro|prozent)\b")

# Every German noun has a capital, so a capital alone is no name. A
# capitalised word counts only with no article in front ("mit Wilma",
# not "das Vorzelt") and when it is not an abstract noun.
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
    "Kommentare", "Kommentaren",
}
DE_CAP_RE = re.compile(r"\b[A-ZÄÖÜ][a-zäöüß]{2,}\b")
DE_ABSTRACT_SUFFIX = re.compile(r"(?:heit|keit|ung|ungen|schaft|nis|ismus|tät)$")
DE_TOKEN_RE = re.compile(r"#\w+|[\wÀ-ÿ€$%'’-]+|[.!?:;\n]")


def de_names(text):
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


def german_quote_pairs(text):
    """„…“ and ‚…‘ are what a German phone keyboard types. Count the pairs."""
    return len(re.findall(r"„[^“\n]*“", text)) + len(re.findall(r"‚[^‘\n]*‘", text))
