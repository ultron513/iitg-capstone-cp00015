"""
Frozen Week-1 Inter-Agent Interface Contracts for CP00015 (contracts/v1.0/interfaces.py).

Defines PassageChunk, ExtractedRow, Verdict, and EvidenceRecord aligned with
Charter Appendix A (Table 14). Uses Pydantic v2 BaseModel when installed,
falling back cleanly to validated standard-library dataclasses in minimal offline
environments.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Literal, Optional, Tuple, Union

try:
    from pydantic import BaseModel, Field, ConfigDict  # type: ignore

    HAS_PYDANTIC = True
except ImportError:  # pragma: no cover
    HAS_PYDANTIC = False


ValidDoseUnit = Literal[
    "nM",
    "uM",
    "mM",
    "mg/kg",
    "ug/mL",
    "not_stated",
    "not_applicable",
]

VerdictLabel = Literal["SUPPORTED", "DELETE"]


if HAS_PYDANTIC:

    class PassageChunk(BaseModel):
        model_config = ConfigDict(extra="allow")

        chunk_id: str
        paper_id: str
        section: str
        text: str
        span: Tuple[int, int]
        title: str = ""
        metadata: Dict[str, Any] = Field(default_factory=dict)

        @classmethod
        def from_parser_dict(cls, item: Dict[str, Any]) -> "PassageChunk":
            """Adapt parser output dictionary into canonical PassageChunk contract."""
            return cls(
                chunk_id=item["chunk_id"],
                paper_id=item.get("paper_id") or item["doi"],
                section=item.get("section") or item["section_title"],
                text=item["text"],
                span=(int(item["char_start"]), int(item["char_end"])),
                title=item.get("title", ""),
                metadata=item.get("metadata", {}),
            )

    class ExtractedRow(BaseModel):
        row_id: str
        paper_id: str
        compound: str
        plant_source: str
        target: str
        assay_type: str
        outcome: str
        dose_val: Union[float, str]
        unit: ValidDoseUnit
        citation_id: str
        source_sentence: str
        span: Tuple[int, int]

    class Verdict(BaseModel):
        row_id: str
        field: str
        label: VerdictLabel
        conf: float = Field(ge=0.0, le=1.0)

    class EvidenceRecord(BaseModel):
        row: ExtractedRow
        flags: List[str] = Field(default_factory=list)
        sha256: str

else:

    @dataclass
    class PassageChunk:
        chunk_id: str
        paper_id: str
        section: str
        text: str
        span: Tuple[int, int]
        title: str = ""
        metadata: Dict[str, Any] = field(default_factory=dict)

        def __post_init__(self) -> None:
            if len(self.chunk_id) != 64:
                raise ValueError("chunk_id must be a 64-character SHA-256 hex digest")
            if not self.text.strip():
                raise ValueError("PassageChunk.text must be non-empty")
            if self.span[0] < 0 or self.span[0] >= self.span[1]:
                raise ValueError(f"Invalid span {self.span}: expected 0 <= start < end")

        def model_dump(self) -> Dict[str, Any]:
            return asdict(self)

        @classmethod
        def from_parser_dict(cls, item: Dict[str, Any]) -> "PassageChunk":
            """Adapt parser output dictionary into canonical PassageChunk contract."""
            return cls(
                chunk_id=item["chunk_id"],
                paper_id=item.get("paper_id") or item["doi"],
                section=item.get("section") or item["section_title"],
                text=item["text"],
                span=(int(item["char_start"]), int(item["char_end"])),
                title=item.get("title", ""),
                metadata=item.get("metadata", {}),
            )

    @dataclass
    class ExtractedRow:
        row_id: str
        paper_id: str
        compound: str
        plant_source: str
        target: str
        assay_type: str
        outcome: str
        dose_val: Union[float, str]
        unit: ValidDoseUnit
        citation_id: str
        source_sentence: str
        span: Tuple[int, int]

        def model_dump(self) -> Dict[str, Any]:
            return asdict(self)

    @dataclass
    class Verdict:
        row_id: str
        field: str
        label: VerdictLabel
        conf: float

        def __post_init__(self) -> None:
            if self.label not in ("SUPPORTED", "DELETE"):
                raise ValueError(f"Invalid Verdict.label: {self.label}")
            if not (0.0 <= self.conf <= 1.0):
                raise ValueError(f"Verdict.conf out of [0, 1]: {self.conf}")

        def model_dump(self) -> Dict[str, Any]:
            return asdict(self)

    @dataclass
    class EvidenceRecord:
        row: ExtractedRow
        flags: List[str]
        sha256: str

        def __post_init__(self) -> None:
            if len(self.sha256) != 64:
                raise ValueError("EvidenceRecord.sha256 must be 64-character hex digest")

        def model_dump(self) -> Dict[str, Any]:
            return asdict(self)
