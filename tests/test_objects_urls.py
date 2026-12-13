"""P1-02.04 / P1-02.05 object keys and URL normalization."""

from __future__ import annotations

import pytest

from unilike.domain_errors import Conflict, InvalidArgument, ObjectUnresolved
from unilike.objects import ObjectService, normalize_http_url
from unilike.objects.service import github_canonical_key, github_full_name_alias


def test_github_rename_keeps_same_object(db_session) -> None:
    objects = ObjectService(db_session)
    first = objects.upsert_github_repository(
        repo_id=42,
        full_name="acme/old",
        html_url="https://github.com/acme/old",
    )
    renamed = objects.rename_github_repository(
        repo_id=42,
        new_full_name="acme/new",
        html_url="https://github.com/acme/new",
    )
    assert renamed.id == first.id
    assert renamed.canonical_key == github_canonical_key(42)
    assert objects.resolve_alias(github_full_name_alias("acme/new")).id == first.id
    with pytest.raises(ObjectUnresolved):
        objects.resolve_alias(github_full_name_alias("acme/old"))


def test_reused_full_name_does_not_inherit_history(db_session) -> None:
    objects = ObjectService(db_session)
    old = objects.upsert_github_repository(
        repo_id=1,
        full_name="acme/app",
        html_url="https://github.com/acme/app",
    )
    objects.rename_github_repository(
        repo_id=1,
        new_full_name="acme/app-v2",
        html_url="https://github.com/acme/app-v2",
    )
    # New repository id reuses the old name.
    neu = objects.upsert_github_repository(
        repo_id=99,
        full_name="acme/app",
        html_url="https://github.com/acme/app",
    )
    assert neu.id != old.id
    assert objects.resolve_alias(github_full_name_alias("acme/app")).id == neu.id


def test_url_normalization_rules() -> None:
    a = normalize_http_url("HTTPS://Example.COM:443/Path?x=1#frag")
    b = normalize_http_url("https://example.com/Path?x=1#frag")
    assert a.normalized == b.normalized
    assert a.host == "example.com"

    mixed = normalize_http_url("https://example.com/API")
    lower = normalize_http_url("https://example.com/api")
    assert mixed.normalized != lower.normalized

    with_port = normalize_http_url("https://example.com:8443/")
    assert ":8443" in with_port.normalized

    with pytest.raises(InvalidArgument):
        normalize_http_url("https://user:pass@example.com/")
    with pytest.raises(InvalidArgument):
        normalize_http_url("https://example.com/?access_token=secret")
    with pytest.raises(InvalidArgument):
        normalize_http_url("ftp://example.com/file")


def test_web_url_register_dedupes_normalized(db_session) -> None:
    objects = ObjectService(db_session)
    first = objects.register_web_url("https://Example.com/x")
    second = objects.register_web_url("https://example.com/x")
    assert first.id == second.id


def test_github_root_url_requires_import(db_session) -> None:
    objects = ObjectService(db_session)
    with pytest.raises(ObjectUnresolved):
        objects.register_web_url("https://github.com/acme/app")


def test_alias_conflict_refuses_merge(db_session) -> None:
    objects = ObjectService(db_session)
    objects.upsert_github_repository(
        repo_id=1, full_name="acme/one", html_url="https://github.com/acme/one"
    )
    objects.upsert_github_repository(
        repo_id=2, full_name="acme/two", html_url="https://github.com/acme/two"
    )
    with pytest.raises(Conflict):
        objects._open_alias(  # noqa: SLF001
            objects.resolve_alias(github_full_name_alias("acme/two")).id,
            github_full_name_alias("acme/one"),
            source="github",
            at=__import__("unilike.timeutil", fromlist=["utcnow"]).utcnow(),
        )
