from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Analysis, AnalysisEvent


def purge_expired_content(session: Session) -> int:
    now = datetime.now(timezone.utc)

    statement = select(Analysis).where(
        Analysis.submitted_content.is_not(None),
        Analysis.content_expires_at.is_not(None),
        Analysis.content_expires_at <= now,
    )

    expired_analyses = list(session.scalars(statement).all())

    purged_count = 0

    try:
        for analysis in expired_analyses:
            analysis.submitted_content = None
            analysis.content_purged_at = now

            event = AnalysisEvent(
                analysis_id=analysis.id,
                event_type="content_purged",
                event_description=(
                    "Original submitted content purged "
                    "after its retention period."
                ),
                component="retention_service",
            )

            session.add(event)
            purged_count += 1

        session.commit()
        return purged_count

    except Exception:
        session.rollback()
        raise
    