
"""Main application service for PhishShield AI."""

import logging

from sqlalchemy.exc import SQLAlchemyError

from database.connection import SessionLocal

from application.orchestrator import analysis_orchestrator
from application.persistence import (
    analysis_persistence,
    PersistenceError,
)

logger = logging.getLogger(__name__)


class AnalysisServiceError(Exception):
    """Raised when an application analysis operation fails."""


class AnalysisService:

    def __init__(
        self,
        orchestrator=None,
        persistence=None,
        session_factory=None,
    ):
        self.orchestrator = orchestrator or analysis_orchestrator
        self.persistence = persistence or analysis_persistence
        self.session_factory = session_factory or SessionLocal

    @staticmethod
    def _normalize_result(result):
        """Convert Pydantic models or dictionaries into dictionaries."""

        if hasattr(result, "model_dump"):
            result = result.model_dump(mode="json")

        if not isinstance(result, dict):
            raise AnalysisServiceError(
                "The orchestrator returned an invalid result."
            )

        return result

    def analyze_and_save(
        self,
        analysis_type: str,
        content: str,
        generate_reports: bool = True,
    ) -> dict:
        """Run phishing analysis and persist the resulting assessment."""

        if analysis_type not in {"email", "url", "message"}:
            raise ValueError(
                "Analysis type must be email, url or message."
            )

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Analysis content cannot be empty.")

        session = None

        try:
            logger.info("Starting %s analysis.", analysis_type)

            # 1. Run the analysis engines.
            raw_result = self.orchestrator.analyze(
                analysis_type=analysis_type,
                content=content,
            )

            analysis_result = self._normalize_result(raw_result)

            # 2. Verify the result belongs to the submitted analysis type.
            if analysis_result.get("analysis_type") != analysis_type:
                raise AnalysisServiceError(
                    "The orchestrator returned a mismatched analysis type."
                )

            # Preserve the Pydantic-generated application UUID.
            application_analysis_id = analysis_result.get("analysis_id")

            # 3. Open a database session.
            session = self.session_factory()

            # 4. Persist the analysis and generate reports.
            persistence_result = self.persistence.persist(
                session=session,
                analysis_type=analysis_type,
                submitted_content=content,
                analysis_result=analysis_result,
                generate_reports=generate_reports,
            )

            logger.info(
                "Analysis saved. Database ID: %s",
                persistence_result.get("analysis_id"),
            )

            # 5. Return both application and database identifiers.
            return {
                "success": True,
                "analysis": analysis_result,
                "application_analysis_id": application_analysis_id,
                "persistence": persistence_result,
            }

        except (ValueError, AnalysisServiceError):
            raise

        except PersistenceError as exc:
            logger.exception("Analysis persistence failed.")

            raise AnalysisServiceError(
                "Analysis could not be saved successfully."
            ) from exc

        except SQLAlchemyError as exc:
            logger.exception("Database operation failed.")

            raise AnalysisServiceError(
                "A database error occurred during analysis."
            ) from exc

        except Exception as exc:
            logger.exception("Unexpected application service error.")

            raise AnalysisServiceError(
                "The analysis operation could not be completed."
            ) from exc

        finally:
            if session is not None:
                session.close()


analysis_service = AnalysisService()
