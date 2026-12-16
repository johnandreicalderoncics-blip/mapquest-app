"""Post a Jenkins build result to a configured Webex space."""

from __future__ import annotations

import os
import json
import sys
from collections.abc import Mapping
from urllib import error, request

WEBEX_MESSAGES_URL = "https://webexapis.com/v1/messages"
ALLOWED_STATUSES = {"SUCCESS", "FAILURE", "UNSTABLE", "ABORTED"}


def format_status_message(
    status: str,
    repository: str,
    branch: str,
    commit: str,
    build_number: str,
    build_url: str,
) -> str:
    """Create a concise, plain-text Webex status message."""
    normalized_status = status.strip().upper()
    if normalized_status not in ALLOWED_STATUSES:
        raise ValueError(f"Unsupported CI status: {status!r}")

    fields = {
        "repository": repository,
        "branch": branch,
        "commit": commit,
        "build number": build_number,
        "build URL": build_url,
    }
    missing = [name for name, value in fields.items() if not value.strip()]
    if missing:
        raise ValueError("Missing build metadata: " + ", ".join(missing))

    return (
        f"CI build: {normalized_status}\n"
        f"Repository: {repository}\n"
        f"Branch: {branch}\n"
        f"Commit: {commit[:12]}\n"
        f"Build: #{build_number}\n"
        f"Details: {build_url}"
    )


def send_status(
    token: str,
    room_id: str,
    status: str,
    repository: str,
    branch: str,
    commit: str,
    build_number: str,
    build_url: str,
) -> None:
    """Send a build status to Webex; raise on network or HTTP errors."""
    if not token.strip() or not room_id.strip():
        raise ValueError("A Webex bot token and room ID are required.")

    message = format_status_message(
        status, repository, branch, commit, build_number, build_url
    )
    payload = json.dumps({"roomId": room_id, "text": message}).encode("utf-8")
    webex_request = request.Request(
        WEBEX_MESSAGES_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with request.urlopen(webex_request, timeout=10):
        pass


def main(env: Mapping[str, str] | None = None) -> int:
    """Read Jenkins/Webex settings from the environment and send status."""
    values = os.environ if env is None else env
    required = (
        "WEBEX_BOT_TOKEN",
        "WEBEX_ROOM_ID",
        "CI_STATUS",
        "CI_REPOSITORY",
        "CI_BRANCH",
        "CI_COMMIT",
        "CI_BUILD_NUMBER",
        "CI_BUILD_URL",
    )
    missing = [name for name in required if not values.get(name, "").strip()]
    if missing:
        print(
            "Missing required environment variables: " + ", ".join(missing),
            file=sys.stderr,
        )
        return 2

    try:
        send_status(
            token=values["WEBEX_BOT_TOKEN"],
            room_id=values["WEBEX_ROOM_ID"],
            status=values["CI_STATUS"],
            repository=values["CI_REPOSITORY"],
            branch=values["CI_BRANCH"],
            commit=values["CI_COMMIT"],
            build_number=values["CI_BUILD_NUMBER"],
            build_url=values["CI_BUILD_URL"],
        )
    except (error.URLError, TimeoutError, ValueError) as exception:
        print(f"Webex status notification failed: {exception}", file=sys.stderr)
        return 1

    print("Webex build status delivered.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
