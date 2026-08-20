from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AuthorizationContext:
    expected_guild_id: int
    expected_channel_id: int
    allowed_role_ids: frozenset[int]
    actual_guild_id: int | None
    actual_channel_id: int
    member_role_ids: frozenset[int]
    is_administrator: bool


def is_authorized(context: AuthorizationContext) -> bool:
    if context.actual_guild_id != context.expected_guild_id:
        return False
    if context.actual_channel_id != context.expected_channel_id:
        return False
    return context.is_administrator or bool(
        context.allowed_role_ids.intersection(context.member_role_ids)
    )
