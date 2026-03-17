"""File system operations with safety checks."""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileMatch:
    """A file matching a search query."""

    path: str
    line_number: int | None = None
    line_content: str | None = None


async def read_file(path: str | Path) -> str:
    """Read a file and return its contents.

    Args:
        path: Path to the file to read.

    Returns:
        File contents as a string.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    file_path = Path(path)
    if not file_path.exists():
        msg = f"File not found: {path}"
        raise FileNotFoundError(msg)
    return file_path.read_text(encoding="utf-8")


async def write_file(path: str | Path, content: str, *, create_dirs: bool = True) -> Path:
    """Write content to a file.

    Args:
        path: Destination file path.
        content: Content to write.
        create_dirs: Create parent directories if they don't exist.

    Returns:
        The path that was written to.
    """
    file_path = Path(path)
    if create_dirs:
        file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return file_path


async def search_files(
    directory: str | Path,
    *,
    glob_pattern: str = "**/*.py",
    content_pattern: str | None = None,
) -> list[FileMatch]:
    """Search files by name pattern and optionally by content.

    Args:
        directory: Root directory to search.
        glob_pattern: Glob pattern for file names.
        content_pattern: Optional regex pattern to match file contents.

    Returns:
        List of FileMatch objects for matching files.
    """
    root = Path(directory)
    if not root.is_dir():
        msg = f"Directory not found: {directory}"
        raise FileNotFoundError(msg)

    matches: list[FileMatch] = []

    for file_path in root.glob(glob_pattern):
        if not file_path.is_file():
            continue

        if content_pattern is None:
            matches.append(FileMatch(path=str(file_path)))
            continue

        try:
            content = file_path.read_text(encoding="utf-8")
            regex = re.compile(content_pattern)
            for i, line in enumerate(content.splitlines(), 1):
                if regex.search(line):
                    matches.append(
                        FileMatch(path=str(file_path), line_number=i, line_content=line.strip())
                    )
        except (UnicodeDecodeError, re.error):
            continue

    return matches


async def list_directory(
    directory: str | Path,
    *,
    pattern: str = "*",
    recursive: bool = False,
) -> list[str]:
    """List files and directories.

    Args:
        directory: Directory to list.
        pattern: Glob pattern to filter entries.
        recursive: Whether to search recursively.

    Returns:
        List of relative path strings.
    """
    root = Path(directory)
    if not root.is_dir():
        msg = f"Directory not found: {directory}"
        raise FileNotFoundError(msg)

    glob_method = root.rglob if recursive else root.glob
    return sorted(str(p.relative_to(root)) for p in glob_method(pattern))
