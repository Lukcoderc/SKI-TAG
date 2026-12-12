# SkiTag Software-Buch

Zweites Buch neben dem Netzwerk-Buch. Es beschreibt den Aufbau der Software von Chip, Gateway, Server und Automat.
Veröffentlicht unter https://lukcoderc.github.io/SKI-TAG/software/ (Workflow `.github/workflows/pages.yml`).

Stand 11.12.2026: alle 15 Kapitel, Kurzfassung, Entscheidungen und offene Punkte, Dateien und Begriffe sind geschrieben. Die Seiten entstehen aus kleinen Python-Skripten außerhalb des Repositorys; geändert wird heute direkt im HTML.

## Regeln

- Kein Code aus dem privaten Repository `skitag-software`, keine Schlüssel, Tokens, Passwörter oder Adressen. Nur Aufbau, Abläufe und Dateipfade.
- Nichts wiederholen, was im Netzwerk-Buch steht. Verweise gehen als absolute Adresse `https://lukcoderc.github.io/SKI-TAG/kapitel-NN.html` und erscheinen türkis.
- Jede Aussage trägt eine Marke (Fest, Entschieden, Geschätzt, Offen) wie im Netzwerk-Buch. Nie „auf Hardware getestet“ schreiben, solange es nicht stimmt.
- Kapitel wie im Netzwerk-Buch aufbauen (Kopf, Einstieg, Kurz gesagt, Abschnitte mit `id`, Blättern). Nach dem Kurz-gesagt-Kasten folgt der Prüfstand.

## Design „Liftplan“ (11.12.2026, eigenes Design, nicht das des Netzwerk-Buchs)

Idee: Das Buch ist eine Linie wie auf einem Pistenplan. Teile sind Stationen, Kapitel sind Halte. Geschriebene Strecke
ist durchgezogen, geplante gestrichelt. Diese Linie ist das eine auffällige Element, alles andere bleibt ruhig.
Erarbeitet mit dem Skill „frontend-design“ (github.com/anthropics/skills).

- **Farben:** heller Grund „Morgenpiste“ als Standard (#f3f6f8, Blatt #ffffff, Tinte #132230, Grau #56636f, Linie #d3dbe1), Kobaltblau #2346c9 als Liftlinie (die blaue Piste: der leichte Einstieg), Türkis #0b7a71 nur für den Umstieg ins Netzwerk-Buch, Rot #c42b39 nur für Notfall und Offen. Dunkel „Flutlicht“ über `data-thema="dunkel"` (seit 12.12.2026): warmer Graphit (#151412, Blatt #1e1c19, Tinte #efe9df) und eine gelbe Liftlinie #f2b84b wie die Pistenbeleuchtung am Abend. Das Netzwerk-Buch ist nachts blau mit Türkis, deshalb hier bewusst warm. Gleicher Schalter und gleicher Speicher (`localStorage.thema`) wie im Netzwerk-Buch.
- **Startseite:** hat dieselbe Seitenleiste mit allen Kapiteln wie die Kapitelseiten.
- **Schriften** (selbst gehostet, OFL, `assets/fonts/LIZENZ.txt`): Bricolage Grotesque für Überschriften, Liftplan und Bedienung; Literata für den Lesetext; JetBrains Mono nur für Dateipfade (`.ort`).
- **Aufbau:** links der Liftplan (Kapitel als Linie, `book.js` baut ihn aus `KAPITEL`), rechts die Lesefläche, linksbündig. Im Kopf eine große Kapitelnummer in Kobalt, darunter Titel, Stand, Baut auf und die Abschnitte als Knöpfe (`.auf-der-seite`, ebenfalls von `book.js`). Die Startseite zeigt den ganzen Plan quer (`.linienplan`), die Linie zeichnet sich beim Laden einmal Station für Station (nicht bei reduzierter Bewegung).
- **Bausteine:** `.kurz`, `.pruefstand` (vier Halte: Geschrieben, Am PC geprüft, Im Testgelände, Auf echter Hardware), `.umstieg` (Doppelring wie ein Umsteigebahnhof), `.bausteine` (Zeilen je Datei), `.ablauf` (senkrechte Linie mit nummerierten Halten), `.tabelle`, `.urteil`, `.blaettern`. Status-Marken mit denselben Formen wie im Netzwerk-Buch. Alle zu sehen auf `kapitel-muster.html`.
- **Grafiken:** `figure.grafik` mit eingebettetem SVG, Farben nur über CSS-Klassen (`g-kasten`, `g-pfeil`, `g-tkopf` usw.), damit hell und dunkel stimmen. Auf dem Handy lässt sich eine breite Grafik seitlich verschieben. 20 Grafiken (12.12.2026), darunter die ganze Datenbank in Kapitel 10. Gezeichnet werden sie mit `grafik.py` und `bilder.py` aus den Projektdateien, nicht von Hand.
- **Nicht:** Großbuchstaben-Etiketten über Überschriften, Kartenwände mit Schatten, Pfeile an Links, Bewegung beim Scrollen.
- Eigene `?v=N` für `assets/book.css` und `assets/book.js`. Bei Änderung in jeder Seite dieses Buchs erhöhen.
