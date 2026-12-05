"""Pure tests for the `opencode run --format json` parser."""

import json

from d_brain.services.opencode_parse import (
    classify_failure,
    extract_reply,
    strip_markers,
)


def _line(**event) -> str:
    return json.dumps(event)


def test_extract_reply_returns_last_assistant_message() -> None:
    stdout = "\n".join(
        [
            _line(type="step_start", sessionID="ses_1", part={"type": "step-start"}),
            _line(
                type="text",
                sessionID="ses_1",
                part={"type": "text", "messageID": "m1", "text": "vou criar o arquivo"},
            ),
            _line(
                type="tool_use",
                sessionID="ses_1",
                part={"type": "tool", "tool": "write"},
            ),
            _line(
                type="text",
                sessionID="ses_1",
                part={"type": "text", "messageID": "m2", "text": "criado"},
            ),
        ]
    )
    reply, session_id = extract_reply(stdout)
    assert reply == "criado"  # intermediate narration is dropped
    assert session_id == "ses_1"


def test_extract_reply_joins_multiple_text_parts_of_same_message() -> None:
    stdout = "\n".join(
        [
            _line(
                type="text",
                part={"type": "text", "messageID": "m1", "text": "linha 1"},
            ),
            _line(
                type="text",
                part={"type": "text", "messageID": "m1", "text": "linha 2"},
            ),
        ]
    )
    reply, _ = extract_reply(stdout)
    assert reply == "linha 1\nlinha 2"


def test_extract_reply_ignores_malformed_and_non_json_lines() -> None:
    stdout = "\n".join(
        [
            "opencode banner",
            "{not json",
            "",
            _line(type="text", part={"type": "text", "messageID": "m", "text": "ok"}),
        ]
    )
    reply, session_id = extract_reply(stdout)
    assert reply == "ok"
    assert session_id is None


def test_extract_reply_empty_when_no_text() -> None:
    stdout = _line(type="step_start", sessionID="ses_2", part={"type": "step-start"})
    assert extract_reply(stdout) == ("", "ses_2")


def test_strip_markers_removes_marker_lines_only() -> None:
    text = "antes\n<<<R:abc123>>>\nresposta\n<<<E:abc123>>>\ndepois"
    assert strip_markers(text) == "antes\nresposta\ndepois"
    # A marker inline in a sentence is content, not a control line.
    assert "x <<<R:abc>>> y" in strip_markers("x <<<R:abc>>> y")


def test_classify_failure_logged_out() -> None:
    status, detail = classify_failure("Error: 401 Unauthorized", "")
    assert status == "logged_out"
    assert "401" in detail


def test_classify_failure_rate_limited() -> None:
    status, _ = classify_failure("", '{"error":"rate limit exceeded"}')
    assert status == "rate_limited"


def test_classify_failure_defaults_to_error() -> None:
    status, detail = classify_failure("segmentation fault", "")
    assert status == "error"
    assert "segmentation" in detail
