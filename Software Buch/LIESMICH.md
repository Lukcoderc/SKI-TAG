# SkiTag Software-Buch

Zweites Buch neben dem Netzwerk-Buch. Es beschreibt den Aufbau der Software von Chip, Gateway, Server und Automat.
Veröffentlicht unter https://lukcoderc.github.io/SKI-TAG/software/ (Workflow `.github/workflows/pages.yml`).

Stand 11.12.2026: nur die Hülle (Startseite mit vorgeschlagener Gliederung und eine Musterseite). Noch kein Kapitel geschrieben.

## Regeln

- Kein Code aus dem privaten Repository `skitag-software`, keine Schlüssel, Tokens, Passwörter oder Adressen. Nur Aufbau, Abläufe und Dateipfade.
- Nichts wiederholen, was im Netzwerk-Buch steht. Verweise gehen als absolute Adresse `https://lukcoderc.github.io/SKI-TAG/kapitel-NN.html` und erscheinen türkis.
- Jede Aussage trägt eine Marke (Fest, Entschieden, Geschätzt, Offen) wie im Netzwerk-Buch. Nie „auf Hardware getestet“ schreiben, solange es nicht stimmt.
- Kapitel wie im Netzwerk-Buch aufbauen (Kopf, Einstieg, Kurz gesagt, Abschnitte mit `id`, Blättern). Nach dem Kurz-gesagt-Kasten folgt der Prüfstand.

## Design

Grundlage ist das Design des Netzwerk-Buchs (`DESIGN.md` im Hauptordner). Unterschiede:

- Akzent Bernstein (`--licht` #f5b83d dunkel, #8a5200 hell) wie das Rundumlicht der Pistenraupe. Türkis (`--netzbuch`) nur für Verweise ins Netzwerk-Buch. Rot bleibt Notfällen und offenen Punkten vorbehalten.
- Schrift für Pfade: Systemschrift mit fester Breite (`--code`), keine weitere Webschrift.
- Neue Bausteine: `.ort` (Pfad im Text), `.netzbuch` (Verweis-Kasten), `.pruefstand` (Geschrieben, Am PC geprüft, Im Testgelände, Auf echter Hardware), `.lauf` (wo die Software läuft), `.bausteine`/`.baustein` (Karten je Datei), `.ablauf` (nummerierte Schritte durch den Code). Alle zu sehen auf `kapitel-muster.html`.
- Eigene `?v=N` für `assets/book.css`, `druck.css` und `book.js`. Bei Änderung in jeder Seite dieses Buchs erhöhen.
