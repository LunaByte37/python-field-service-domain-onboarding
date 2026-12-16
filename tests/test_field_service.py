from unittest.mock import Mock

import pytest

from field_service import WorkOrder, send_technician_follow_up


def test_follow_up_is_sent_only_after_dispatch_is_complete() -> None:
    client = Mock()
    client.send_follow_up.return_value = {"message_id": "msg-1042"}
    order = WorkOrder("WO-1042", "customer@example.com", dispatch_status="complete",
                      technician_follow_up="Photo attached; repair verified.")

    result = send_technician_follow_up(client, order)

    assert result == {"order_id": "WO-1042", "message_id": "msg-1042"}
    client.send_follow_up.assert_called_once_with(
        "customer@example.com", "Work order WO-1042 follow-up", "Photo attached; repair verified."
    )


def test_follow_up_rejects_an_open_dispatch() -> None:
    with pytest.raises(ValueError, match="complete work order"):
        send_technician_follow_up(Mock(), WorkOrder("WO-9", "customer@example.com"))
