"""
SQLite database and tool handler for Grand Vertex Hotel.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

import config


# ── Database ────────────────────────────────────────────────────────────────


class Database:
    """Thin SQLite wrapper."""

    def __init__(self, db_path: Path = config.DB_PATH) -> None:
        self._path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        schema = Path(config.SCHEMA_PATH).read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema)

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self._connect() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    def execute(self, sql: str, params: tuple = ()) -> int:
        with self._connect() as conn:
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.lastrowid or 0

    # ── Hotel-specific queries ─────────────────────────────────────────────

    def get_available_rooms(
        self,
        room_type: Optional[str] = None,
        check_in: Optional[str] = None,
        check_out: Optional[str] = None,
    ) -> list[sqlite3.Row]:
        """Return rooms not booked in the given date range."""
        params: list[Any] = []
        sql = """
            SELECT r.*
            FROM rooms r
            WHERE r.is_available = 1
        """
        if room_type and room_type.lower() not in ("any", "all", ""):
            sql += " AND LOWER(r.room_type) = LOWER(?)"
            params.append(room_type)

        if check_in and check_out:
            sql += """
                AND r.room_id NOT IN (
                    SELECT b.room_id FROM bookings b
                    WHERE b.status = 'confirmed'
                      AND b.check_in_date  < ?
                      AND b.check_out_date > ?
                )
            """
            params.extend([check_out, check_in])

        return self.query(sql, tuple(params))

    def create_booking(
        self,
        room_id: int,
        guest_name: str,
        guest_phone: str,
        check_in: str,
        check_out: str,
        guests_count: int = 1,
        special_requests: str = "",
    ) -> dict:
        room = self.query("SELECT * FROM rooms WHERE room_id = ?", (room_id,))
        if not room:
            raise ValueError(f"Room {room_id} not found")

        price_per_night = float(room[0]["price_per_night"])
        d0 = datetime.strptime(check_in, "%Y-%m-%d").date()
        d1 = datetime.strptime(check_out, "%Y-%m-%d").date()
        nights = max(1, (d1 - d0).days)
        total_price = price_per_night * nights

        booking_id = self.execute(
            """
            INSERT INTO bookings
                (room_id, guest_name, guest_phone, check_in_date, check_out_date,
                 guests_count, special_requests, total_price, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'confirmed')
            """,
            (
                room_id,
                guest_name,
                guest_phone,
                check_in,
                check_out,
                guests_count,
                special_requests,
                total_price,
            ),
        )
        return {
            "booking_id": booking_id,
            "total_price": total_price,
            "nights": nights,
        }


# ── Tool Handler ────────────────────────────────────────────────────────────


class ToolHandler:
    """Maps LLM tool names to database operations."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def __call__(self, tool_name: str, args: dict) -> str:
        """Dispatch tool call and return string result."""
        try:
            if tool_name == "check_availability":
                return self._check_availability(args)
            elif tool_name == "make_booking":
                return self._make_booking(args)
            else:
                return f"Unknown tool: {tool_name}"
        except Exception as e:
            return f"Error executing {tool_name}: {e}"

    def _check_availability(self, args: dict) -> str:
        room_type = args.get("room_type", "any")
        check_in = args.get("check_in", str(date.today()))
        check_out = args.get("check_out", str(date.today()))

        rooms = self._db.get_available_rooms(room_type, check_in, check_out)
        if not rooms:
            return f"No {room_type} rooms available from {check_in} to {check_out}."

        lines = [f"Available {room_type} rooms ({check_in} to {check_out}):"]
        for r in rooms[:5]:  # cap at 5
            lines.append(
                f"  Room {r['room_number']} ({r['room_type']}) — "
                f"Rs {r['price_per_night']:,.0f}/night"
            )
        return "\n".join(lines)

    def _make_booking(self, args: dict) -> str:
        guest_name = args.get("guest_name", "")
        guest_phone = args.get("guest_phone", "")
        check_in = args.get("check_in", "")
        check_out = args.get("check_out", "")
        room_type = args.get("room_type", "standard")

        if not all([guest_name, guest_phone, check_in, check_out]):
            return "Missing required booking details."

        # Find first available room of requested type
        rooms = self._db.get_available_rooms(room_type, check_in, check_out)
        if not rooms:
            return f"No {room_type} rooms available for those dates."

        room_id = rooms[0]["room_id"]
        result = self._db.create_booking(
            room_id, guest_name, guest_phone, check_in, check_out
        )
        return (
            f"Booking confirmed! ID: {result['booking_id']}. "
            f"Room {rooms[0]['room_number']} ({room_type.title()}) "
            f"for {result['nights']} night(s). "
            f"Total: Rs {result['total_price']:,.0f}."
        )


# ── Singletons ──────────────────────────────────────────────────────────────

_db_instance: Database | None = None
_tool_instance: ToolHandler | None = None


def get_db() -> Database:
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance


def get_tool_handler() -> ToolHandler:
    global _tool_instance
    if _tool_instance is None:
        _tool_instance = ToolHandler(get_db())
    return _tool_instance
