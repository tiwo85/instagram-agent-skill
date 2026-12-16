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

### Hinweis: Die Skripte sind auf Englisch geeicht

`hookscore.py`, `detect.py` und `slop.json` erkennen englische Muster. Bei
deutschen Texten gilt:

- LENGTH, SPECIFICITY, FRONTLOAD und die Typografie-/Unsichtbare-Zeichen-
  Prüfung funktionieren verlässlich.
- STAKES und ADDRESS unterschätzen deutsche Hooks oft (z. B. wird „wir“ nicht
  als Ansprache erkannt). Niedrige Werte dort selbst gegenlesen, nicht blind
  umschreiben.
- Die Floskel-Liste in `slop.json` ist englisch. Deutsche KI-Floskeln (siehe
  Tonalität oben) zusätzlich von Hand prüfen.
- `beats.py`: Deutsch wird langsamer gesprochen, eher `--wpm 140` bis `150`
  nutzen, bis wir unser echtes Tempo gemessen haben.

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
