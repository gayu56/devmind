from backend.contracts import AgentStatus, HandoffContract, TaskSpec


def test_task_spec_defaults() -> None:
    task = TaskSpec(task_id="t1", title="Test", prompt="Do thing", repo_path=".")
    assert task.task_id == "t1"
    assert task.metadata == {}


def test_handoff_contract_defaults() -> None:
    handoff = HandoffContract()
    assert handoff.agent == "coder"
    assert handoff.status == AgentStatus.COMPLETE
