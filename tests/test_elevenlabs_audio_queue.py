"""The streaming example must play a complete reply, even below its initial prebuffer."""

import runpy
import sys
import threading
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

EXAMPLE = (
    Path(__file__).resolve().parents[1]
    / "third_party/ElevenLabs/stream_voice_assistant_websocket.py"
)


@pytest.fixture
def playback(monkeypatch):
    # The standalone example initializes its API clients at import. No API access,
    # optional audio packages, or sound device are needed to exercise its real callback.
    for name in (
        "anthropic",
        "elevenlabs",
        "sounddevice",
        "websocket",
        "dotenv",
        "pydub",
        "scipy.io",
    ):
        monkeypatch.setitem(sys.modules, name, MagicMock())
    monkeypatch.setenv("ELEVENLABS_API_KEY", "unused")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "unused")
    queue = runpy.run_path(str(EXAMPLE))["AudioQueue"]()
    return (
        queue,
        sys.modules["pydub"].AudioSegment.from_mp3,
        sys.modules["sounddevice"].OutputStream,
    )


@pytest.mark.parametrize("chunk_frames", [(), (128,), (1024,), (2048,), (1900, 160), (2048, 64)])
def test_drain_at_end_of_reply(playback, chunk_frames):
    queue, decode, output = playback
    started = threading.Event()
    output.return_value.start.side_effect = started.set
    unread_at_stop = []
    output.return_value.stop.side_effect = lambda: unread_at_stop.append(
        len(queue.buffer) - queue.read_position
    )
    sample_count = sum(chunk_frames)
    source = np.arange(1, sample_count + 1, dtype=np.int16)
    offset = 0
    for n in chunk_frames:
        decode.return_value.channels = 1
        decode.return_value.frame_rate = 44100
        decode.return_value.get_array_of_samples.return_value = source[offset : offset + n]
        queue.add(b"mock MP3 chunk")
        offset += n
        assert started.is_set() == (offset * 4 >= queue.PRE_BUFFER_SIZE)

    # A bounded waiter turns a missing playback callback into a test failure, not a hang.
    waiter = threading.Thread(target=queue.wait_until_done, daemon=True)
    waiter.start()
    if sample_count:
        assert started.wait(timeout=2), "the short reply never started playback"
        callback = output.call_args.kwargs["callback"]
        blocks = []
        for _ in range(0, sample_count, 256):
            block = np.full((256, 1), np.nan, dtype=np.float32)
            callback(block, len(block), None, None)
            blocks.append(block[:, 0])
        played = np.concatenate(blocks)
        np.testing.assert_array_equal(played[:sample_count], source.astype(np.float32) / 32768)
        np.testing.assert_array_equal(played[sample_count:], 0)

    waiter.join(timeout=2)
    assert not waiter.is_alive(), "playback did not finish"
    if sample_count:
        output.assert_called_once()
        assert unread_at_stop == [0]
        output.return_value.close.assert_called_once_with()
    else:
        output.assert_not_called()
