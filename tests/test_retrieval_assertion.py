import runpy

import pytest


@pytest.fixture
def retrieval_assertion(project_root):
    script = (
        project_root / "capabilities/retrieval_augmented_generation/evaluation/eval_retrieval.py"
    )
    return runpy.run_path(str(script))["get_assert"]


@pytest.mark.parametrize(
    ("variables", "message"),
    [
        ({"correct_chunks": "["}, "was never closed"),
        ({}, "correct_chunks"),
    ],
)
def test_bad_ground_truth_returns_failed_grade(retrieval_assertion, variables, message):
    grade = retrieval_assertion(["document-a"], {"vars": variables})

    assert grade["pass"] is False
    assert grade["score"] == 0
    assert message in grade["reason"]
    assert all(component["pass"] is False for component in grade["componentResults"])
    assert {
        name: value
        for component in grade["componentResults"]
        for name, value in component["named_scores"].items()
    } == {"MRR": 0, "Precision": 0, "Recall": 0, "F1": 0}


def test_valid_ground_truth_still_scores_retrieval(retrieval_assertion):
    grade = retrieval_assertion(
        ["document-c", "document-a"],
        {"vars": {"correct_chunks": "['document-a', 'document-b']"}},
    )

    assert grade["pass"] is True
    assert grade["score"] == 0.5
