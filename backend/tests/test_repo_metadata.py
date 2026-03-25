from datetime import datetime, timezone

from backend.memory.sqlite_store import SQLiteStore


async def test_repo_metadata_roundtrip(tmp_path) -> None:
    store = SQLiteStore(str(tmp_path / "db.sqlite"))
    await store.init()

    now = datetime.now(timezone.utc).isoformat()
    await store.upsert_repo(
        "C:/fake/repo",
        detected_stack=["python", "fastapi"],
        is_git_repo=True,
        indexed=True,
        chunk_count=123,
        last_indexed_at=now,
    )
    loaded = await store.get_repo("C:/fake/repo")
    assert loaded is not None
    assert loaded["indexed"] is True
    assert loaded["chunk_count"] == 123
    assert loaded["last_indexed_at"] == now
    assert loaded["is_git_repo"] is True
    assert "python" in loaded["detected_stack"]
