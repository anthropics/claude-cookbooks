from typing import Any

import nltk
import numpy as np
from nltk.tokenize import word_tokenize
from nltk.translate.bleu_score import SmoothingFunction, sentence_bleu

# NLTK 3.8.2+ moved the tables word_tokenize loads from "punkt" to "punkt_tab";
# with only "punkt" installed, word_tokenize raises LookupError on current NLTK.
# Download both so tokenization works on current and older versions.
nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)


def nltk_bleu_eval(output, ground_truth) -> float:
    """
    Calculate a BLEU score for a summary against a reference summary.

    Args:
        output (str): The generated summary to evaluate.
        ground_truth (str): The reference summary.

    Returns:
        float: The BLEU score in the range [0, 1].
    """
    # Tokenize the summaries
    output_tokens = word_tokenize(output.lower())
    ground_truth_tokens = word_tokenize(ground_truth.lower())

    try:
        # sentence_bleu expects a list of references, so we wrap the reference tokens in a list.
        # Without smoothing, BLEU collapses to 0 whenever any n-gram order has no overlap (the
        # geometric mean hits log(0)) -- common for short summaries that paraphrase the reference.
        # SmoothingFunction().method1 adds a small count to those orders so the score stays graded.
        bleu_score = sentence_bleu(
            [ground_truth_tokens],
            output_tokens,
            weights=(0.25, 0.25, 0.25, 0.25),
            smoothing_function=SmoothingFunction().method1,
        )

        # Ensure bleu_score is a float
        if isinstance(bleu_score, (int, float)):
            bleu_score_float = float(bleu_score)
        elif isinstance(bleu_score, (list, np.ndarray)):
            # If it's a list or array, take the mean
            bleu_score_float = float(np.mean(bleu_score))
        else:
            # If it's neither a number nor a list, default to 0
            print(f"Warning: Unexpected BLEU score type: {type(bleu_score)}. Defaulting to 0.")
            bleu_score_float = 0.0
    except Exception as e:
        print(f"Error calculating BLEU score: {e}. Defaulting to 0.")
        bleu_score_float = 0.0

    return bleu_score_float


def get_assert(output: str, context, threshold=0.3) -> bool | float | dict[str, Any]:
    ground_truth = context["vars"]["ground_truth"]
    score = nltk_bleu_eval(output, ground_truth)

    if score >= threshold:
        return {"pass": True, "score": score, "reason": "Average score is above threshold"}
    else:
        return {"pass": False, "score": score, "reason": "Average score is below threshold"}
