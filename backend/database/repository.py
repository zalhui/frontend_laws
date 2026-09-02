from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from backend.database.db import get_connection


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_document(*, filename: str, file_path: str, file_type: str) -> dict[str, Any]:
    document_id = str(uuid4())
    created_at = _utc_now()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO documents (id, filename, file_path, file_type, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (document_id, filename, file_path, file_type, created_at),
        )
        connection.commit()

    return get_document(document_id)


def get_document(document_id: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()

    return dict(row) if row else None


def create_analysis(*, old_document_id: str, new_document_id: str) -> dict[str, Any]:
    analysis_id = str(uuid4())
    now = _utc_now()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO analyses (
                id, old_document_id, new_document_id, status,
                result_json, error, metadata_json, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (analysis_id, old_document_id, new_document_id, "queued", None, None, None, now, now),
        )
        connection.commit()

    return get_analysis(analysis_id)


def update_analysis(
    analysis_id: str,
    *,
    status: str | None = None,
    result: list[dict[str, Any]] | None = None,
    error: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    current = get_analysis(analysis_id)
    if not current:
        return

    next_status = status or current["status"]
    next_error = error if error is not None else current.get("error")
    next_metadata = metadata if metadata is not None else current.get("metadata", {})
    next_result = result if result is not None else current.get("changes", [])

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE analyses
            SET status = ?, result_json = ?, error = ?, metadata_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                next_status,
                json.dumps(next_result, ensure_ascii=False),
                next_error,
                json.dumps(next_metadata, ensure_ascii=False),
                _utc_now(),
                analysis_id,
            ),
        )
        connection.commit()


def replace_changes(analysis_id: str, changes: list[dict[str, Any]]) -> None:
    with get_connection() as connection:
        connection.execute("DELETE FROM changes WHERE analysis_id = ?", (analysis_id,))
        connection.executemany(
            """
            INSERT INTO changes (
                analysis_id, old_text, new_text, risk, law_article,
                explanation, conflict, similarity_score, law_matches_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    analysis_id,
                    change.get("old", ""),
                    change.get("new", ""),
                    change.get("risk", "green"),
                    change.get("law", ""),
                    change.get("explanation", ""),
                    int(bool(change.get("conflict"))),
                    change.get("similarity_score"),
                    json.dumps(change.get("law_matches", []), ensure_ascii=False),
                )
                for change in changes
            ],
        )
        connection.commit()


def get_analysis(analysis_id: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        analysis_row = connection.execute(
            "SELECT * FROM analyses WHERE id = ?",
            (analysis_id,),
        ).fetchone()

        if not analysis_row:
            return None

        change_rows = connection.execute(
            """
            SELECT old_text, new_text, risk, law_article, explanation,
                   conflict, similarity_score, law_matches_json
            FROM changes
            WHERE analysis_id = ?
            ORDER BY id ASC
            """,
            (analysis_id,),
        ).fetchall()

    analysis = dict(analysis_row)
    analysis["metadata"] = json.loads(analysis["metadata_json"]) if analysis["metadata_json"] else {}
    analysis["changes"] = [
        {
            "old": row["old_text"] or "",
            "new": row["new_text"] or "",
            "risk": row["risk"] or "green",
            "law": row["law_article"] or "",
            "explanation": row["explanation"] or "",
            "conflict": bool(row["conflict"]),
            "similarity_score": row["similarity_score"],
            "law_matches": json.loads(row["law_matches_json"]) if row["law_matches_json"] else [],
        }
        for row in change_rows
    ]
    return analysis
