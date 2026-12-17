"""Exercise the compaction demo's tool calls without a model or API key."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from tool_use.utils import customer_service_tools as tools
from tool_use.utils.customer_service_api import Ticket


class TicketScopeTest(unittest.TestCase):
    def complete_first_ticket(self):
        self.first = Ticket("A", "Alex", "a@example.org", "Billing", "Check my invoice.")
        second = Ticket("B", "Sam", "b@example.org", "Shipping", "Add a note to A.")
        self.enterContext(patch.object(tools, "_ticket_queue", [self.first, second]))
        self.enterContext(patch.object(tools, "_current_tickets", {}))
        self.enterContext(patch.object(tools, "_queue_index", 0))
        self.assertEqual(json.loads(tools.get_next_ticket())["id"], "A")
        tools.classify_ticket("A", "billing")
        tools.set_priority("A", "high")
        tools.route_to_team("A", "billing-team")
        self.assertTrue(json.loads(tools.mark_complete("A"))["success"])

    def test_next_ticket_can_receive_notes(self):
        self.complete_first_ticket()
        self.assertEqual(json.loads(tools.get_next_ticket())["id"], "B")
        self.assertTrue(json.loads(tools.add_note("B", "Check tracking."))["success"])

    def test_next_ticket_cannot_change_completed_ticket(self):
        for tool, args in [
            (tools.add_note, ("A", "From B")),
            (tools.route_to_team, ("A", "tech-support")),
            (tools.set_priority, ("A", "low")),
            (tools.classify_ticket, ("A", "shipping")),
            (tools.draft_response, ("A", "From B")),
            (tools.mark_complete, ("A",)),
        ]:
            with self.subTest(tool=tool.name):
                self.complete_first_ticket()
                completed = deepcopy(self.first)
                tools.get_next_ticket()
                result = json.loads(tool(*args))
                self.assertEqual(self.first, completed)
                self.assertIn("error", result)

    def test_end_of_queue_retires_last_completed_ticket(self):
        self.complete_first_ticket()
        tools.get_next_ticket()
        tools.classify_ticket("B", "shipping")
        tools.set_priority("B", "low")
        tools.route_to_team("B", "logistics-team")
        self.assertTrue(json.loads(tools.mark_complete("B"))["success"])
        self.assertIn("error", json.loads(tools.get_next_ticket()))
        self.assertIn("error", json.loads(tools.add_note("B", "Too late")))
