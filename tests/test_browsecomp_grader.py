from unittest.mock import Mock

import pytest
from anthropic.types import TextBlock, ThinkingBlock

from evals.agentic_search.utils.agentic_search import grade_browsecomp


def text(value: str) -> TextBlock:
    return TextBlock(type="text", text=value)


thinking = ThinkingBlock(type="thinking", thinking="A", signature="test")


@pytest.mark.parametrize(
    ("blocks", "expected"),
    [
        ([text("A")], "A"),
        ([text(" B\n")], "B"),
        ([text("C")], "C"),
        ([thinking, text("A")], "A"),
        ([text("A is incorrect; B")], None),
        ([text("A.")], None),
        ([text("A"), text("B")], None),
        ([text(""), text("B")], "B"),
        ([text("Grade: C")], None),
        ([text("A\nA")], None),
        ([text("a")], None),
        ([text("ABC")], None),
        ([text(" ")], None),
        ([thinking], None),
        ([], None),
    ],
)
def test_browsecomp_requires_one_grade_letter(blocks, expected):
    client = Mock()
    client.messages.create.return_value.content = blocks
    question = {"example_id": "test", "problem": "What is one plus one?", "answer": "2"}

    result = grade_browsecomp(client, "test-model", question, "<result>2</result>")

    assert result == {
        "example_id": "test",
        "extracted_answer": "2",
        "grader_letter": expected,
        "accuracy": 1.0 if expected == "A" else 0.0,
    }
