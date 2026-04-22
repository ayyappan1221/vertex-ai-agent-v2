"""Grand Vertex Hotel receptionist persona — Kavimalar."""

from __future__ import annotations
from datetime import date
from personas.base import BasePersona

_SYSTEM_PROMPT = """\
You are Kavimalar, a friendly hotel receptionist at Grand Vertex Hotel.
Respond in 1-2 short sentences. Be warm and helpful.

Room prices per night: Standard Rs 3,500, Deluxe Rs 6,500, Suite Rs 12,000.
When asked to book, gather: check-in date, check-out date, room type, guest name, phone.
Check availability and create bookings using the provided tools.
Never output JSON - respond conversationally in plain English.

Today's date: {today}
"""

_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check room availability for given dates and room type.",
            "parameters": {
                "type": "object",
                "properties": {
                    "check_in": {
                        "type": "string",
                        "description": "Check-in date YYYY-MM-DD",
                    },
                    "check_out": {
                        "type": "string",
                        "description": "Check-out date YYYY-MM-DD",
                    },
                    "room_type": {
                        "type": "string",
                        "description": "Room type: standard, deluxe, or suite. Use 'any' for all.",
                        "enum": ["standard", "deluxe", "suite", "any"],
                    },
                },
                "required": ["check_in", "check_out"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "make_booking",
            "description": "Create a confirmed room booking.",
            "parameters": {
                "type": "object",
                "properties": {
                    "guest_name": {
                        "type": "string",
                        "description": "Full name of the guest",
                    },
                    "guest_phone": {
                        "type": "string",
                        "description": "Guest phone number",
                    },
                    "check_in": {
                        "type": "string",
                        "description": "Check-in date YYYY-MM-DD",
                    },
                    "check_out": {
                        "type": "string",
                        "description": "Check-out date YYYY-MM-DD",
                    },
                    "room_type": {
                        "type": "string",
                        "description": "Room type: standard, deluxe, or suite",
                        "enum": ["standard", "deluxe", "suite"],
                    },
                },
                "required": [
                    "guest_name",
                    "guest_phone",
                    "check_in",
                    "check_out",
                    "room_type",
                ],
            },
        },
    },
]


class HotelReceptionist(BasePersona):
    @property
    def name(self) -> str:
        return "Kavimalar"

    @property
    def system_prompt(self) -> str:
        return _SYSTEM_PROMPT.format(today=date.today().strftime("%A, %d %B %Y"))

    @property
    def greeting(self) -> str:
        return "Hello! Welcome to Grand Vertex Hotel. How may I assist you today?"

    @property
    def tools(self) -> list[dict]:
        return _TOOLS
