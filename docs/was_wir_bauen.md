# Was wir bauen – v1

Fokus: **was** wir bauen. Das Meta-Warum ist hier bewusst ausgeklammert.

---

## Grundentscheidungen

- **Bayes-first.** Bayesianisch ist der Kern. Frequentistisch kommt später additiv dazu – oder nicht. Ändert die Architektur nicht.
- **Eng geschnittener v1.** Nur die einfachen, sicheren Fälle. Alles andere fällt in den ehrlichen Fallback.
- **AI ist der Controller.** Deterministische Funktionen nur dort, wo es einfach und testbar ist. Urteilsvermögen bleibt beim Agenten.

---

## v1-Kern: drei konjugierte Modelle

Closed-form, kein Sampler, deterministisch.

| Datentyp | Modell | „Was beobachtest du?" |
|---|---|---|
| Binär (1/0) | Beta-Binomial | passiert es / passiert es nicht? |
| Zähldaten / Rate | Gamma-Poisson | wie oft passiert es? |
| Kontinuierlich | Normal-Normal | wie viel / welcher Wert? |

Implementierung v1 über `scipy`/`numpy` analytisch. **Kein PyMC in v1** (Sampler = genau die Komplexität, die wir rausschneiden).

---

## Output-Signatur (gleich für alle drei Modelle)

**Block 1 – Entscheidung:**

- P(B > A)
- Erwarteter Uplift + glaubwürdiges Intervall (credible interval)
- Erwarteter Verlust bei Fehlentscheidung (expected loss)

**Block 2 – Stabilität:**

- Kipp-Wahrscheinlichkeit (wie wahrscheinlich revidiert sich das Ergebnis noch?)
- Stabilität immer **relativ zur Entscheidungsschwelle**, nicht zur Intervallbreite
- Empfohlene Reststichprobe, falls instabil

**Block 3 – Warnhinweise:**

- technische Fehler (Format, fehlende Spalten)
- statistische Warnungen (Prior dominiert bei kleinem n, Stationaritäts-Annahme verletzt, etc.)

---

## Signatur

Die Signatur ist die Menge aufgelöster Parameter, die ein Modell eindeutig bestimmt.

- **Als Daten definiert** (JSON-Schema), transport-unabhängig. Nicht in Python-Signaturen versteckt.
- Jeder Parameter hat einen Auflösungs-Modus: **Deduziert / Erfragt / Angenommen / Überschreibbar**.
- Jeder Parameter hat zwei Darstellungen: `frage_pm` (Klartext + Alternativen) und `log_expert` (Modell + Parameter).

### Parameter (v1)

- Datenformat (D)
- Varianten-Identifier-Spalte (D, F, Ü)
- Mess-Spalte (D, F, Ü)
- Anzahl Varianten (D) – v1: 2
- Datentyp / Modell (D, abgeleitet aus „was beobachtest du?")
- Aggregationsebene (F) – Nutzer/Session, kritisch, wird erfragt
- Prior (A, Ü) – Default schwach informativ
- Entscheidungsschwelle (A, Ü) – z. B. P(B>A) > 0.95
- Loss-Funktion (A, Ü) – Default symmetrisch

---

## Auflösungs-Logik (3 Stufen)

1. **Eindeutig** → still annehmen + im Output protokollieren.
2. **Mehrdeutig und folgenreich** → bestätigen lassen (Confirm-Loop).
3. **Gar nicht auflösbar** → ehrlicher Fallback.

### Deterministische Helfer

Geben **nie nur ein Label zurück, sondern Label + Mehrdeutigkeits-Flag.** Sie raten nicht, sie melden ihre Unsicherheit nach oben. Die Entscheidung trifft der Controller.

Klare Helfer-Kandidaten: Datentyp-Erkennung, Format-Parsing, Varianten/Größen zählen, Verteilungs-Checks, alle Mathematik.

### Confirm-Loop

- In **Nutzer-Sprache**, nicht über das Modell. Frage über das *Event*, nicht über die Statistik.
- Muss die **Konsequenz** zeigen: zwei plausible Welten gegenüberstellen (z. B. „*ob* gekauft" vs. „*wie oft* gekauft"), nicht nur eine Annahme bestätigen lassen.
- Sparsam: nur wenn mehrdeutig **und** ergebnisrelevant.

---

## Zwei Ausgabe-Modi

Eine Engine, zwei Sprachen. Modus als simpler Toggle (keine Auto-Erkennung in v1).

- **PM-Modus (Default):** Klartext, Fragen über das Produkt/Event, Modellwahl bleibt unsichtbar.
- **Experten-Modus:** Modell, Prior, Parameter sichtbar (Debug-Log).

---

## Ehrlicher Fallback

Wenn nicht matchbar: klar sagen „kann ich hier nicht". Zwei Gründe, **getrennt geloggt**:

- **Noch nicht implementiert** – Fall erkannt, kein Modell. (Roadmap-Lücke)
- **Nicht matchbar** – Signatur nicht auflösbar, Intent/Daten unklar. (Verständnis-Lücke)

---

## Architektur-Schichten

1. **Core / Engine** – reine Mathematik. Kennt keine AI, keine Signaturen. Daten + Modell-Config rein → Posterior + Stabilität raus. Feste, getestete Bausteine; die AI wählt und parametrisiert sie, schreibt aber keinen Statistik-Code.
2. **Signatur-Schicht** – Schema + Resolver + Matching + Fallback-Logik. Kennt kein konkretes Stats-Framework, wählt nur ein Backend.
3. **Tooling / Transport** – **heute:** GitHub-Funktionen, die die AI lädt und ausführt. **später:** MCP (nur ein neuer Adapter über demselben Schema).

---

## Bewusst NICHT in v1

- Kategorial >2, ordinal, >2 Varianten (A/B/n)
- Time-to-Event / Survival, hierarchische / Multi-Metric-Modelle
- Alle nicht-konjugierten Fälle (bräuchten MCMC → PyMC/Bambi als späteres Backend)
- Frequentistische Tests
- MCP-Server
- Auto-Erkennung des Ausgabe-Modus
