"""Regression tests for inference failures in the contextual retrieval Lambda."""

import json
import logging
import runpy
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError

LAMBDA_DIR = (
    Path(__file__).resolve().parents[1]
    / "capabilities/contextual-embeddings/contextual-rag-lambda-function"
)
EVENT = {"bucketName": "sample", "inputFiles": [{"contentBatches": [{"key": "batch.json"}]}]}


def throttling_error():
    return ClientError(
        {"Error": {"Code": "ThrottlingException", "Message": "rate exceeded"}},
        "InvokeModelWithResponseStream",
    )


def stream_event(chunk):
    return {"chunk": {"bytes": json.dumps(chunk).encode()}}


def delta_event(text):
    return stream_event({"type": "content_block_delta", "delta": {"text": text}})


def failing_stream():
    yield delta_event("partial context")
    raise throttling_error()


def run_handler(runtime, s3):
    """Run the real handler and inference adapter against mocked AWS clients."""
    sys.modules.pop("inference_adapter", None)
    with (
        patch("boto3.client", return_value=runtime),
        patch.dict("sys.modules", s3_adapter=Mock(S3Adapter=Mock(return_value=s3))),
        patch.object(sys, "path", [str(LAMBDA_DIR), *sys.path]),
    ):
        handler = runpy.run_path(str(LAMBDA_DIR / "lambda_function.py"))["lambda_handler"]
        try:
            return handler(EVENT, None)
        finally:
            sys.modules.pop("inference_adapter", None)


@pytest.fixture
def s3(caplog):
    caplog.set_level(logging.DEBUG)  # Restore the Lambda's root logger level after the test.
    s3 = Mock()
    s3.read_from_s3.return_value = {"fileContents": [{"contentBody": "sample"}]}
    s3.write_output_to_s3.return_value = True
    return s3


def test_inference_error_fails_the_invocation_without_uploading(s3):
    runtime = Mock()
    runtime.invoke_model_with_response_stream.side_effect = throttling_error()

    with pytest.raises(ClientError, match="ThrottlingException"):
        run_handler(runtime, s3)

    s3.write_output_to_s3.assert_not_called()


def test_error_in_the_middle_of_the_stream_fails_the_invocation(s3):
    runtime = Mock()
    runtime.invoke_model_with_response_stream.return_value = {"body": failing_stream()}

    with pytest.raises(ClientError, match="ThrottlingException"):
        run_handler(runtime, s3)

    s3.write_output_to_s3.assert_not_called()


def test_successful_stream_still_uploads_the_contextualized_chunk(s3):
    runtime = Mock()
    runtime.invoke_model_with_response_stream.return_value = {
        "body": iter(
            [
                delta_event("context"),
                stream_event({"type": "message_delta", "delta": {"stop_reason": "end_turn"}}),
            ]
        )
    }

    result = run_handler(runtime, s3)

    uploaded = s3.write_output_to_s3.call_args.args[2]
    assert uploaded["fileContents"][0]["contentBody"] == "context\n\nsample"
    assert result["outputFiles"][0]["contentBatches"] == [{"key": "Output/batch.json"}]
