"""Unit tests for batch publish and local dev server reuse in blog_publish.pipeline."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from blog_publish import pipeline


def _completed(args: tuple[str, ...], stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(list(args), returncode, stdout=stdout, stderr="")


def test_publish_many_batches_build_commit_push_actions_and_opens_blog_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "desk").mkdir()
    (tmp_path / "posts").mkdir()
    (tmp_path / "desk" / "2026-12-12-alpha.md").write_text("alpha body\n", encoding="utf-8")
    (tmp_path / "desk" / "2026-12-12-beta.md").write_text("beta body\n", encoding="utf-8")

    commands: list[tuple[str, ...]] = []
    opened_urls: list[str] = []

    def fake_cmd(self: pipeline.Run, step: str, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        if args[:3] == ("git", "rev-parse", "--abbrev-ref"):
            return _completed(args, stdout="main\n")
        if args[:2] == ("git", "rev-list"):
            return _completed(args, stdout="0\t0\n")
        if args[:3] == ("git", "diff", "--cached"):
            return _completed(args, returncode=1)
        if args[:2] == ("git", "rev-parse") and args[2] == "HEAD":
            return _completed(args, stdout="deadbeef\n")
        return _completed(args)

    def fake_check(_root: Path, manuscript: str) -> dict:
        return {"path": manuscript, "status": "ok", "problems": []}

    monkeypatch.setattr(pipeline.Run, "cmd", fake_cmd)
    monkeypatch.setattr(pipeline, "check_manuscript", fake_check)
    monkeypatch.setattr(pipeline, "wait_for_actions", lambda _run, _sha, poll_interval=5.0: "https://example.test/run/1")
    monkeypatch.setattr(pipeline, "http_status", lambda _url: 200)
    monkeypatch.setattr(
        pipeline,
        "fetch_text",
        lambda _url: "<rss>/blog/alpha/ /blog/beta/</rss>",
    )
    monkeypatch.setattr(pipeline.webbrowser, "open", lambda url: opened_urls.append(url))

    outcome = pipeline.publish_many(
        tmp_path,
        ["desk/2026-12-12-alpha.md", "desk/2026-12-12-beta.md"],
        on_event=lambda _event: None,
        confirm_update=lambda _posts: True,
        open_browser=True,
    )

    assert outcome.ok is True
    assert outcome.slugs == ("alpha", "beta")
    assert outcome.urls == (
        "https://tryfasting.github.io/blog/alpha/",
        "https://tryfasting.github.io/blog/beta/",
    )
    assert outcome.url == pipeline.SITE
    # Exactly one build, one commit (with body listing both slugs), and one push.
    build_calls = [c for c in commands if c == (pipeline.NPM, "run", "build")]
    commit_calls = [c for c in commands if c[:2] == ("git", "commit")]
    push_calls = [c for c in commands if c[:2] == ("git", "push")]
    assert len(build_calls) == 1
    assert len(commit_calls) == 1
    assert commit_calls[0][-1] == "post: 2 posts\n\n- add: alpha\n- add: beta"
    assert len(push_calls) == 1
    # Multi-post publish opens only the blog index page.
    assert opened_urls == [pipeline.SITE]


def test_publish_many_rolls_back_all_placed_posts_when_second_post_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "desk").mkdir()
    (tmp_path / "posts").mkdir()
    (tmp_path / "desk" / "2026-12-12-alpha.md").write_text("alpha body\n", encoding="utf-8")
    # Duplicate local image basenames trigger PlacementError on the second post.
    (tmp_path / "desk" / "2026-12-12-beta.md").write_text("![a](./one/x.png) ![b](./two/x.png)\n", encoding="utf-8")

    def fake_cmd(self: pipeline.Run, step: str, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        if args[:3] == ("git", "rev-parse", "--abbrev-ref"):
            return _completed(args, stdout="main\n")
        if args[:2] == ("git", "rev-list"):
            return _completed(args, stdout="0\t0\n")
        return _completed(args)

    monkeypatch.setattr(pipeline.Run, "cmd", fake_cmd)
    monkeypatch.setattr(pipeline, "check_manuscript", lambda _root, m: {"path": m, "status": "ok", "problems": []})

    outcome = pipeline.publish_many(
        tmp_path,
        ["desk/2026-12-12-alpha.md", "desk/2026-12-12-beta.md"],
        on_event=lambda _event: None,
        confirm_update=lambda _posts: True,
        open_browser=False,
    )

    assert outcome.ok is False
    assert outcome.failed_step == "place"
    assert not (tmp_path / "posts" / "2026-12-12-alpha.md").exists()
    assert not (tmp_path / "posts" / "2026-12-12-beta.md").exists()


def test_ensure_dev_server_reuses_running_server_when_desk_list_is_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(pipeline, "list_manuscripts", lambda _root: {"included": ["desk/2026-12-12-a.md"]})
    monkeypatch.setattr(pipeline, "http_status", lambda _url: 200)
    monkeypatch.setattr(
        pipeline.subprocess,
        "run",
        lambda args, **_kwargs: calls.append(list(args)) or _completed(tuple(args)),
    )

    state = pipeline.DevServerState(started_by_tool=True, included_snapshot=("desk/2026-12-12-a.md",))
    restarted = pipeline.ensure_dev_server(tmp_path, state, on_event=lambda _event: None)

    assert restarted is False
    assert calls == []


def test_ensure_dev_server_restarts_with_background_flag_when_new_manuscript_appears(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(
        pipeline,
        "list_manuscripts",
        lambda _root: {"included": ["desk/2026-12-12-a.md", "desk/2026-12-12-b.md"]},
    )
    monkeypatch.setattr(pipeline, "http_status", lambda _url: 200)
    monkeypatch.setattr(
        pipeline.subprocess,
        "run",
        lambda args, **_kwargs: calls.append(list(args)) or _completed(tuple(args)),
    )

    state = pipeline.DevServerState(started_by_tool=True, included_snapshot=("desk/2026-12-12-a.md",))
    restarted = pipeline.ensure_dev_server(tmp_path, state, on_event=lambda _event: None)

    assert restarted is True
    assert calls == [
        [pipeline.NPX, "astro", "dev", "stop"],
        [pipeline.NPX, "astro", "dev", "--host", "127.0.0.1", "--background"],
    ]
    assert state.included_snapshot == ("desk/2026-12-12-a.md", "desk/2026-12-12-b.md")
