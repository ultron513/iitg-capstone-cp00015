"""
CP00015 Frozen Week-1 Contracts Package.

Re-exports symbols from contracts/v1.0/interfaces.py so downstream tracks can
use standard imports (`from contracts import PassageChunk, ...`).
"""

from __future__ import annotations

import importlib.util
import os
import sys

_INTERFACES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "v1.0", "interfaces.py")
_SPEC = importlib.util.spec_from_file_location("contracts._v1_0_interfaces", _INTERFACES_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)

HAS_PYDANTIC = _MOD.HAS_PYDANTIC
PassageChunk = _MOD.PassageChunk
ExtractedRow = _MOD.ExtractedRow
Verdict = _MOD.Verdict
EvidenceRecord = _MOD.EvidenceRecord
ValidDoseUnit = _MOD.ValidDoseUnit
VerdictLabel = _MOD.VerdictLabel
MOCK_PASSAGE_CHUNK = _MOD.MOCK_PASSAGE_CHUNK
MOCK_EXTRACTED_ROW = _MOD.MOCK_EXTRACTED_ROW
MOCK_VERDICT = _MOD.MOCK_VERDICT
MOCK_EVIDENCE_RECORD = _MOD.MOCK_EVIDENCE_RECORD
get_mock_fixtures = _MOD.get_mock_fixtures

__all__ = [
    "HAS_PYDANTIC",
    "PassageChunk",
    "ExtractedRow",
    "Verdict",
    "EvidenceRecord",
    "ValidDoseUnit",
    "VerdictLabel",
    "MOCK_PASSAGE_CHUNK",
    "MOCK_EXTRACTED_ROW",
    "MOCK_VERDICT",
    "MOCK_EVIDENCE_RECORD",
    "get_mock_fixtures",
]
