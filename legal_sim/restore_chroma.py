"""Restore the bundled Chroma database after git lfs pull."""

import hashlib
import os
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile


DB_DIR = Path(__file__).resolve().parent / "chroma_db" / "chroma_db"
DB_NAME = "chroma.sqlite3"
EXPECTED_SHA256 = "8ced691806229734c55d9439ba40dff4139a1d263ab33175240ad563bea3211d"
PART_SIZES = (1258291200, 1104475599)


def restore(directory=DB_DIR):
    target = directory / DB_NAME
    if target.exists():
        with target.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() == EXPECTED_SHA256:
                print(f"Database already restored and verified: {target}")
                return
        raise SystemExit(f"Another database exists at {target}. Move it first to keep your changes.")

    parts = [directory / f"{DB_NAME}.zip.{i:03d}" for i in range(1, len(PART_SIZES) + 1)]
    for part, size in zip(parts, PART_SIZES):
        if not part.is_file() or part.stat().st_size != size:
            raise SystemExit(f"Missing or incomplete {part.name}. Run git lfs pull and retry.")

    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        restored = Path(scratch) / DB_NAME
        with tempfile.TemporaryFile(dir=scratch) as joined:
            for part in parts:
                with part.open("rb") as source:
                    shutil.copyfileobj(source, joined, length=4 * 1024 * 1024)
            with ZipFile(joined) as archive, archive.open(DB_NAME) as source, restored.open("xb") as out:
                digest = hashlib.sha256()
                while chunk := source.read(4 * 1024 * 1024):
                    digest.update(chunk)
                    out.write(chunk)
        if digest.hexdigest() != EXPECTED_SHA256:
            raise SystemExit("Database checksum mismatch. Check the Git LFS downloads and retry.")
        os.link(restored, target)
    print(f"Database restored and verified: {target}")


if __name__ == "__main__":
    restore()
