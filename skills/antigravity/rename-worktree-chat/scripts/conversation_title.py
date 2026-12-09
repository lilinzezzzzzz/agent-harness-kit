#!/usr/bin/env python3
"""Inspect Git worktree context and read/update Antigravity conversation titles."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


SERVICE_PREFIX = "/product.v1.ConversationService"
DEFAULT_TIMEOUT_SECONDS = 15


class ConversationTitleError(RuntimeError):
    """Structured CLI error reported cleanly on stderr."""


def _run_git(cwd: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ConversationTitleError("git is not installed or not in PATH.") from exc


def _decode(raw: bytes) -> str:
    return raw.decode("utf-8", errors="surrogateescape").strip()


def parse_worktree_porcelain_z(payload: bytes) -> list[dict[str, Any]]:
    """Parse `git worktree list --porcelain -z` output."""
    records: list[dict[str, Any]] = []
    current: dict[str, Any] = {}

    for raw_field in payload.split(b"\x00"):
        if raw_field == b"":
            if current:
                records.append(current)
                current = {}
            continue

        field = raw_field.decode("utf-8", errors="surrogateescape")
        if " " in field:
            key, value = field.split(" ", 1)
            current[key] = value
        else:
            current[field] = True

    if current:
        records.append(current)

    return records


def _canonical_path(path_str: str) -> str:
    return os.path.realpath(path_str)


def inspect_workspace(cwd: Path) -> dict[str, Any]:
    """Inspect current directory's Git worktree classification and branch tag."""
    resolved_cwd = Path(os.path.realpath(cwd))
    base: dict[str, Any] = {
        "cwd": str(resolved_cwd),
        "conversation_id": os.environ.get("ANTIGRAVITY_CONVERSATION_ID") or None,
        "project_id": os.environ.get("ANTIGRAVITY_PROJECT_ID") or None,
        "is_git_repo": False,
        "worktree_root": None,
        "worktree_type": "not_git",
        "branch": None,
        "short_head": None,
        "is_detached": False,
        "has_commits": False,
        "tag": None,
        "tag_reason": None,
        "suggested_fallback_tag": None,
    }

    inside_res = _run_git(resolved_cwd, "rev-parse", "--is-inside-work-tree")
    bare_res = _run_git(resolved_cwd, "rev-parse", "--is-bare-repository")

    inside_err = _decode(inside_res.stderr)
    bare_err = _decode(bare_res.stderr)
    if inside_res.returncode != 0 and bare_res.returncode != 0:
        if "not a git repository" in inside_err.lower() or "not a git repository" in bare_err.lower():
            base["tag_reason"] = "not_a_git_repository"
            base["suggested_fallback_tag"] = resolved_cwd.name or None
            return base
        raise ConversationTitleError(
            f"Failed to inspect Git repository at {resolved_cwd}: {inside_err or bare_err}"
        )

    base["is_git_repo"] = True
    is_bare = bare_res.returncode == 0 and _decode(bare_res.stdout) == "true"
    is_inside = inside_res.returncode == 0 and _decode(inside_res.stdout) == "true"

    if is_bare:
        base["worktree_type"] = "bare"
        base["tag_reason"] = "bare_repository"
        return base

    if not is_inside:
        base["worktree_type"] = "git_dir_not_worktree"
        base["tag_reason"] = "inside_git_dir_without_worktree"
        return base

    toplevel_res = _run_git(resolved_cwd, "rev-parse", "--show-toplevel")
    if toplevel_res.returncode != 0:
        raise ConversationTitleError(
            f"Failed to determine Git worktree root: {_decode(toplevel_res.stderr)}"
        )
    worktree_root = _canonical_path(_decode(toplevel_res.stdout))
    base["worktree_root"] = worktree_root

    sym_res = _run_git(resolved_cwd, "symbolic-ref", "--quiet", "--short", "HEAD")
    head_res = _run_git(resolved_cwd, "rev-parse", "--verify", "--short", "HEAD")

    branch = _decode(sym_res.stdout) if sym_res.returncode == 0 else None
    short_head = _decode(head_res.stdout) if head_res.returncode == 0 else None
    has_commits = head_res.returncode == 0 and bool(short_head)
    is_detached = branch is None and has_commits

    base["branch"] = branch or None
    base["short_head"] = short_head or None
    base["has_commits"] = has_commits
    base["is_detached"] = is_detached

    wt_res = _run_git(resolved_cwd, "worktree", "list", "--porcelain", "-z")
    if wt_res.returncode != 0:
        base["worktree_type"] = "unconfirmed"
        base["tag_reason"] = f"worktree_list_failed: {_decode(wt_res.stderr)}"
        return base

    records = parse_worktree_porcelain_z(wt_res.stdout)
    matches = [
        index
        for index, record in enumerate(records)
        if "worktree" in record and _canonical_path(record["worktree"]) == worktree_root
    ]
    if len(matches) != 1:
        base["worktree_type"] = "unconfirmed"
        base["tag_reason"] = "worktree_match_not_unique"
        return base

    matched_index = matches[0]
    first_is_primary = bool(records) and not records[0].get("bare", False)
    if matched_index == 0 and first_is_primary:
        base["worktree_type"] = "primary"
        base["tag"] = "primary"
        return base

    base["worktree_type"] = "linked"
    if branch:
        base["tag"] = branch
        return base

    if is_detached and short_head:
        base["tag_reason"] = "detached_head"
        base["suggested_fallback_tag"] = f"detached-{short_head}"
        return base

    base["tag_reason"] = "branch_unconfirmed"
    base["suggested_fallback_tag"] = Path(worktree_root).name or None
    return base


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConversationTitleError(f"Required environment variable is not set: {name}")
    return value


def call_conversation_service(method: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Call a Connect HTTP+JSON method on Antigravity ConversationService."""
    address = _require_env("ANTIGRAVITY_LS_ADDRESS")
    csrf_token = _require_env("ANTIGRAVITY_CSRF_TOKEN")
    url = f"http://{address}{SERVICE_PREFIX}/{method}"
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    request = urllib.request.Request(
        url=url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf_token,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT_SECONDS) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        if exc.code == 403 and "not allowed for http" in detail.lower():
            raise ConversationTitleError(
                f"ConversationService blocked by terminal sandbox (HTTP 403: {detail}). "
                "Re-run this command outside the sandbox."
            ) from exc
        raise ConversationTitleError(
            f"ConversationService/{method} failed with HTTP {exc.code}: {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise ConversationTitleError(
            f"Could not reach ConversationService/{method} at {address}: {exc.reason}"
        ) from exc

    try:
        parsed = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as exc:
        raise ConversationTitleError(
            f"Invalid JSON returned by ConversationService/{method}: {exc}"
        ) from exc

    if not isinstance(parsed, dict):
        raise ConversationTitleError(
            f"Unexpected response shape from ConversationService/{method}."
        )
    return parsed


def _summarize_conversation(conversation: dict[str, Any]) -> dict[str, Any]:
    metadata = conversation.get("metadata") or {}
    annotations = conversation.get("annotations") or {}
    state = conversation.get("state") or {}
    return {
        "conversation_id": conversation.get("id"),
        "title": annotations.get("title") or "",
        "summary": state.get("summary") or "",
        "run_state": state.get("runState") or "",
        "update_time": state.get("updateTime") or "",
        "project_id": metadata.get("projectId") or "",
        "parent_conversation_id": metadata.get("parentConversationId") or "",
        "root_conversation_id": metadata.get("rootConversationId") or "",
        "tags": annotations.get("tags") or [],
        "archived": bool(annotations.get("archived", False)),
    }


def _resolve_target_conversation(
    conversation_id: str | None,
    use_root: bool,
) -> tuple[dict[str, Any], str | None]:
    initial_id = (conversation_id or "").strip() or _require_env("ANTIGRAVITY_CONVERSATION_ID")
    conversation = call_conversation_service(
        "GetConversation",
        {"conversationId": initial_id},
    )
    if not use_root:
        return conversation, None

    root_id = ((conversation.get("metadata") or {}).get("rootConversationId") or "").strip()
    if not root_id or root_id == initial_id:
        return conversation, None

    root_conversation = call_conversation_service(
        "GetConversation",
        {"conversationId": root_id},
    )
    return root_conversation, initial_id


def cmd_inspect(args: argparse.Namespace) -> dict[str, Any]:
    target_cwd = Path(args.cwd) if args.cwd else Path.cwd()
    return inspect_workspace(target_cwd)


def cmd_get(args: argparse.Namespace) -> dict[str, Any]:
    conversation, resolved_from_child = _resolve_target_conversation(
        args.conversation_id,
        use_root=args.root,
    )
    result = _summarize_conversation(conversation)
    if resolved_from_child:
        result["resolved_from_child"] = resolved_from_child
    return result


def cmd_set(args: argparse.Namespace) -> dict[str, Any]:
    new_title = args.title.strip()
    if not new_title:
        raise ConversationTitleError("Title cannot be empty.")

    current, resolved_from_child = _resolve_target_conversation(
        args.conversation_id,
        use_root=args.root,
    )
    target_id = (current.get("id") or "").strip()
    if not target_id:
        raise ConversationTitleError("GetConversation response did not include an id.")

    previous_title = ((current.get("annotations") or {}).get("title") or "")
    if previous_title == new_title:
        result: dict[str, Any] = {
            "conversation_id": target_id,
            "previous_title": previous_title,
            "title": previous_title,
            "changed": False,
            "verified": True,
        }
        if resolved_from_child:
            result["resolved_from_child"] = resolved_from_child
        return result

    updated = call_conversation_service(
        "UpdateConversation",
        {
            "conversationId": target_id,
            "annotations": {"title": new_title},
        },
    )
    updated_title = ((updated.get("annotations") or {}).get("title") or "")
    if updated_title != new_title:
        refetched = call_conversation_service(
            "GetConversation",
            {"conversationId": target_id},
        )
        updated_title = ((refetched.get("annotations") or {}).get("title") or "")

    verified = updated_title == new_title
    result = {
        "conversation_id": target_id,
        "previous_title": previous_title,
        "title": updated_title,
        "expected_title": new_title,
        "changed": True,
        "verified": verified,
    }
    if resolved_from_child:
        result["resolved_from_child"] = resolved_from_child
    if not verified:
        raise ConversationTitleError(
            f"Title verification failed for {target_id}: expected {new_title!r}, got {updated_title!r}."
        )
    return result


def cmd_list(args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "pageSize": args.page_size,
        "includeArchived": args.include_archived,
    }
    project_id = args.project_id
    if args.current_project and not project_id:
        project_id = _require_env("ANTIGRAVITY_PROJECT_ID")
    if project_id:
        payload["projectId"] = project_id

    response = call_conversation_service("ListConversations", payload)
    conversations = response.get("conversations") or []
    return {
        "conversations": [_summarize_conversation(item) for item in conversations],
        "next_page_token": response.get("nextPageToken") or "",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect Git worktree tag and read/update Antigravity conversation titles."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser(
        "inspect",
        help="Inspect local Git worktree type and compute the workspace tag.",
    )
    inspect_parser.add_argument(
        "--cwd",
        help="Directory to inspect (defaults to current working directory).",
    )
    inspect_parser.set_defaults(func=cmd_inspect)

    get_parser = subparsers.add_parser(
        "get",
        help="Read target Antigravity conversation metadata and title.",
    )
    get_parser.add_argument(
        "--conversation-id",
        help="Target conversation ID (defaults to ANTIGRAVITY_CONVERSATION_ID).",
    )
    get_parser.add_argument(
        "--root",
        action="store_true",
        help="Resolve to metadata.rootConversationId when called from a child conversation.",
    )
    get_parser.set_defaults(func=cmd_get)

    set_parser = subparsers.add_parser(
        "set",
        help="Update target Antigravity conversation title and verify the result.",
    )
    set_parser.add_argument(
        "--title",
        required=True,
        help="Final conversation title to apply.",
    )
    set_parser.add_argument(
        "--conversation-id",
        help="Target conversation ID (defaults to ANTIGRAVITY_CONVERSATION_ID).",
    )
    set_parser.add_argument(
        "--root",
        action="store_true",
        help="Resolve to metadata.rootConversationId when called from a child conversation.",
    )
    set_parser.set_defaults(func=cmd_set)

    list_parser = subparsers.add_parser(
        "list",
        help="List local Antigravity conversations.",
    )
    list_parser.add_argument(
        "--page-size",
        type=int,
        default=20,
        help="Maximum conversations to return (1-100, default 20).",
    )
    list_parser.add_argument(
        "--project-id",
        help="Filter by explicit projectId.",
    )
    list_parser.add_argument(
        "--current-project",
        action="store_true",
        help="Filter by ANTIGRAVITY_PROJECT_ID.",
    )
    list_parser.add_argument(
        "--include-archived",
        action="store_true",
        help="Include archived conversations.",
    )
    list_parser.set_defaults(func=cmd_list)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
    except ConversationTitleError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
