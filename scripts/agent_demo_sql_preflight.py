"""Read-only identity and existing-schema check for the isolated Agent demo."""
from __future__ import annotations

import json
import sys


DATABASE = "LMS_DeepTutor_UI_Test"


def main() -> int:
    try:
        import pyodbc

        connection = pyodbc.connect(
            "DRIVER={ODBC Driver 17 for SQL Server};"
            "SERVER=localhost;DATABASE=LMS_DeepTutor_UI_Test;"
            "Trusted_Connection=yes;TrustServerCertificate=yes;Connection Timeout=5",
            timeout=5,
        )
        cursor = connection.cursor()
        cursor.execute(
            "SELECT DB_NAME(), CONVERT(nvarchar(128), SERVERPROPERTY('ServerName'))"
        )
        database, server = cursor.fetchone()

        required_columns = {
            "QuizDefinitions": "quiz_id course_id topic difficulty questions_json created_at context_json",
            "QuizAttempts": "attempt_id quiz_id student_id course_id status started_at submitted_at",
            "QuizAnswers": "attempt_id question_id selected_option_id correct",
            "Flashcards": "flashcard_id course_id topic created_at artifact_json",
            "FlashcardReviews": "review_id student_id flashcard_id rating reviewed_at",
            "LearningEvents": "event_id student_id course_id topic event_type source_id correct rating created_at",
            "TopicMastery": "mastery_id student_id course_id topic mastery_score mastery_level confidence_level evidence_count last_updated_at",
            "VerifiedLearningArtifacts": "artifact_type artifact_id owner_ref course_id payload_json created_at",
            "ReviewBatches": "batch_id attempt_id owner_ref course_id status lease_id provenance_json created_at updated_at",
            "ReviewBatchCards": "batch_id flashcard_id chapter_id",
        }
        cursor.execute(
            "SELECT t.name,c.name FROM sys.tables t "
            "JOIN sys.columns c ON c.object_id=t.object_id"
        )
        columns = {(row[0], row[1]) for row in cursor.fetchall()}
        missing = [
            f"{table}.{column}"
            for table, names in required_columns.items()
            for column in names.split()
            if (table, column) not in columns
        ]
        cursor.execute("SELECT OBJECT_NAME(object_id),name FROM sys.indexes")
        indexes = {(row[0], row[1]) for row in cursor.fetchall()}
        needed_indexes = {
            ("QuizAttempts", "UX_QuizAttempts_Active"),
            ("VerifiedLearningArtifacts", "IX_VerifiedLearningArtifacts_OwnerCourse"),
        }
        cursor.execute("SELECT COUNT_BIG(*) FROM dbo.QuizAttempts")
        attempts = int(cursor.fetchone()[0])
        cursor.execute("SELECT COUNT_BIG(*) FROM dbo.VerifiedLearningArtifacts")
        artifacts = int(cursor.fetchone()[0])
        connection.close()

        result = {
            "server": server,
            "database": database,
            "schema_ok": not missing and needed_indexes.issubset(indexes),
            "missing": missing,
            "attempts": attempts,
            "artifacts": artifacts,
        }
        print(json.dumps(result))
        return 0 if database == DATABASE and result["schema_ok"] else 3
    except Exception as exc:  # Safe summary only; never print connection details.
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)[:400]}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
