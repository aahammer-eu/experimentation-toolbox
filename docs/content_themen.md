# Content – die zwei Themen, auf die es sich zu fokussieren lohnt

Bewusst auf zwei reduziert. Alles andere aus der Diskussion ist hier absichtlich
weggelassen. Wenn du eins davon machst, ist es ein Gewinn – nicht jetzt nötig.

---

## Thema 1 — Annahmen als First-Class-Objekte in AI-Systemen

**These:** Was klassische Software einbäckt und verschweigt, muss bei AI zur Laufzeit
explizit, sichtbar und revidierbar werden – weil ein nicht-deterministischer Akteur die
Annahmen pro Lauf neu trifft.

**Kernpunkte:**
- Annahmen existieren in jedem System, sind aber normalerweise eingebacken (Defaults,
  if-Zweige, stille Vorbedingungen) – unsichtbar, Eigentum des Autors zur Schreibzeit.
- First-Class = Laufzeit-Objekt mit `parameter, wert, modus (deduziert/erfragt/angenommen/
  überschreibbar), basis, konfidenz, konsequenz, status`.
- Sortierkriterium: externalisieren, wenn es eine *vertretbare Alternative* gibt; einbacken,
  wenn mathematisch eindeutig richtig. Nicht „wichtig vs. unwichtig", sondern „gibt es eine andere Wahl".
- Zwei Lecks: Invariante nie als verhandelbar zeigen; echte Wahl nie still in den Code.
- Ergebnis ist nie eine nackte Zahl, sondern „X – unter diesen Annahmen, davon n bestätigt".

**Aufhänger:** „Jedes Software-System trifft Annahmen. AI ist das erste, das sie aussprechen muss."
**Publikum:** AI-Engineering / System-Design.

---

## Thema 2 — Der Annahmen-Trace als Debugging-Substrat für Agentensysteme

**These:** Agenten debuggt man heute auf der falschen Ebene (Token-, Tool-, Reasoning-Logs).
Die richtige Einheit ist die Annahme – weil sie semantisch und kausal ist.

**Kernpunkte:**
- Ein Annahmen-Trace ist eine Kausalkette („ging von Y aus, *deshalb* X"), kein Event-Log.
- Aufsicht prüft **Kohärenz, nicht Korrektheit** – leichter, teils deterministisch:
  Widerspruch, stilles Re-Framing (Frame-Drift), verwaiste Annahme.
- Falsifizieren ist robuster als Generieren → der Wächter-Regress konvergiert.
- **Diff-Einheit zwischen Läufen:** gleiche Annahmen / anderes Ergebnis = Code-Bug;
  andere Annahmen / gleiches Ergebnis = Instabilität. Trennt AI-Fehler von Code-Fehlern.
- Vorbehalt: nur so gut wie die Deklarations-Disziplin – versteckte Annahmen bleiben unsichtbar.

**Aufhänger:** „Hör auf, Token-Logs zu lesen. Debugge die Annahmen."
**Publikum:** AI-Observability / Agent-Engineering. — Der originellste Winkel.

---

*Faustregel falls du doch ins Grübeln kommst: erst Thema 1 (es ist das Fundament),
Thema 2 baut darauf auf.*
