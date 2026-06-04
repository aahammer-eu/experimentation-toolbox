"""Standard-MCP-Server für die A/B-Auswertung.

Nur Bordmittel des Model Context Protocol, keine Sonderlogik:
- 3 Tools  -> die Aktionen (reine Berechnung, saubere Inputs)
- 2 Resources -> Domänenwissen (Modellwahl, Grenzen)
- 1 Prompt -> nutzer-gewählter Einstieg + Verhaltensanweisung

Die schmutzige Auflösung (Format, Spalten, welches Tool, Rückfragen) macht das
Modell, geleitet durch Prompt + Resources. Der Server rechnet nur.

Start (stdio):  python -m experimentation.server
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import tools
from .tools import (
    DecisionThreshold,
    NonNegativeFloat,
    NonNegativeInt,
    ObservationList,
    PositiveFloat,
    PositiveInt,
)

mcp = FastMCP("ab-test")


# ----------------------------------------------------------------- Tools
@mcp.tool()
def ab_test_binary(successes_a: NonNegativeInt, trials_a: PositiveInt,
                   successes_b: NonNegativeInt, trials_b: PositiveInt,
                   prior_a_alpha: PositiveFloat = 1.0, prior_a_beta: PositiveFloat = 1.0,
                   prior_b_alpha: PositiveFloat = 1.0, prior_b_beta: PositiveFloat = 1.0,
                   decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesianischer A/B-Test für eine BINÄRE Messung (passiert es / passiert es
    nicht, z. B. Konversion ja/nein). Modell: Beta-Binomial. Wählen, wenn die
    Messung pro Einheit nur zwei Auspägungen (0/1) hat. NICHT wählen, wenn gezählt
    wird, wie oft etwas passiert."""
    return tools.ab_test_binary(successes_a, trials_a, successes_b, trials_b,
                                prior_a_alpha, prior_a_beta, prior_b_alpha, prior_b_beta,
                                decision_threshold)


@mcp.tool()
def ab_test_counts(count_a: NonNegativeFloat, exposure_a: PositiveFloat,
                   count_b: NonNegativeFloat, exposure_b: PositiveFloat,
                   prior_a_shape: PositiveFloat = 0.001, prior_a_rate: PositiveFloat = 0.001,
                   prior_b_shape: PositiveFloat = 0.001, prior_b_rate: PositiveFloat = 0.001,
                   decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesianischer A/B-Test für ZÄHLDATEN / eine RATE (wie oft etwas passiert,
    z. B. Events pro Nutzer oder pro Zeit). Modell: Gamma-Poisson. count = Summe
    Events, exposure = Anzahl Einheiten/Zeit. Wählen bei nicht-negativen Ganzzahlen
    pro Einheit. NICHT wählen bei reinem ja/nein."""
    return tools.ab_test_counts(count_a, exposure_a, count_b, exposure_b,
                                prior_a_shape, prior_a_rate, prior_b_shape, prior_b_rate,
                                decision_threshold)


@mcp.tool()
def ab_test_continuous(values_a: ObservationList, values_b: ObservationList,
                       decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesianischer A/B-Test für eine KONTINUIERLICHE Messung (welcher Wert /
    wie viel, z. B. Umsatz pro Nutzer, Verweildauer). Modell: Normal mit
    Referenz-Prior; Ergebnis entspricht dem frequentistischen Welch-Vergleich.
    Wählen bei reellen Messwerten pro Einheit."""
    return tools.ab_test_continuous(values_a, values_b, decision_threshold)


# ----------------------------------------------------------------- Resources
@mcp.resource("guide://model-selection")
def model_selection() -> str:
    """Leitfaden: welches Tool für welche Messung."""
    return (
        "MODELLWAHL – Frage: 'Was beobachtest du pro Einheit?'\n"
        "- ob etwas passiert (ja/nein, 0/1)         -> ab_test_binary (Beta-Binomial)\n"
        "- wie oft etwas passiert (nicht-neg. ganze) -> ab_test_counts (Gamma-Poisson)\n"
        "- welcher Wert / wie viel (reelle Zahl)     -> ab_test_continuous (Normal)\n\n"
        "Mehrdeutig: 0/1 KANN eine gekappte Zählung sein; ganze Zahlen KÖNNEN "
        "kontinuierlich gemeint sein. Bei folgenreicher Mehrdeutigkeit den Nutzer "
        "fragen ('misst du OB oder WIE OFT?'), bevor ein Tool gewählt wird.\n\n"
        "Aggregationsebene (Nutzer/Session/Zeile) ist nie aus den Daten ableitbar "
        "und immer zu klären – sie steuert die Unabhängigkeitsannahme."
    )


@mcp.resource("guide://limits")
def limits() -> str:
    """Was dieses System NICHT kann (ehrlicher Fallback)."""
    return (
        "NICHT unterstützt (v1) – ehrlich abbrechen, nicht raten:\n"
        "- mehr als 2 Varianten (A/B/n)\n"
        "- kategorial mit >2 Kategorien, ordinale Skalen\n"
        "- Time-to-Event / Survival, hierarchische / Multi-Metric-Modelle\n\n"
        "Zwei Abbruchgründe getrennt nennen:\n"
        "- 'noch nicht implementiert' (Fall erkannt, kein Tool)\n"
        "- 'nicht verständlich' (Daten/Absicht unklar)\n"
        "Falls erkennbar, sagen was sich ändern müsste, damit es ginge."
    )


@mcp.resource("guide://priors")
def priors() -> str:
    """Wann und wie ein informativer Prior sinnvoll ist."""
    return (
        "PRIORS – Default ist uninformiert/schwach (nah am frequentistischen "
        "Ergebnis). Für reine, randomisierte Experimente ist das der ehrlichere "
        "Default: ein Experiment soll den Effekt UNVOREINGENOMMEN messen.\n\n"
        "Informativen Prior nur erwägen, wenn:\n"
        "- die Power klein ist (wenig Traffic, seltene Events, kurzes Fenster) –\n"
        "  bei großem n überstimmen die Daten den Prior ohnehin.\n"
        "- und nur auf dem CONTROL (bestehende Baseline mit Historie), NIE auf dem\n"
        "  Treatment – ein Prior aufs Treatment nimmt vorweg, was gemessen werden soll.\n\n"
        "Mechanik je Modell:\n"
        "- beta_binomial: Prior = (frühere Erfolge, frühere Misserfolge), addiert sich auf.\n"
        "- gamma_poisson: Prior = (frühere Events, frühere Exposure), addiert sich auf.\n"
        "- normal: KEIN Prior-Parameter in v1. Pragmatischer Ersatz: historische "
        "Pre-Treatment-Werte des Control mit in values einspeisen; Stärke über "
        "Fensterlänge / Subsampling dosieren.\n\n"
        "Pflicht-Vorbehalte: gilt nur unter Stationarität (Vergangenheit austauschbar "
        "mit Gegenwart). Gerade bei kleiner Power DOMINIERT der Prior das Ergebnis – "
        "dann ist es mehr Annahme als Messung. Im Output transparent machen, wie viel "
        "vom Resultat aus dem Prior vs. aus den neuen Daten stammt. Im Zweifel weglassen."
    )


# ----------------------------------------------------------------- Prompt
@mcp.prompt(title="A/B-Test auswerten")
def evaluate_ab_test(data: str) -> str:
    """Nutzer-Einstieg: Rohdaten rein, geführte bayesianische Auswertung."""
    return (
        "Werte das folgende A/B-Experiment bayesianisch aus.\n\n"
        "Vorgehen:\n"
        "1. Lies die Resourcen guide://model-selection und guide://limits "
        "(und guide://priors, falls Prior/kleine Power eine Rolle spielt).\n"
        "2. Bestimme Varianten-Spalte und Mess-Spalte. Bei Mehrdeutigkeit nachfragen.\n"
        "3. Wähle das passende Tool anhand 'Was wird gemessen?'. Bei folgenreicher "
        "Mehrdeutigkeit (z. B. 0/1 vs. Zählung) erst den Nutzer fragen.\n"
        "4. Kläre die Aggregationsebene (Nutzer/Session/Zeile) – immer.\n"
        "5. Führe das Tool GENAU EINMAL aus. Bei Fehler nicht erneut versuchen oder "
        "Annahmen biegen, sondern Grund + nötige Änderung zurückgeben.\n"
        "6. Führe alle getroffenen Annahmen offen mit und hänge sie ans Ergebnis.\n"
        "7. Erkläre das Ergebnis in einfacher Sprache (P(B>A), Uplift, Risiko), "
        "Statistik-Details nur auf Nachfrage.\n"
        "Passt kein Tool: ehrlicher Fallback mit Grund.\n\n"
        f"DATEN:\n{data}"
    )


if __name__ == "__main__":
    mcp.run()
