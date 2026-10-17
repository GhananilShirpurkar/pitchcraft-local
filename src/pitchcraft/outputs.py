"""Stage both files; refuse overwrites; roll back recoverable publication failures.

A filesystem cannot atomically replace two paths. A process crash can leave a pair
inconsistent; ordinary write failures are rolled back. JSON is canonical.
"""

import os
import tempfile
from pathlib import Path

from .errors import OutputError
from .generator import Document
from .renderer import render


def output_paths(path: Path) -> tuple[Path, Path]:
    if path.suffix.lower() != ".md":
        raise OutputError(
            "Output must end in .md; a matching .json sidecar is written automatically"
        )
    return path, path.with_suffix(".json")


def check_outputs(path: Path, force: bool = False) -> tuple[Path, Path]:
    paths = output_paths(path)
    parent = path.parent
    while not parent.exists() and parent != parent.parent:
        parent = parent.parent
    if not parent.is_dir():
        raise OutputError("Output parent is not a directory; choose a valid path")
    for target in paths:
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise OutputError("Output path is a symlink or not a regular file; choose another path")
        if target.exists() and not force:
            raise OutputError("An output already exists. Choose another path or use --force")
    return paths


def write_outputs(document: Document, path: Path, force: bool = False) -> tuple[Path, Path]:
    paths = check_outputs(path, force)
    staged: list[Path] = []
    published: list[Path] = []
    backups: dict[Path, bytes] = {}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        contents = [render(document), document.model_dump_json(indent=2) + "\n"]
        for target, content in zip(paths, contents, strict=True):
            if force and target.exists():
                backups[target] = target.read_bytes()
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=target.parent, prefix=".pitchcraft-", delete=False
            ) as stream:
                staged.append(Path(stream.name))
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
        # Stage is complete before either destination is published.
        for source, target in zip(staged, paths, strict=True):
            if force:
                os.replace(source, target)
            else:
                os.link(source, target)  # Atomic no-clobber even if another writer won the race.
            published.append(target)
    except (OSError, UnicodeError):
        rollback_failed = False
        for target in reversed(published):
            try:
                if target in backups:
                    target.write_bytes(backups[target])
                else:
                    target.unlink()
            except OSError:
                rollback_failed = True
        detail = (
            " Rollback failed; inspect both output paths before using them."
            if rollback_failed
            else " No new proposal pair was saved."
        )
        raise OutputError(
            "Cannot write outputs. Check paths, permissions and disk space." + detail
        ) from None
    finally:
        for source in staged:
            source.unlink(missing_ok=True)
    return paths
