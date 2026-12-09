"""Persist scans, unified results, XAI explanations, evidence, and audit logs to MySQL."""

import json
import logging
from typing import Any, Dict, List, Optional

from backend.database import db
from backend.schemas.common import EvidenceItem, ExplanationBlock, UnifiedRiskAssessment

logger = logging.getLogger("digital_trust.persistence")


def create_scan_record(
    user_id: Optional[int],
    module_type: str,
    input_summary: str,
    input_language: str,
    output_language: str,
    file_path: Optional[str] = None,
    file_hash_sha256: Optional[str] = None,
) -> int:
    return db.execute(
        """
        INSERT INTO scans (
            user_id, module_type, input_summary, input_language,
            output_language, file_path, file_hash_sha256, status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'completed')
        """,
        (
            user_id,
            module_type,
            input_summary[:500],
            input_language[:16],
            output_language[:8],
            file_path,
            file_hash_sha256,
        ),
    )


def save_scan_result_and_xai(
    scan_id: int,
    risk: UnifiedRiskAssessment,
    model_version: str,
    explanations: List[ExplanationBlock],
    evidence_items: Optional[List[EvidenceItem]] = None,
    extracted_claim: Optional[str] = None,
    verification_status: Optional[str] = None,
) -> None:
    db.execute(
        """
        INSERT INTO scan_results (
            scan_id, prediction_label, risk_level, calibrated_confidence,
            risk_score, model_version, summary_text, safety_recommendation, raw_signals_json
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            scan_id,
            risk.prediction_label[:120],
            risk.risk_level,
            risk.calibrated_confidence,
            risk.risk_score,
            model_version[:64],
            risk.summary,
            "\n".join(risk.safety_recommendations),
            json.dumps({"module_signals": risk.module_signals, "rule_trace": risk.rule_trace}, ensure_ascii=False),
        ),
    )

    for exp in explanations:
        db.execute(
            """
            INSERT INTO ai_explanations (
                scan_id, method, feature_contributions_json,
                highlighted_segments_json, explanation_text, limitations_note
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                exp.method,
                json.dumps([fc.model_dump() for fc in exp.feature_contributions], ensure_ascii=False),
                json.dumps(exp.highlighted_segments, ensure_ascii=False),
                exp.summary,
                exp.limitations,
            ),
        )

    if evidence_items:
        for ev in evidence_items:
            db.execute(
                """
                INSERT INTO fact_check_evidence (
                    scan_id, extracted_claim, verification_status, evidence_stance,
                    source_name, source_url, publication_date, excerpt, similarity_score
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    scan_id,
                    (extracted_claim or "")[:2000],
                    verification_status or "Insufficient evidence",
                    ev.stance,
                    ev.source_name[:255],
                    (ev.source_url or "")[:2048] or None,
                    (ev.publication_date or "")[:64] or None,
                    ev.excerpt,
                    ev.similarity_score,
                ),
            )


def write_audit_log(
    user_id: Optional[int],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        db.execute(
            """
            INSERT INTO audit_logs (user_id, action, resource_type, resource_id, ip_address, details_json)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                user_id,
                action[:120],
                resource_type[:80],
                resource_id[:80] if resource_id else None,
                ip_address[:64] if ip_address else None,
                json.dumps(details or {}, ensure_ascii=False),
            ),
        )
    except Exception as exc:
        logger.warning("Audit log write skipped: %s", exc)
