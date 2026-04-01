from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from src.db.connection import get_connection, init_db


class SessionRepository:
    """CRUD operations for interview sessions and cross-session memory."""

    def __init__(self, db_path: str | None = None) -> None:
        init_db(db_path)
        self._db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self._db_path)

    def create_session(
        self,
        session_id: str,
        resume_name: str,
        target_role: str,
    ) -> None:
        conn = self._conn()
        conn.execute(
            "INSERT INTO sessions (session_id, resume_name, target_role) VALUES (?, ?, ?)",
            (session_id, resume_name, target_role),
        )
        conn.commit()
        conn.close()

    def finish_session(self, session_id: str, final_score: dict | None = None) -> None:
        conn = self._conn()
        conn.execute(
            "UPDATE sessions SET finished_at = ?, final_score = ? WHERE session_id = ?",
            (datetime.now().isoformat(), json.dumps(final_score) if final_score else None, session_id),
        )
        conn.commit()
        conn.close()

    def save_examined_topics(self, session_id: str, topics: list[str], stage: str) -> None:
        conn = self._conn()
        conn.executemany(
            "INSERT INTO examined_topics (session_id, topic, stage) VALUES (?, ?, ?)",
            [(session_id, topic, stage) for topic in topics],
        )
        conn.commit()
        conn.close()

    def get_all_examined_topics(self, resume_name: str) -> list[str]:
        """Get all previously examined topics for a candidate (by name)."""
        conn = self._conn()
        rows = conn.execute(
            """
            SELECT DISTINCT et.topic
            FROM examined_topics et
            JOIN sessions s ON et.session_id = s.session_id
            WHERE s.resume_name = ?
            ORDER BY et.examined_at DESC
            """,
            (resume_name,),
        ).fetchall()
        conn.close()
        return [row["topic"] for row in rows]

    def save_stage_evaluation(self, session_id: str, evaluation: dict) -> None:
        conn = self._conn()
        conn.execute(
            """
            INSERT INTO stage_evaluations
            (session_id, stage, technical_depth, communication_clarity,
             logical_reasoning, practical_experience, specific_feedback, topics_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                evaluation["stage"],
                evaluation["technical_depth"],
                evaluation["communication_clarity"],
                evaluation["logical_reasoning"],
                evaluation["practical_experience"],
                evaluation["specific_feedback"],
                json.dumps(evaluation.get("topics_examined", [])),
            ),
        )
        conn.commit()
        conn.close()

    def save_message(self, session_id: str, message: dict) -> None:
        conn = self._conn()
        conn.execute(
            """
            INSERT INTO conversation_log (session_id, role, content, stage, turn_number)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session_id,
                message.get("role", ""),
                message.get("content", ""),
                message.get("stage", ""),
                message.get("turn_number", 0),
            ),
        )
        conn.commit()
        conn.close()

    def get_session_history(self, resume_name: str) -> list[dict]:
        """Get all past sessions for a candidate."""
        conn = self._conn()
        rows = conn.execute(
            """
            SELECT session_id, resume_name, target_role, display_name,
                   started_at, finished_at, final_score
            FROM sessions
            WHERE resume_name = ?
            ORDER BY started_at DESC
            """,
            (resume_name,),
        ).fetchall()
        conn.close()
        return [
            {
                "session_id": row["session_id"],
                "resume_name": row["resume_name"],
                "target_role": row["target_role"],
                "display_name": row["display_name"],
                "started_at": row["started_at"],
                "finished_at": row["finished_at"],
                "final_score": json.loads(row["final_score"]) if row["final_score"] else None,
            }
            for row in rows
        ]

    def rename_session(self, session_id: str, display_name: str) -> bool:
        """Rename a session. Returns True if the session was found."""
        conn = self._conn()
        try:
            cursor = conn.execute(
                "UPDATE sessions SET display_name = ? WHERE session_id = ?",
                (display_name, session_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all related data. Returns True if session existed."""
        conn = self._conn()
        try:
            conn.execute("BEGIN")
            conn.execute("DELETE FROM conversation_log WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM stage_evaluations WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM examined_topics WHERE session_id = ?", (session_id,))
            cursor = conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_session_replay(self, session_id: str) -> dict | None:
        """Get full session data for replay: metadata + messages + evaluations."""
        conn = self._conn()
        try:
            session = conn.execute(
                """
                SELECT session_id, resume_name, target_role, display_name,
                       started_at, finished_at, final_score
                FROM sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if not session:
                return None

            messages = conn.execute(
                """
                SELECT role, content, stage, turn_number, created_at
                FROM conversation_log
                WHERE session_id = ?
                ORDER BY turn_number, created_at
                """,
                (session_id,),
            ).fetchall()

            evaluations = conn.execute(
                """
                SELECT stage, technical_depth, communication_clarity,
                       logical_reasoning, practical_experience,
                       specific_feedback, topics_json
                FROM stage_evaluations
                WHERE session_id = ?
                ORDER BY evaluated_at
                """,
                (session_id,),
            ).fetchall()
        finally:
            conn.close()

        return {
            "session": {
                "session_id": session["session_id"],
                "resume_name": session["resume_name"],
                "target_role": session["target_role"],
                "display_name": session["display_name"],
                "started_at": session["started_at"],
                "finished_at": session["finished_at"],
                "final_score": json.loads(session["final_score"]) if session["final_score"] else None,
            },
            "messages": [
                {
                    "role": m["role"],
                    "content": m["content"],
                    "stage": m["stage"],
                    "turn_number": m["turn_number"],
                }
                for m in messages
            ],
            "stage_evaluations": [
                {
                    "stage": e["stage"],
                    "technical_depth": e["technical_depth"],
                    "communication_clarity": e["communication_clarity"],
                    "logical_reasoning": e["logical_reasoning"],
                    "practical_experience": e["practical_experience"],
                    "specific_feedback": e["specific_feedback"],
                    "topics_examined": json.loads(e["topics_json"]) if e["topics_json"] else [],
                }
                for e in evaluations
            ],
        }
