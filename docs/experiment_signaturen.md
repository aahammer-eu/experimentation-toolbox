# Experiment-Signaturen (Bayes-first)

## Konzept

Eine **Signatur** ist die minimale Menge aufgelöster Parameter, die ein konkretes Modell eindeutig bestimmt. Der KI-Agent nimmt Daten + Kontext entgegen, löst jeden Parameter der Signatur auf, und wenn die Signatur vollständig und matchbar ist, wird das passende Modell gerechnet.

Ablauf: **Eingabe → Signatur auflösen → Modell rechnen → Posterior-Aussagen raus, Warnhinweise + Fehler (technisch & statistisch).**

Grundentscheidung: **Bayesianisch als Kern.** Frequentistische Tests können später additiv dazukommen oder auch nicht – sie ändern die Architektur nicht.

### Warum Bayes-first

Frequentistisch ist jeder Fall ein eigener Test mit eigener Formel und eigenem Ergebnis-Typ (p-Wert vs. Konfidenzintervall vs. Effektgröße) → kombinatorische Explosion. Bayesianisch bleibt das Muster konstant – **Prior + Likelihood → Posterior** – und nur die Likelihood wechselt mit dem Datentyp. Damit bleibt vor allem die **Output-Signatur über alle Datentypen gleich**.

---

## Auflösungs-Modi

Jeder Signatur-Parameter wird über genau einen dieser Modi aufgelöst:

- **Deduziert (D):** Agent leitet den Wert aus den Daten selbst ab.
- **Erfragt (F):** Agent muss beim Nutzer nachfragen, nicht aus Daten ableitbar.
- **Angenommen (A):** Agent setzt einen Default, ohne zu fragen.
- **Überschreibbar (Ü):** Nutzer kann den aufgelösten Wert überstimmen.

Kombinierbar (z. B. „D, Ü" oder „A, Ü").

---

## v1-Kern: drei konjugierte Modelle

Bewusst eng geschnitten. Alle drei sind closed-form – keine Sampler, keine Konvergenz-Probleme, schnell.

| Datentyp | Modell | Anwendungsfall |
|---|---|---|
| Binär (1/0) | Beta-Binomial | Konversionsraten |
| Zähldaten / Rate | Gamma-Poisson | Events pro Nutzer / pro Zeit |
| Kontinuierlich | Normal-Normal | Umsatz, Verweildauer, Messwerte |

### Einheitliche Output-Signatur (für alle drei gleich)

- **P(B > A)** – Wahrscheinlichkeit, dass Variante B besser ist
- **Erwarteter Uplift + glaubwürdiges Intervall** (credible interval)
- **Erwarteter Verlust bei Fehlentscheidung** (expected loss)

Das ist der eigentliche Gewinn: eine Interpretations-Logik für alle Datentypen.

---

## Signatur-Komponenten

### A) Datenstruktur

| Parameter | Modus | Anmerkung |
|---|---|---|
| Datenformat | D | Text / Excel / CSV / JSON, wird gemappt |
| Identifier-Spalte (Variante) | D, F, Ü | bei Mehrdeutigkeit nachfragen |
| Mess-Spalte(n) | D, F, Ü | mehrere = Multi-Metric (noch nicht v1) |
| Anzahl Varianten | D | v1: 2 (A/B) |
| Datentyp der Messung | D | bestimmt Likelihood (Beta / Gamma / Normal) |
| Aggregationsebene | F | Nutzer vs. Session vs. Zeile – **kritisch, selten deduzierbar** |
| Stichprobengröße pro Variante | D | beeinflusst Prior-Gewicht |

### B) Semantik / Interpretation

| Parameter | Modus | Anmerkung |
|---|---|---|
| Was wurde gemessen (KPI/Event) | F | „was wurde beobachtet?" |
| Zeitdimension (Event über Zeit) | F | trennt Punktmessung von Rate |
| Erwünschte Richtung des Effekts | F, A | Default: höher = besser |
| Unabhängigkeit der Beobachtungen | A, F | Annahme erfüllt; bei Zweifel bestätigen lassen |

### C) Bayesianische Konfiguration

| Parameter | Modus | Anmerkung |
|---|---|---|
| Prior | A, Ü | Default **schwach informativ**, nicht flach |
| Entscheidungsschwelle | A, Ü | z. B. „stop wenn P(B>A) > 0.95" oder Loss-Schwelle |
| Loss-Funktion | A, Ü | für expected loss; Default symmetrisch |

---

## Ehrlicher Fallback

Wenn der Agent die Signatur nicht auf ein implementiertes Modell mappen kann, hilft er **nicht** und sagt das klar. Zwei getrennte Gründe:

- **Noch nicht implementiert:** Fall ist erkannt, aber kein Modell vorhanden → „Kenne ich, kann ich noch nicht." (Roadmap-Lücke)
- **Nicht matchbar:** Signatur nicht auflösbar – Daten zu mehrdeutig, Intent unklar → „Ich verstehe nicht, was hier getestet werden soll." (Verständnis-Lücke)

Beide enden in „ich helfe hier nicht", müssen aber getrennt geloggt werden – der erste ist eine Feature-Frage, der zweite eine Dialog-Frage.

Voraussetzung: der Agent muss **wissen, dass er etwas nicht weiß**. Ein falsch-zuversichtliches Modell ist gefährlicher als ein Abbruch. Braucht explizite Confidence-Schwellen pro Signatur-Parameter.

---

## Nicht in v1 (Fallback-Kandidaten / spätere Modelle)

- Kategorial >2 Kategorien (Dirichlet-Multinomial) – nicht mehr trivial closed-form
- Ordinale Daten
- >2 Varianten (A/B/n)
- Time-to-Event / Survival
- Hierarchische / Multi-Metric-Modelle
- Nicht-konjugierte Fälle generell → bräuchten MCMC (Laufzeit, Konvergenz, neue Fehlerklasse)
- Frequentistische Tests (optional, additiv)

---

## Offene Punkte / zu klären

- **Prior-Default** schwach informativ festnageln; flache Priors geben bei kleinem n absurde Posteriors.
- **Aggregationsebene** ist der häufigste stille Fehler. Bayes löst das nicht – falsche Unabhängigkeitsannahme macht den Posterior genauso falsch, nur sieht er sauberer aus. Hart erfragen.
- **Entscheidungsschwelle vs. α:** wir tauschen p-Wert gegen Posterior-Schwelle/Loss – jemand muss sie trotzdem setzen.
- **Confidence-Logik für den Fallback** ist die schwierigste und wichtigste Komponente.
- Modus-Zuordnung pro Parameter ist Entwurf – validieren, sobald reale Eingaben durchlaufen.
