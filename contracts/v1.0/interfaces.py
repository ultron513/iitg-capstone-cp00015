"""
Frozen Week-1 Inter-Agent Interface Contracts for CP00015 (contracts/v1.0/interfaces.py).

Defines PassageChunk, ExtractedRow, Verdict, EvidenceRecord, and deterministic
Week-1 mock fixtures aligned with Charter Section 4.2 and Appendix A (Table 14).
Uses Pydantic v2 BaseModel when installed, falling back cleanly to validated
standard-library dataclasses in minimal offline environments.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Literal, Tuple, Union

try:
    from pydantic import BaseModel, ConfigDict, Field, field_validator  # type: ignore

    HAS_PYDANTIC = True
except ImportError:  # pragma: no cover
    HAS_PYDANTIC = False


_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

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


def _validate_hex64(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not _HEX64_RE.match(value):
        raise ValueError(f"{field_name} must be a 64-character lowercase hex SHA-256 digest")
    return value


def _validate_span(span: Tuple[int, int]) -> Tuple[int, int]:
    if len(span) != 2 or span[0] < 0 or span[0] >= span[1]:
        raise ValueError(f"Invalid span {span}: expected 0 <= start < end")
    return (int(span[0]), int(span[1]))


def _validate_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be non-empty")
    return value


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

        @field_validator("chunk_id")
        @classmethod
        def _check_chunk_id(cls, v: str) -> str:
            return _validate_hex64(v, "chunk_id")

        @field_validator("text")
        @classmethod
        def _check_text(cls, v: str) -> str:
            return _validate_non_empty(v, "PassageChunk.text")

        @field_validator("span")
        @classmethod
        def _check_span(cls, v: Tuple[int, int]) -> Tuple[int, int]:
            return _validate_span(v)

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

        @field_validator("source_sentence")
        @classmethod
        def _check_sentence(cls, v: str) -> str:
            return _validate_non_empty(v, "ExtractedRow.source_sentence")

        @field_validator("span")
        @classmethod
        def _check_span(cls, v: Tuple[int, int]) -> Tuple[int, int]:
            return _validate_span(v)

    class Verdict(BaseModel):
        row_id: str
        field: str
        label: VerdictLabel
        conf: float = Field(ge=0.0, le=1.0)

    class EvidenceRecord(BaseModel):
        row: ExtractedRow
        flags: List[str] = Field(default_factory=list)
        sha256: str

        @field_validator("sha256")
        @classmethod
        def _check_sha256(cls, v: str) -> str:
            return _validate_hex64(v, "EvidenceRecord.sha256")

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
            _validate_hex64(self.chunk_id, "chunk_id")
            _validate_non_empty(self.text, "PassageChunk.text")
            self.span = _validate_span(self.span)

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

        def __post_init__(self) -> None:
            _validate_non_empty(self.source_sentence, "ExtractedRow.source_sentence")
            self.span = _validate_span(self.span)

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
            _validate_hex64(self.sha256, "EvidenceRecord.sha256")

        def model_dump(self) -> Dict[str, Any]:
            return asdict(self)


# Deterministic Week-1 Mock Fixtures for isolated cross-track CI (Charter Section 4.2 & Table 13)
_MOCK_SENTENCE = "Curcumin (20 uM) significantly inhibited NF-kappaB activation in RA synovial fibroblasts."
_MOCK_CHUNK_ID = hashlib.sha256(b"10.1371/journal.pone.0145539:0:0:87").hexdigest()
_MOCK_RECORD_SHA = hashlib.sha256(_MOCK_SENTENCE.encode("utf-8")).hexdigest()

MOCK_PASSAGE_CHUNK = PassageChunk(
    chunk_id=_MOCK_CHUNK_ID,
    paper_id="10.1371/journal.pone.0145539",
    section="Results",
    text=_MOCK_SENTENCE,
    span=(0, len(_MOCK_SENTENCE)),
    title="Metabolomic Elucidation of the Effects of Curcumin on Fibroblast-Like Synoviocytes in Rheumatoid Arthritis",
    metadata={"page_number": 1, "bbox": [50.0, 100.0, 500.0, 140.0], "is_table": False},
)

MOCK_EXTRACTED_ROW = ExtractedRow(
    row_id="mock-row-001",
    paper_id="10.1371/journal.pone.0145539",
    compound="curcumin",
    plant_source="Curcuma longa",
    target="NF-kappaB",
    assay_type="in vitro RA-FLS assay",
    outcome="inhibited",
    dose_val=20.0,
    unit="uM",
    citation_id=_MOCK_CHUNK_ID,
    source_sentence=_MOCK_SENTENCE,
    span=(0, len(_MOCK_SENTENCE)),
)

MOCK_VERDICT = Verdict(
    row_id="mock-row-001",
    field="dose_val",
    label="SUPPORTED",
    conf=0.99,
)

MOCK_EVIDENCE_RECORD = EvidenceRecord(
    row=MOCK_EXTRACTED_ROW,
    flags=[],
    sha256=_MOCK_RECORD_SHA,
)


def get_mock_fixtures() -> Dict[str, Any]:
    """Return fresh deep copies of deterministic Week-1 contract fixtures."""
    return {
        "passage_chunk": PassageChunk(**MOCK_PASSAGE_CHUNK.model_dump()),
        "extracted_row": ExtractedRow(**MOCK_EXTRACTED_ROW.model_dump()),
        "verdict": Verdict(**MOCK_VERDICT.model_dump()),
        "evidence_record": EvidenceRecord(
            row=ExtractedRow(**MOCK_EXTRACTED_ROW.model_dump()),
            flags=list(MOCK_EVIDENCE_RECORD.flags),
            sha256=MOCK_EVIDENCE_RECORD.sha256,
        ),
    }
