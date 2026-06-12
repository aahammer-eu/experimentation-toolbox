"""Shared input-constraint types for the action layer and the MCP server.

Pydantic's own constrained scalars (`NonNegativeInt`, `PositiveInt`,
`NonNegativeFloat`, `PositiveFloat`) are used directly wherever they fit — import
them from `pydantic`, do not re-declare them. This module holds only the
domain-specific constraints pydantic does not provide, defined once and imported
where needed.
"""

from typing import Annotated

from pydantic import Field

# --- A/B family ---
DecisionThreshold = Annotated[float, Field(ge=0.5, le=1.0)]
ObservationList = Annotated[list[float], Field(min_length=2)]

# --- experiment tracker ---
ExperimentName = Annotated[str, Field(min_length=8, max_length=120)]

# --- quasi-experimental family ---
OutcomeList = Annotated[list[float], Field(min_length=8)]
GroupList = Annotated[list[int], Field(min_length=8)]
PostTreatmentList = Annotated[list[bool], Field(min_length=8)]
SignificanceLevel = Annotated[float, Field(gt=0.0, lt=1.0)]
