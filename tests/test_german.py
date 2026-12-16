"""
Tests für die deutsche Unterstützung der Prüf-Skripte.

  python3 -m unittest discover -s tests

Die Beispiel-Hooks und -Captions sind Testtexte im Ton von @wilmawilllos,
keine echten Erlebnisse. Die englischen Fälle sichern ab, dass sich an der
englischen Bewertung nichts geändert hat.
"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for skill in ("ig-reel", "ig-caption", "ig-human"):
    sys.path.insert(0, os.path.join(ROOT, "skills", skill))

import beats      # noqa: E402
import caption    # noqa: E402
import detect     # noqa: E402
import german     # noqa: E402
import hookscore  # noqa: E402
import humanize   # noqa: E402

LEX = json.load(open(os.path.join(ROOT, "skills", "ig-human", "slop.json"), encoding="utf-8"))


def hook(text):
    lang = hookscore.detect_lang(text)
    results, overall, verdict, flags = hookscore.run(text, lang)
    return lang, {k: v[0] for k, v in results.items()}, overall, flags


class LanguageDetection(unittest.TestCase):
    def test_german(self):
        for t in ["Wir haben das Vorzelt dreimal falsch aufgebaut.",
                  "Rangieren mit Wilma: 45 Minuten, null Plan.",
                  "Niemand hat die Kaffeemaschine eingepackt."]:
            self.assertEqual(hookscore.detect_lang(t), "de", t)
            self.assertEqual(german.detect_lang(t), "de", t)

    def test_english(self):
        for t in ["I lost $18,000 on one missing contract.",
                  "Stop using the wrong camera settings.",
                  "The café in Zürich charged me 12 dollars."]:
            self.assertEqual(hookscore.detect_lang(t), "en", t)


class HookscoreGerman(unittest.TestCase):
    def test_wir_is_first_person(self):
        _, s, _, _ = hook("Wir haben das Vorzelt dreimal falsch aufgebaut.")
        self.assertEqual(s["ADDRESS"], 70.0)

    def test_du_ihr_euch_address_the_viewer(self):
        for t in ["Kennst du das, wenn der Regen beim Aufbau kommt?",
                  "Habt ihr auch immer die Keile vergessen?",
                  "Das sagt euch keiner vor dem ersten Campingurlaub."]:
            self.assertEqual(hook(t)[1]["ADDRESS"], 100.0, t)

    def test_german_stakes(self):
        _, s, _, _ = hook("Niemand hat die Kaffeemaschine eingepackt.")
        self.assertGreaterEqual(s["STAKES"], 70)
        _, s, _, _ = hook("Hör auf, alles doppelt einzupacken.")
        self.assertGreaterEqual(s["STAKES"], 70)

    def test_nouns_are_not_names(self):
        # "das Vorzelt" is a noun with an article, not a name.
        self.assertEqual(hookscore.de_names("Wir haben das Vorzelt aufgebaut."), [])
        self.assertEqual(hookscore.de_names("Rangieren mit Wilma klappt nie."), ["Wilma"])

    def test_umlauts_do_not_split_words(self):
        self.assertEqual(len(hookscore.words("Für Großfamilien zählt jede Minute.", "de")), 5)

    def test_greeting_and_preamble_are_dealbreakers(self):
        _, _, overall, flags = hook("Hallo ihr Lieben, heute zeige ich euch unseren Wohnwagen.")
        self.assertEqual(len(flags), 2)
        self.assertLess(overall, 20)

    def test_good_hook_beats_slop_hook(self):
        good = hook("Wir haben das Vorzelt dreimal falsch aufgebaut.")[2]
        slop = hook("Tauche ein in ein unvergessliches Abenteuer mit uns!")[2]
        self.assertGreater(good, 70)
        self.assertGreater(good, slop + 25)


class HookscoreEnglishUnchanged(unittest.TestCase):
    def test_english_scores(self):
        lang, s, overall, flags = hook("I lost $18,000 on one missing contract.")
        self.assertEqual(lang, "en")
        self.assertEqual(s["ADDRESS"], 70.0)
        self.assertEqual(s["STAKES"], 100.0)
        lang, s, overall, flags = hook("Hey guys, in this video I'll show you my setup.")
        self.assertEqual(len(flags), 2)


class CaptionGerman(unittest.TestCase):
    CAP = ("Wir wollten nur kurz das Vorzelt aufbauen. Drei Stunden später stand es, "
           "schief, aber es stand.\n\nWas ist bei euch beim Aufbau schon schiefgegangen? "
           "Schreibt es in die Kommentare.\n\n#wohnwagenmitkindern #großfamilie")

    def test_umlaut_hashtag_kept_whole(self):
        a = caption.analyse(self.CAP)
        self.assertEqual(a["lang"], "de")
        self.assertIn("#großfamilie", a["hashtags"])

    def test_question_plus_comment_is_one_ask(self):
        a = caption.analyse(self.CAP)
        self.assertEqual(len(a["asks"]), 1)

    def test_german_filler_tags_and_asks(self):
        a = caption.analyse("Folgt uns für mehr und speichert euch das.\n\n#fürdich #viral #camping")
        checks = {c["check"]: c for c in a["checks"]}
        self.assertEqual(checks["HASHTAGS"]["status"], "WARN")
        self.assertEqual(checks["ONE ASK"]["status"], "WARN")

    def test_abstract_window_is_not_concrete(self):
        a = caption.analyse("Tauche ein in unser Abenteuer! Das Leben ist zu kurz für Langeweile.")
        checks = {c["check"]: c for c in a["checks"]}
        self.assertEqual(checks["HOOK IS CONCRETE"]["status"], "WARN")


class HumanizeGerman(unittest.TestCase):
    SLOP = ("Tauche ein in die faszinierende Welt des Campings! Gemeinsam erleben wir "
            "unvergessliche Abenteuer und schaffen wertvolle Erinnerungen. Am Ende des "
            "Tages zählt nur, dass wir zusammen sind. Lass uns gemeinsam losfahren.")

    def test_adjective_keeps_its_ending(self):
        clean, report = humanize.humanize(self.SLOP, LEX)
        self.assertEqual(report["lang"], "de")
        self.assertIn("schöne Abenteuer", clean)
        self.assertIn("spannende Welt", clean)
        self.assertIn("Am Ende zählt", clean)

    def test_german_structures_reported(self):
        _, report = humanize.humanize(self.SLOP, LEX)
        names = " ".join(f["name"] for f in report["structures"])
        self.assertIn("Tauche ein", names)
        self.assertIn("Lass uns gemeinsam", names)

    def test_german_quotes_stay(self):
        clean, _ = humanize.humanize("Wir nennen sie „Wilma“ und das bleibt so.", LEX)
        self.assertIn("„Wilma“", clean)

    def test_no_english_replacement_in_german_text(self):
        clean, _ = humanize.humanize("Der Wohnwagen ist robust und das Vorzelt auch.", LEX)
        self.assertIn("robust", clean)

    def test_english_unchanged(self):
        clean, _ = humanize.humanize("Let's delve into this robust tool.", LEX)
        self.assertNotIn("delve", clean)


class DetectGerman(unittest.TestCase):
    HUMAN = ("Okay, ehrlich. Wir sind gestern los und nach zwanzig Minuten fiel auf, dass "
             "die Schuhe noch im Flur stehen. Umdrehen? Nö. Hat halt Gummistiefel getragen, "
             "drei Tage lang. Im Regen war's sogar praktisch. Und Wilma? Stand schief auf "
             "dem Platz, weil keiner die Keile gefunden hat. Die lagen unterm Beifahrersitz. "
             "Natürlich.")
    SLOP = HumanizeGerman.SLOP + " Freiheit pur! Absolut genial! Folgt uns für mehr."

    def test_human_beats_slop(self):
        _, human, _ = detect.run(self.HUMAN, LEX, "de")
        _, slop, verdict = detect.run(self.SLOP, LEX, "de")
        self.assertGreater(human, 70)
        self.assertEqual(verdict, "FLAGGED")

    def test_german_quotes_are_no_fingerprint(self):
        score, _ = detect.check_fingerprint("Sie heißt „Wilma“ und ist ein Wohnwagen.", "de")
        self.assertEqual(score, 100.0)


class BeatsGerman(unittest.TestCase):
    def test_german_rate_and_words(self):
        a = beats.analyse("Für Großfamilien zählt jede Minute. Wilma wartet.", lang="auto")
        self.assertEqual(a["lang"], "de")
        self.assertEqual(a["wpm"], beats.DE_WPM)
        self.assertEqual(a["total_words"], 7)


if __name__ == "__main__":
    unittest.main()
