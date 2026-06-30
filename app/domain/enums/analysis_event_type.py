"""Analysis event type enumeration."""

from enum import StrEnum


class AnalysisEventType(StrEnum):
    CONSENSUS = "consensus"
    DIVERGENCE = "divergence"
    EMOTION_SHIFT = "emotion_shift"
    KEY_QUOTE = "key_quote"
