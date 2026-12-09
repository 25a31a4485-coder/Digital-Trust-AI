"""Module 10: Community Scam Reporting — PII redaction, trend aggregation, and review workflow."""

from typing import Any, Dict, List, Optional

from backend.database import db
from backend.utils.security import redact_pii


def submit_community_report(
    user_id: Optional[int],
    category: str,
    title: str,
    description: str,
    suspected_url_or_entity: Optional[str],
    report_language: str,
    evidence_file_path: Optional[str] = None,
) -> int:
    clean_title = redact_pii(title.strip())
    clean_desc = redact_pii(description.strip())
    clean_entity = redact_pii(suspected_url_or_entity.strip()) if suspected_url_or_entity else None

    return db.execute(
        """
        INSERT INTO community_reports (
            user_id, category, title, description, suspected_url_or_entity,
            evidence_file_path, report_language, status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'Pending review')
        """,
        (
            user_id,
            category,
            clean_title[:200],
            clean_desc,
            clean_entity[:1024] if clean_entity else None,
            evidence_file_path,
            report_language,
        ),
    )


def list_public_reports(status_filter: Optional[str] = None, limit: int = 50) -> Dict[str, Any]:
    params: List[Any] = []
    where = ""
    if status_filter:
        where = "WHERE cr.status = %s"
        params.append(status_filter)

    rows = db.fetch_all(
        f"""
        SELECT cr.id, cr.category, cr.title, cr.description, cr.suspected_url_or_entity,
               cr.report_language, cr.status, cr.reviewer_notes, cr.created_at, cr.updated_at
        FROM community_reports cr
        {where}
        ORDER BY cr.created_at DESC
        LIMIT %s
        """,
        tuple(params + [limit]),
    )

    # Mask any residual PII & never return private evidence file paths or user emails publicly
    for row in rows:
        row["title"] = redact_pii(row["title"])
        row["description"] = redact_pii(row["description"])
        if row.get("suspected_url_or_entity"):
            row["suspected_url_or_entity"] = redact_pii(row["suspected_url_or_entity"])

    trends = db.fetch_all(
        """
        SELECT category, status, COUNT(*) AS count
        FROM community_reports
        GROUP BY category, status
        ORDER BY count DESC
        """
    )

    return {
        "reports": rows,
        "trends": trends,
        "verification_disclaimer": "Community-submitted reports represent user observations and are not verified facts unless confirmed through official review.",
    }
