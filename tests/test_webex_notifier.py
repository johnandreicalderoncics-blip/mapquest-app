"""Tests for Jenkins-to-Webex status notifications (no network access)."""

from unittest import mock
import json
from urllib.error import HTTPError

import pytest

from scripts import notify_webex


@pytest.fixture()
def ci_environment():
    return {
        "WEBEX_BOT_TOKEN": "test-token",
        "WEBEX_ROOM_ID": "test-room",
        "CI_STATUS": "SUCCESS",
        "CI_REPOSITORY": "owner/repository",
        "CI_BRANCH": "main",
        "CI_COMMIT": "0123456789abcdef",
        "CI_BUILD_NUMBER": "17",
        "CI_BUILD_URL": "https://jenkins.example.test/job/demo/17/",
    }


def test_message_contains_build_identity_and_short_commit():
    message = notify_webex.format_status_message(
        "success",
        "owner/repository",
        "main",
        "0123456789abcdef",
        "17",
        "https://jenkins.example.test/job/demo/17/",
    )

    assert "CI build: SUCCESS" in message
    assert "Commit: 0123456789ab" in message
    assert "Build: #17" in message
    assert "https://jenkins.example.test/job/demo/17/" in message


def test_unsupported_status_is_rejected():
    with pytest.raises(ValueError, match="Unsupported CI status"):
        notify_webex.format_status_message(
            "MAYBE", "owner/repository", "main", "abc", "17", "https://jenkins/"
        )


@mock.patch("scripts.notify_webex.request.urlopen")
def test_send_status_posts_to_webex_messages_api(urlopen, ci_environment):
    response = mock.MagicMock()
    urlopen.return_value.__enter__.return_value = response

    assert notify_webex.main(ci_environment) == 0

    urlopen.assert_called_once()
    webex_request = urlopen.call_args.args[0]
    assert webex_request.full_url == notify_webex.WEBEX_MESSAGES_URL
    assert webex_request.get_header("Authorization") == "Bearer test-token"
    payload = json.loads(webex_request.data.decode("utf-8"))
    assert payload["roomId"] == "test-room"
    assert "CI build: SUCCESS" in payload["text"]
    assert urlopen.call_args.kwargs["timeout"] == 10


@mock.patch("scripts.notify_webex.request.urlopen")
def test_missing_credentials_fail_without_request(urlopen, ci_environment,
                                                  capsys):
    ci_environment.pop("WEBEX_ROOM_ID")

    assert notify_webex.main(ci_environment) == 2

    assert "WEBEX_ROOM_ID" in capsys.readouterr().err
    urlopen.assert_not_called()


@mock.patch("scripts.notify_webex.request.urlopen")
def test_webex_http_error_is_reported(urlopen, ci_environment, capsys):
    urlopen.side_effect = HTTPError(
        notify_webex.WEBEX_MESSAGES_URL, 403, "Forbidden", None, None
    )

    assert notify_webex.main(ci_environment) == 1

    assert "Webex status notification failed: HTTP Error 403: Forbidden" in (
        capsys.readouterr().err
    )
