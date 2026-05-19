import pytest

from task_scheduler.users import QuotaExceededError, User, UserManager


def test_user_remaining_clamped_to_zero():
    user = User(name="alice", quota=2, executed=5)
    assert user.remaining == 0


def test_user_invalid_inputs():
    with pytest.raises(ValueError):
        User(name="", quota=1)
    with pytest.raises(ValueError):
        User(name="alice", quota=-1)
    with pytest.raises(ValueError):
        User(name="alice", quota=1, executed=-1)


def test_user_manager_add_and_lookup():
    mgr = UserManager([User("alice", 2)])
    assert "alice" in mgr
    assert mgr.get("alice").quota == 2
    with pytest.raises(KeyError):
        mgr.get("ghost")


def test_user_manager_duplicate_add_rejected():
    mgr = UserManager([User("alice", 2)])
    with pytest.raises(ValueError):
        mgr.add(User("alice", 5))


def test_can_consume_and_consume_increments():
    mgr = UserManager([User("alice", 2)])
    assert mgr.can_consume("alice") is True
    assert mgr.consume("alice") == 1
    assert mgr.consume("alice") == 0
    assert mgr.can_consume("alice") is False


def test_consume_raises_when_quota_exceeded():
    mgr = UserManager([User("alice", 1)])
    mgr.consume("alice")
    with pytest.raises(QuotaExceededError) as exc:
        mgr.consume("alice")
    assert exc.value.user == "alice"
    assert exc.value.quota == 1


def test_reset_daily_zeroes_executed_counters():
    mgr = UserManager([User("alice", 2, executed=2), User("bob", 5, executed=3)])
    mgr.reset_daily()
    assert mgr.get("alice").executed == 0
    assert mgr.get("bob").executed == 0


def test_from_config_builds_users():
    mgr = UserManager.from_config(
        [
            {"name": "alice", "quota": 3},
            {"name": "bob", "quota": 5, "executed": 1},
        ]
    )
    assert len(mgr) == 2
    assert mgr.get("bob").executed == 1
