"""LangChain document loaders for the statutory and case-law corpora."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader


_SECTION_HEADING = re.compile(
    r"^\s*((?:section|sec\.?|article|art\.?)\s+[\w()./-]+|\d+[A-Za-z]?\.)\s*(.*)$",
    re.IGNORECASE,
)
_PLACEHOLDER = re.compile(r"^\s*\[System Note:.*\]\s*$", re.IGNORECASE)


def _act_name(path: Path) -> str:
    name = re.sub(r"[_-]+", " ", path.stem)
    return re.sub(r"\s+", " ", name).strip().title()


def _read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def _section_documents(text: str, act_name: str, domain: str, source: Path) -> Iterator[Document]:
    current_section = "Preamble"
    current_lines: list[str] = []

    def emit() -> Document | None:
        content = "\n".join(current_lines).strip()
        if not content or _PLACEHOLDER.fullmatch(content):
            return None
        return Document(
            page_content=content,
            metadata={
                "act_name": act_name,
                "section": current_section,
                "domain": domain,
                "source": str(source),
            },
        )

    for line in text.splitlines():
        if _PLACEHOLDER.fullmatch(line):
            continue
        match = _SECTION_HEADING.match(line)
        if match and current_lines:
            document = emit()
            if document:
                yield document
            current_lines = []
        if match:
            heading = match.group(1).strip().rstrip(".")
            current_section = (
                heading if heading.lower().startswith(("section", "sec", "article", "art"))
                else f"Section {heading.rstrip('.') }"
            )
        current_lines.append(line)

    document = emit()
    if document:
        yield document


class StatutoryCorpusLoader(BaseLoader):
    """Load bare-act PDFs as one LangChain Document per section."""

    def __init__(self, root_dir: str | Path, domain: str | None = None) -> None:
        self.root_dir = Path(root_dir)
        self.domain = domain

    def lazy_load(self) -> Iterator[Document]:
        # setup_bare_acts.py saves .txt files; older copies of the corpus are PDFs. Read both.
        paths = sorted(list(self.root_dir.glob("**/*.pdf")) + list(self.root_dir.glob("**/*.txt")))
        for path in paths:
            act_domain = self.domain or path.parent.name
            if path.suffix.lower() == ".pdf":
                pages = PyPDFLoader(str(path)).load()
                text = "\n\n".join(page.page_content for page in pages)
            else:
                text = path.read_text(encoding="utf-8", errors="ignore")
            yield from _section_documents(text, _act_name(path), act_domain, path)


class CaseLawCorpusLoader(BaseLoader):
    """Load paragraph records selected by a ``sc_filtered`` manifest."""

    def __init__(self, manifest_path: str | Path, cases_dir: str | Path | None = None, group_size: int = 1) -> None:
        if group_size < 1:
            raise ValueError("group_size must be at least 1")
        self.manifest_path = Path(manifest_path)
        self.cases_dir = Path(cases_dir) if cases_dir else self.manifest_path.parent.parent / "normalized_2000_2025_cleaned" / "cases"
        self.group_size = group_size

    def lazy_load(self) -> Iterator[Document]:
        manifest = _read_json(self.manifest_path)
        if not isinstance(manifest, list):
            raise ValueError(f"Manifest must contain a JSON list: {self.manifest_path}")

        domain = self.manifest_path.stem.removeprefix("manifest_")
        for entry in manifest:
            if not isinstance(entry, dict):
                continue
            case_id = str(entry.get("case_id", "")).strip()
            case_path = self._case_path(entry)
            paragraphs = _read_json(case_path)
            if isinstance(paragraphs, dict):
                paragraphs = paragraphs.get("paragraphs", [])
            if not isinstance(paragraphs, list):
                raise ValueError(f"Case JSON must contain a paragraph list: {case_path}")

            records = [record for record in paragraphs if isinstance(record, dict) and str(record.get("text", "")).strip()]
            for start in range(0, len(records), self.group_size):
                group = records[start : start + self.group_size]
                first, last = group[0], group[-1]
                yield Document(
                    page_content="\n\n".join(str(record["text"]).strip() for record in group),
                    metadata={
                        "case_id": case_id or str(first.get("case_id", case_path.stem)),
                        "year": int(entry.get("year")) if str(entry.get("year", "")).isdigit() else 0,
                        "domain": domain,
                        "source": str(case_path),
                        "paragraph_start": first.get("paragraph_no"),
                        "paragraph_end": last.get("paragraph_no"),
                    },
                )

    def _case_path(self, entry: dict[str, Any]) -> Path:
        relative_path = Path(str(entry.get("json_path", "")))
        path = (self.cases_dir / relative_path.name).resolve()
        cases_root = self.cases_dir.resolve()
        if cases_root not in path.parents:
            raise ValueError(f"Case path escapes cases directory: {path}")
        if not path.is_file():
            raise FileNotFoundError(path)
        return path


def load_supplementary_documents(path: str | Path) -> list[Document]:
    """The hand-written authority summaries in knowledge_base/ (IT Act, BSA, key SC cases)."""
    authorities = _read_json(Path(path))["authorities"]
    docs = []
    for a in authorities:
        meta = {"domain": a["domain"], "source": str(path), "authority_id": a["id"]}
        if a["kind"] == "statute":
            meta.update({"act_name": a["act"], "section": a["section"]})
        else:
            meta.update({"case_id": a["section"], "year": 0})
        docs.append(Document(page_content=a["text"], metadata=meta))
    return docs


def load_statutory_documents(root_dir: str | Path, domain: str | None = None) -> list[Document]:
    return StatutoryCorpusLoader(root_dir, domain).load()


def load_case_documents(
    manifest_path: str | Path, cases_dir: str | Path | None = None, group_size: int = 1
) -> list[Document]:
    return CaseLawCorpusLoader(manifest_path, cases_dir, group_size).load()


__all__ = [
    "CaseLawCorpusLoader",
    "StatutoryCorpusLoader",
    "load_case_documents",
    "load_statutory_documents",
    "load_supplementary_documents",
]