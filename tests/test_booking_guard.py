from app.services.booking_flow import confirmed_booking_facts
from app.services.reply_guard import drop_unbacked_booking_claim


class ToolCall:
    def __init__(self, name, result):
        self.tool_name = name
        self.result = result


def test_a_failed_tool_result_is_not_a_booking():
    facts = confirmed_booking_facts([ToolCall("book_appointment", {"error": "not saved"})])
    assert facts is None


def test_a_cancelled_status_is_not_a_booking():
    facts = confirmed_booking_facts(
        [ToolCall("book_appointment", {"appointmentId": "apt-1", "status": "CANCELLED"})]
    )
    assert facts is None


def test_a_saved_appointment_id_is_a_booking():
    facts = confirmed_booking_facts(
        [
            ToolCall(
                "book_appointment",
                {
                    "appointmentId": "apt-1",
                    "status": "CONFIRMED",
                    "service": "Cleaning",
                    "date": "2026-10-28",
                    "time": "09:00 AM",
                },
            )
        ]
    )
    assert facts is not None
    assert facts["service"] == "Cleaning"


def test_an_unbacked_confirmation_is_replaced():
    text = drop_unbacked_booking_claim("You're booked for tomorrow.", False, "english")
    assert "not booked" in text.lower()


def test_a_backed_confirmation_is_kept():
    text = drop_unbacked_booking_claim("You're booked for tomorrow.", True, "english")
    assert "You're booked" in text
