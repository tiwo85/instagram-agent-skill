# CLAUDE.md – Arbeitsgrundlage für @wilmawilllos

Diese Datei gilt für jede Arbeit in diesem Repo: Reels, Captions, Stories,
Carousels, Kommentare, DMs, Wochenpläne und Audits für unseren Instagram-Kanal.
Wenn etwas hier und in einer `SKILL.md` kollidiert, gelten Kanal-Infos und
Tonalität aus dieser Datei, Ablauf und Prüfschritte aus der `SKILL.md`.

## Der Account

- **Handle:** @wilmawilllos
- **Sprache & Markt:** Deutsch, DACH (Deutschland, Österreich, Schweiz).
  Alle Ausgaben auf Deutsch, Du-Ansprache.
- **Wer wir sind:** Eine Großfamilie, unterwegs mit „Wilma“, unserem
  Eriba Living 560 Wohnwagen.
- **Claim:** „Echt, chaotisch & mittendrin – Kein Plan. Aber unterwegs.“

## Vibe & Tonalität

- Humorvoll, selbstironisch, nahbar. Wir lachen zuerst über uns selbst.
- Echt statt perfekt: kein Hochglanz-Vanlife, keine Sonnenuntergangs-Ästhetik
  als Selbstzweck, kein „Freiheit pur“-Pathos.
- Das Chaos ist der Inhalt: vergessene Sachen, Streit um die Sitzplätze,
  Regen beim Aufbau, Rangieren auf dem Campingplatz.
- **Keine KI-Floskeln.** Nichts wie „Tauche ein in …“, „Lass uns gemeinsam …“,
  „ein unvergessliches Abenteuer“, „Hier sind 5 Tipps, die dein Leben
  verändern“, „Absolut genial!“, Emoji-Aufzählungslisten oder
  Gedankenstrich-Ketten. Wenn es klingt wie eine Werbebroschüre, neu schreiben.
- Es wird nichts erfunden: keine Zahlen, Orte, Erlebnisse oder Familiendetails,
  die wir nicht genannt haben. Fehlt etwas, kommt `{{Platzhalter}}` rein und ein
  Hinweis, was wir ergänzen müssen.

## Ziele

1. Organische Reichweite und eine echte Community aufbauen (Kommentare,
   Shares, Saves, DMs zählen mehr als Views).
2. Später: Kooperationen mit Camping- und Familienmarken. Inhalte sollen
   deshalb markentauglich bleiben, ohne nach Werbung zu klingen.

## Zeitbudget (harte Grenze)

- **Max. 2 Reels pro Woche** plus lockere Stories.
- **Keine extra Drehzeit.** Alles muss aus kurzen Smartphone-Clips entstehen,
  die im Alltag sowieso passieren. Kein Setup, kein Licht, kein Teleprompter,
  keine aufwändige Choreografie.
- Vorschläge, die mehr verlangen, sind falsch. Lieber Voiceover über
  vorhandene Clips, Text-Overlays und Trend-Audio als neue Aufnahmen.
- Wochenpläne (`/ig-plan`) nie über 2 Reels hinaus planen.

## Regel für jede Ausgabe

Nutze konsequent die Skill-Dateien und Prüf-Skripte dieses Repos. Kein Reel,
keine Caption und kein Audit ohne den passenden Skill und seinen Prüflauf:

| Aufgabe | Skill | Pflicht-Prüfung |
| --- | --- | --- |
| Reel | `skills/ig-reel/SKILL.md` | `hookscore.py` für die Hooks, `beats.py --target <Sek.>` für das Skript |
| Caption | `skills/ig-caption/SKILL.md` | `caption.py` (inkl. `--keywords`) |
| Jeder Text vor der Ausgabe | `skills/ig-human/SKILL.md` | `humanize.py --report`, danach `detect.py` |
| Stories | `skills/ig-story/SKILL.md` | `humanize.py` / `detect.py` auf die Texte |
| Carousel | `skills/ig-carousel/SKILL.md` | `caption.py` für die Caption, `detect.py` für Slide-Texte |
| Wochenplan | `skills/ig-plan/SKILL.md` | Zeitbudget oben einhalten |
| Audit | `skills/ig-audit/SKILL.md` | Ranking nach Outlier-Multiple und Sends, nicht nach Views |
| Profil | `skills/ig-profile/SKILL.md` | `rubric.json` (100 Punkte) |
| Trends/Swipe-File | `skills/ig-viral/SKILL.md` | `swipe.py` |
| Kommentare, Antworten, DMs | `ig-comment`, `ig-reply`, `ig-dm` | `detect.py` |
| Langes Material umbauen | `skills/ig-repurpose/SKILL.md` | je Ausgabe die Prüfung oben |

Aufrufbeispiele (aus dem Repo-Hauptverzeichnis):

```bash
python3 skills/ig-reel/hookscore.py hooks.txt
python3 skills/ig-reel/beats.py skript.txt --target 20
python3 skills/ig-caption/caption.py caption.txt --keywords "Wohnwagen mit Kindern,Camping Familie"
python3 skills/ig-human/humanize.py entwurf.txt --report
python3 skills/ig-human/detect.py entwurf.txt
```

Die Ergebnisse der Prüfungen (Score, Warnungen) gehören mit in die Ausgabe.

### Deutsche Texte in den Prüf-Skripten

Alle Prüf-Skripte erkennen deutsche Texte automatisch (`--lang auto`) und
bewerten sie dann mit deutschen Regeln. Erzwingen geht mit `--lang de`, z. B.
bei sehr kurzen Hooks. Die englische Bewertung ist unverändert.

- `hookscore.py`: STAKES kennt deutsche Spannungswörter („nie“, „kein“,
  „vergessen“, „falsch“, „hör auf“). ADDRESS wertet „du/ihr/euch“ als
  Ansprache (100) und „wir/ich“ als erste Person (70, wie „we“ im Englischen).
  SPECIFICITY zählt Zahlen, ausgeschriebene Zahlen („dreimal“), Euro-Beträge
  und Namen. Weil im Deutschen jedes Nomen groß geschrieben wird, zählt ein
  großes Wort nur ohne Artikel davor als Name („mit Wilma“ ja, „das Vorzelt“
  nein). Begrüßungen („Hallo ihr Lieben“) und Vorreden („heute zeige ich
  euch“) sind Dealbreaker.
- `beats.py`: rechnet deutsche Skripte mit 145 wpm (überschreibbar mit
  `--wpm`, sobald wir unser echtes Tempo gemessen haben). Umlaute zerlegen
  keine Wörter mehr.
- `caption.py`: Hashtags mit Umlaut bleiben ganz (`#großfamilie`), deutsche
  Handlungsaufrufe werden erkannt. Frage an die Community plus „Schreibt es
  in die Kommentare“ zählt als *ein* Aufruf. `#fürdich` & Co. gelten als
  generische Hashtags.
- `humanize.py` / `detect.py`: `slop.json` enthält jetzt deutsche
  KI-Floskeln. Adjektive werden mit Endung ersetzt („unvergessliches“ →
  „schönes“). Satzmuster wie „Tauche ein in …“, „Lass uns gemeinsam …“,
  „Hier sind 5 Tipps“, „Freiheit pur“, „Wer kennt's?“, „Folgt uns für mehr“,
  Gedankenstrich-Ketten und Dreierreihen werden gemeldet, aber nicht
  automatisch umgeschrieben. Das machst du von Hand. „…“-Anführungszeichen
  bleiben stehen und zählen nicht als Maschinen-Spur. Englische Ersetzungen
  werden auf deutsche Texte nie angewendet.
- Neue Floskeln einfach in `skills/ig-human/slop.json` mit `"lang": "de"`
  ergänzen. Tests: `python3 -m unittest discover -s tests`.

Grenzen: Das sind Heuristiken. Ein niedriger Wert ist ein Hinweis zum
Gegenlesen, kein Urteil. Ironie und Selbstironie erkennt kein Skript.

## Plattform-Regeln (Stand: Repo)

- Maximal 5 Hashtags pro Post (Instagram-Limit seit Dezember 2025), Standard
  sind 3.
- Die ersten ca. 125 Zeichen der Caption müssen allein funktionieren.
- Diese Skills posten nichts. Jede Ausgabe endet mit einem kopierfertigen
  Block, wir posten selbst.

## Voice-Profil

Die Skills lesen `~/.claude/instagram/voice.md` (Vorlage:
`templates/voice.md`). Solange dort nichts ausgefüllt ist, gilt diese Datei als
Voice-Grundlage.
