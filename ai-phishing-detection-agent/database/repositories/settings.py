
"""Repository operations for application settings."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import AppSetting


def _validate_key(key):
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Setting key must be a non-empty string")

    key = key.strip()

    if len(key) > 100:
        raise ValueError("Setting key must not exceed 100 characters")

    return key


def _validate_value(value):
    if not isinstance(value, str):
        raise ValueError("Setting value must be a string")

    return value


def _validate_pagination(limit, offset):
    if limit is not None:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit <= 0
        ):
            raise ValueError("limit must be a positive integer")

    if (
        isinstance(offset, bool)
        or not isinstance(offset, int)
        or offset < 0
    ):
        raise ValueError("offset must be a non-negative integer")


def get_setting(session: Session, key: str, default=None):
    """Retrieve a setting value, returning default when missing."""

    key = _validate_key(key)

    statement = select(AppSetting).where(
        AppSetting.setting_key == key
    )

    setting = session.scalar(statement)

    return setting.setting_value if setting else default


def get_setting_record(session: Session, key: str):
    """Retrieve a complete setting record."""

    key = _validate_key(key)

    statement = select(AppSetting).where(
        AppSetting.setting_key == key
    )

    return session.scalar(statement)


def set_setting(session: Session, key: str, value: str):
    """Create or update a setting."""

    key = _validate_key(key)
    value = _validate_value(value)

    statement = select(AppSetting).where(
        AppSetting.setting_key == key
    )

    setting = session.scalar(statement)

    try:
        if setting:
            setting.setting_value = value
        else:
            setting = AppSetting(
                setting_key=key,
                setting_value=value,
            )
            session.add(setting)

        session.commit()
        session.refresh(setting)
        return setting

    except Exception:
        session.rollback()
        raise


def get_all_settings(
    session: Session,
    limit: int | None = None,
    offset: int = 0,
):
    """Retrieve all settings with optional pagination."""

    _validate_pagination(limit, offset)

    statement = select(AppSetting).order_by(
        AppSetting.setting_key.asc()
    )

    if limit is not None:
        statement = statement.limit(limit)

    if offset:
        statement = statement.offset(offset)

    return list(session.scalars(statement).all())


def search_settings(
    session: Session,
    query: str,
    limit: int | None = None,
    offset: int = 0,
):
    """Search setting keys and values."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")

    _validate_pagination(limit, offset)

    pattern = f"%{query.strip()}%"

    statement = (
        select(AppSetting)
        .where(
            AppSetting.setting_key.ilike(pattern)
            | AppSetting.setting_value.ilike(pattern)
        )
        .order_by(AppSetting.setting_key.asc())
    )

    if limit is not None:
        statement = statement.limit(limit)

    if offset:
        statement = statement.offset(offset)

    return list(session.scalars(statement).all())


def count_settings(session: Session):
    """Return the total number of settings."""

    statement = select(func.count(AppSetting.id))

    return session.scalar(statement) or 0


def delete_setting(session: Session, key: str):
    """Delete a setting by key."""

    key = _validate_key(key)

    statement = select(AppSetting).where(
        AppSetting.setting_key == key
    )

    setting = session.scalar(statement)

    if setting is None:
        return False

    try:
        session.delete(setting)
        session.commit()
        return True

    except Exception:
        session.rollback()
        raise


def delete_all_settings(session: Session):
    """Delete all application settings."""

    try:
        result = session.execute(
            select(AppSetting)
        ).scalars().all()

        count = len(result)

        for setting in result:
            session.delete(setting)

        session.commit()
        return count

    except Exception:
        session.rollback()
        raise
