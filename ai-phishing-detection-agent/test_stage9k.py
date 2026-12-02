
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base
from database.repositories.settings import (
    get_setting,
    get_setting_record,
    set_setting,
    get_all_settings,
    search_settings,
    count_settings,
    delete_setting,
    delete_all_settings,
)


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()

# 1. Create setting
setting1 = set_setting(
    session, "theme", "dark"
)

assert setting1.setting_key == "theme"
assert setting1.setting_value == "dark"
assert setting1.id is not None
print("PASS: Create setting")

# 2. Retrieve setting value
assert get_setting(session, "theme") == "dark"
print("PASS: Retrieve setting value")

# 3. Default value for missing setting
assert get_setting(
    session, "missing_key", "default_value"
) == "default_value"
print("PASS: Missing setting default")

# 4. Retrieve complete setting record
record = get_setting_record(session, "theme")

assert record is not None
assert record.setting_key == "theme"
assert record.setting_value == "dark"
print("PASS: Retrieve complete setting record")

# 5. Update existing setting
updated = set_setting(
    session, "theme", "light"
)

assert updated.setting_value == "light"
assert count_settings(session) == 1
print("PASS: Update existing setting")

# 6. Create multiple settings
set_setting(session, "notifications", "enabled")
set_setting(session, "language", "en")
set_setting(session, "retention_days", "30")

assert count_settings(session) == 4
print("PASS: Create multiple settings")

# 7. Retrieve all settings
settings = get_all_settings(session)

assert len(settings) == 4
assert [s.setting_key for s in settings] == sorted(
    s.setting_key for s in settings
)
print("PASS: Retrieve all settings")

# 8. Pagination
settings = get_all_settings(session, limit=2)

assert len(settings) == 2

settings = get_all_settings(
    session, limit=2, offset=2
)

assert len(settings) == 2
print("PASS: Settings pagination")

# 9. Search by setting key
results = search_settings(session, "theme")

assert len(results) == 1
assert results[0].setting_key == "theme"
print("PASS: Search by setting key")

# 10. Search by setting value
results = search_settings(session, "enabled")

assert len(results) == 1
assert results[0].setting_key == "notifications"
print("PASS: Search by setting value")

# 11. Search with no matches
results = search_settings(session, "nonexistent")

assert len(results) == 0
print("PASS: Empty search results")

# 12. Count settings
assert count_settings(session) == 4
print("PASS: Count settings")

# 13. Invalid empty key
try:
    set_setting(session, "", "value")
    raise AssertionError("Empty key accepted")
except ValueError:
    pass
print("PASS: Empty key rejected")

# 14. Invalid oversized key
try:
    set_setting(session, "k" * 101, "value")
    raise AssertionError("Oversized key accepted")
except ValueError:
    pass
print("PASS: Oversized key rejected")

# 15. Invalid non-string value
try:
    set_setting(session, "invalid", 123)
    raise AssertionError("Non-string value accepted")
except ValueError:
    pass
print("PASS: Non-string value rejected")

# 16. Invalid pagination
try:
    get_all_settings(session, limit=-1)
    raise AssertionError("Invalid limit accepted")
except ValueError:
    pass
print("PASS: Invalid pagination rejected")

# 17. Invalid search query
try:
    search_settings(session, "")
    raise AssertionError("Empty search accepted")
except ValueError:
    pass
print("PASS: Empty search rejected")

# 18. Delete setting
assert delete_setting(session, "language") is True
assert get_setting_record(session, "language") is None
assert count_settings(session) == 3
print("PASS: Delete setting")

# 19. Delete missing setting
assert delete_setting(session, "missing") is False
print("PASS: Missing setting deletion handled")

# 20. Delete all settings
deleted = delete_all_settings(session)

assert deleted == 3
assert count_settings(session) == 0
print("PASS: Delete all settings")

# 21. Empty repository retrieval
assert get_all_settings(session) == []
print("PASS: Empty repository retrieval")

session.close()

print("\nALL STAGE 9K TESTS PASSED.")
