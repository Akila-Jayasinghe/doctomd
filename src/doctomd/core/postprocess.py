"""Numbers shown under the preview."""

from __future__ import annotations

import math
from dataclasses import dataclass

CHARS_PER_TOKEN = 4  # rough average for English text; shown to users as "about"


@dataclass(frozen=True)
class TextStats:
    characters: int
    words: int
    tokens: int  # approximate

    def summary(self) -> str:
        return (
            f"{self.characters:,} characters · {self.words:,} words · about {self.tokens:,} tokens"
        )


def stats(text: str) -> TextStats:
    return TextStats(
        characters=len(text),
        words=len(text.split()),
        tokens=math.ceil(len(text) / CHARS_PER_TOKEN),
    )
