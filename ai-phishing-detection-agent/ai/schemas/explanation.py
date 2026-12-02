
"""Validated AI explanation response schema."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


ShortText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=500,
    ),
]

ObservationText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=500,
    ),
]


class AIExplanation(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    summary: str = Field(
        min_length=1,
        max_length=500,
    )

    explanation: str = Field(
        min_length=1,
        max_length=3000,
    )

    key_observations: list[ObservationText] = Field(
        default_factory=list,
        max_length=10,
    )

    recommendations: list[ObservationText] = Field(
        default_factory=list,
        max_length=10,
    )

    limitations: list[ObservationText] = Field(
        default_factory=list,
        max_length=10,
    )
