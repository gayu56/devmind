from backend.contracts import AgentStatus, TaskResult, TaskSpec
from backend.memory.sqlite_store import SQLiteStore


async def test_sqlite_store_roundtrip(tmp_path) -> None:
    db_path = tmp_path / "test.db"
    store = SQLiteStore(str(db_path))
    await store.init()

    task = TaskSpec(task_id="abc", title="x", prompt="y", repo_path=".")
    await store.save_task(task)
    await store.create_queued_result(task.task_id)

    result = TaskResult(task_id=task.task_id, status=AgentStatus.COMPLETE)
    await store.save_result(result)
    loaded = await store.get_result(task.task_id)

    assert loaded is not None
    assert loaded.task_id == "abc"
    assert loaded.status == AgentStatus.COMPLETE
