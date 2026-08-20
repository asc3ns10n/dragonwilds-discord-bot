from dragonwilds_bot.authorization import AuthorizationContext, is_authorized


def context(**overrides: object) -> AuthorizationContext:
    values: dict[str, object] = {
        "expected_guild_id": 1,
        "expected_channel_id": 2,
        "allowed_role_ids": frozenset({3}),
        "actual_guild_id": 1,
        "actual_channel_id": 2,
        "member_role_ids": frozenset({3}),
        "is_administrator": False,
    }
    values.update(overrides)
    return AuthorizationContext(**values)  # type: ignore[arg-type]


def test_allows_configured_role() -> None:
    assert is_authorized(context())


def test_allows_administrator_without_configured_role() -> None:
    assert is_authorized(context(member_role_ids=frozenset(), is_administrator=True))


def test_denies_other_guild() -> None:
    assert not is_authorized(context(actual_guild_id=99, is_administrator=True))


def test_denies_other_channel() -> None:
    assert not is_authorized(context(actual_channel_id=99, is_administrator=True))


def test_empty_role_list_means_admin_only() -> None:
    assert not is_authorized(context(allowed_role_ids=frozenset(), member_role_ids=frozenset({3})))
