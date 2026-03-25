from __future__ import annotations

from backend.contracts import Chunk


class PagindexClient:
    """Local stand-in for pagindex API/query in MVP."""

    def __init__(self, api_key: str = "", base_url: str = "") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/") if base_url else ""

    def build_chunks(self, file_path: str, content: str) -> list[Chunk]:
        lines = content.splitlines()
        chunks: list[Chunk] = []
        window = 40
        for start in range(0, len(lines), window):
            section = lines[start : start + window]
            chunk = Chunk(
                chunk_id=f"{file_path}:{start + 1}",
                file_path=file_path,
                content="\n".join(section),
                start_line=start + 1,
                end_line=min(start + window, len(lines)),
                language=file_path.split(".")[-1] if "." in file_path else None,
            )
            chunks.append(chunk)
        return chunks
