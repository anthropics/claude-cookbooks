"""Keep agentic-search grading independent of XML formatting."""

from unittest.mock import Mock

import anthropic
import pytest

from evals.agentic_search.utils.agentic_search import SAMPLE_QUESTIONS, grade_response


def grade(answer, xml):
    client = Mock()
    client.messages.create.return_value.content = [anthropic.types.TextBlock(type="text", text=xml)]
    return grade_response(client, "test-grader", SAMPLE_QUESTIONS[1], answer)


@pytest.mark.parametrize(
    "uk",
    [
        '<item answer="United Kingdom" correct="{correct}"/>',
        '<item answer="United Kingdom" correct ="{correct}"/>',
        "<item correct='{correct}' answer='United Kingdom'/>",
    ],
)
def test_equivalent_grades_keep_the_same_ranking(uk):
    # A single extra space in both verdicts used to reverse these two scores.
    template = """<evaluation>
        <explanation>Three expected countries.</explanation>
        <correctness_details>
            <item answer="China" correct="{found}"/>
            {uk}
            <item answer="Germany" correct="{germany}"/>
        </correctness_details>
        <excessive_answers>{extra}</excessive_answers>
    </evaluation>"""
    first = template.format(
        found="true", uk=uk.format(correct="true"), germany="false", extra="<item>France</item>"
    )
    second = template.format(found="false", uk=uk.format(correct="false"), germany="true", extra="")

    a = grade("China, United Kingdom, France", first)
    b = grade("Germany", second)

    assert (a["precision"], a["recall"], a["f1"]) == pytest.approx((2 / 3, 2 / 3, 2 / 3))
    assert (b["precision"], b["recall"], b["f1"]) == pytest.approx((1, 1 / 3, 1 / 2))


@pytest.mark.parametrize(
    "item", ['<item answer="Germany"/>', '<item answer="Germany" correct="?"/>']
)
def test_incomplete_grades_do_not_award_full_credit(item):
    xml = f"""<evaluation>
        <correctness_details>
            <item answer="China" correct="true"/>
            <item answer="United Kingdom" correct="true"/>
            {item}
        </correctness_details>
        <excessive_answers/>
    </evaluation>"""
    with pytest.raises(ValueError, match="grader"):
        grade("China, United Kingdom", xml)


def test_wrapped_grades_count_only_item_elements():
    xml = """```xml
    <evaluation >
        <explanation>Partial &amp; uneven.</explanation>
        <correctness_details>
            <item answer="China" correct="true"/>
            <item answer="United Kingdom" correct="false"/>
            <item answer="Germany" correct="false"/>
            <!-- <item answer="ignored" correct="false"/> -->
        </correctness_details>
        <excessive_answers><item> </item></excessive_answers>
    </evaluation >
    ```"""
    assert grade("China", xml)["f1"] == pytest.approx(0.5)


@pytest.mark.parametrize(
    "xml",
    [
        "<evaluation><correctness_details>",
        "<evaluation><correctness_details></evaluation>",
        "<evaluation><correctness_details/><excessive_answers/></evaluation>",
        '<evaluation><correctness_details><item correct="true"/></correctness_details>'
        "<excessive_answers/></evaluation>",
        '<evaluation><correctness_details><item answer="China" correct="true"/></correctness_details>'
        "<excessive_answers/><excessive_answers><item>France</item></excessive_answers></evaluation>",
        '<evaluation><correctness_details><item answer="China" correct="true"/></correctness_details>'
        '<excessive_answers><item answer="France"/></excessive_answers></evaluation>',
        '<evaluation><correctness_details><item answer="China" correct="true"/></correctness_details>'
        "<excessive_answers>France</excessive_answers></evaluation>",
    ],
)
def test_unusable_grader_output_is_not_a_score(xml):
    with pytest.raises(ValueError, match="grader"):
        grade("China", xml)


def test_one_grade_can_span_text_blocks():
    client = Mock()
    client.messages.create.return_value.content = [
        anthropic.types.TextBlock(type="text", text="<evaluation><correctness_details>"),
        anthropic.types.TextBlock(
            type="text",
            text='<item answer="Jamie Dimon" correct="true"/>'
            "</correctness_details><excessive_answers/></evaluation>",
        ),
    ]
    result = grade_response(client, "test-grader", SAMPLE_QUESTIONS[0], "Jamie Dimon")
    assert result["f1"] == 1
