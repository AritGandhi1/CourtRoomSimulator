"""Convert Supreme Court judgment PDFs or extracted page folders to JSON.

Examples:
    python normalize_judgments.py data/pdfs -o normalized
    python normalize_judgments.py data/pdfs data/extracted -m data/metadata/json -o normalized
    python normalize_judgments.py data/pdfs -o normalized --workers 8 --batch-size 200 --resume

The output directory contains one normalized JSON file per case under
``cases/`` and a paragraph-level ``normalized_dataset.jsonl`` file.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
from pathlib import Path

import fitz


MAX_PARAGRAPH_NUMBER = 1000
COURT = "Supreme Court of India"
PAGE_FILE_RE = re.compile(r"page_(\d+)\.txt$", re.IGNORECASE)
PARAGRAPH_START_RE = re.compile(r"^\s*(\d{1,3})\.\s+(.*)$")


def clean_text(text):
    if not text:
        return ""
    replacements = {
        "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl",
        "’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
        "−": "-", "\u00a0": " ", "\u00ad": "",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    text = re.sub(r"SUPREME COURT REPORTS\s*\[\d{4}\]\s*\d+\s*S\.C\.R\.", " ", text, flags=re.I)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    return text.strip()


def page_number(path):
    match = PAGE_FILE_RE.search(path.name)
    return int(match.group(1)) if match else None


def read_page_folder(case_dir):
    pages = []
    for path in sorted(case_dir.glob("page_*.txt"), key=lambda item: page_number(item) or 10**9):
        number = page_number(path)
        if number is None:
            continue
        pages.append({"page": number, "text": path.read_text(encoding="utf-8", errors="ignore")})
    return pages


def read_pdf(path):
    pages = []
    with fitz.open(path) as document:
        for number, page in enumerate(document, start=1):
            pages.append({"page": number, "text": page.get_text()})
    return pages


def is_garbage_line(line):
    line = line.strip()
    return (
        not line
        or re.fullmatch(r"[A-H]", line) is not None
        or re.fullmatch(r"\d+", line) is not None
        or re.fullmatch(r"Page\s+\d+", line, re.I) is not None
    )


def reconstruct_paragraphs(case_id, pages):
    paragraphs = []
    current = None
    expected = 1

    for page in pages:
        for raw_line in page["text"].splitlines():
            line = raw_line.strip()
            if is_garbage_line(line):
                continue
            marker = PARAGRAPH_START_RE.match(line)
            if marker:
                number = int(marker.group(1))
                valid = (
                    0 < number <= MAX_PARAGRAPH_NUMBER
                    and (number == expected or (current is not None and expected < number <= expected + 2))
                )
                if valid:
                    if current is not None and current["text"].strip():
                        current["text"] = clean_text(current["text"])
                        current["pages"] = sorted(set(current["pages"]))
                        current["end_page"] = max(current["pages"])
                        paragraphs.append(current)
                    current = {
                        "case_id": case_id,
                        "paragraph_no": number,
                        "text": marker.group(2).strip(),
                        "start_page": page["page"],
                        "end_page": page["page"],
                        "pages": [page["page"]],
                    }
                    expected = number + 1
                    continue
            if current is not None and not is_garbage_line(line):
                current["text"] += " " + line
                current["end_page"] = page["page"]
                if page["page"] not in current["pages"]:
                    current["pages"].append(page["page"])

    if current is not None and current["text"].strip():
        current["text"] = clean_text(current["text"])
        current["pages"] = sorted(set(current["pages"]))
        current["end_page"] = max(current["pages"])
        paragraphs.append(current)
    return paragraphs


def normalize_title(title):
    return clean_text(title).strip(" :.-") if title else ""


def title_from_text(text):
    text = clean_text(text)
    patterns = [
        r"([A-Z][A-Z0-9 .,&'()/-]{3,150}?)\s+v\.?\s+([A-Z][A-Z0-9 .,&'()/-]{3,150})",
        r"([A-Z][A-Z0-9 .,&'()/-]{3,150}?)\s+vs\.?\s+([A-Z][A-Z0-9 .,&'()/-]{3,150})",
    ]
    candidates = []
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            candidate = normalize_title(f"{match.group(1)} v. {match.group(2)}")
            if 8 <= len(candidate) <= 300:
                candidates.append(candidate)
    return min(candidates, key=len) if candidates else ""


STATUTE_PATTERNS = [
    r"\bSections?\s+\d+[A-Za-z]?(?:\s*/\s*\d+[A-Za-z]?)+(?:\s+(?:of|under)\s+[^,.;:]+)?",
    r"\bSection\s+\d+[A-Za-z]?(?:\([^)]+\))?(?:\s+of\s+[^,.;:]+)?",
    r"\bArticles?\s+\d+[A-Za-z]?(?:\s*\([^)]+\))?(?:\s+of\s+(?:the\s+)?Constitution(?:\s+of\s+India)?)?",
    r"\bRules?\s+\d+[A-Za-z]?(?:\s*\([^)]+\))?(?:\s+of\s+[^,.;:]+)?",
    r"\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,8}\s+Act,\s+\d{4}\b",
    r"\b(?:Code of Criminal Procedure|CrPC|Indian Penal Code|IPC)\b",
]


def extract_statutes(text):
    found = []
    for pattern in STATUTE_PATTERNS:
        for match in re.findall(pattern, text, re.I):
            value = clean_text(match).strip(" ,.;:")
            if value and len(value) <= 180 and value.lower() not in {"constitution", "constitution of india"} and value not in found:
                found.append(value)
    return sorted(found)


CASE_PATTERN = re.compile(r"\b((?:[A-Z][A-Za-z.&'-]*\s+){1,8}v\.?\s+(?:[A-Z][A-Za-z.&'-]*\s*){1,10})")


def extract_precedents(text, current_title):
    found = []
    current = re.sub(r"[^a-z0-9]+", " ", current_title.lower()).strip()
    for match in CASE_PATTERN.finditer(text):
        name = clean_text(match.group(1))
        name = re.sub(r"\s+v\.?\s+", " v. ", name).strip(" ,.;:-")
        comparable = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
        if 10 <= len(name) <= 180 and comparable != current and name not in found:
            found.append(name)
    return sorted(found)


TOPIC_KEYWORDS = {
    "constitutional_law": ["constitution", "article 14", "article 19", "article 21", "article 32", "fundamental right"],
    "judicial_review": ["judicial review", "writ petition", "writ jurisdiction", "review jurisdiction"],
    "criminal_law": ["criminal offence", "penal code", "ipc", "murder", "conviction", "acquittal", "accused", "offence"],
    "criminal_procedure": ["criminal procedure", "crpc", "code of criminal procedure", "bail", "investigation", "trial", "appeal", "remand"],
    "sentencing": ["sentence", "sentencing", "imprisonment", "life imprisonment", "death penalty", "punishment", "premature release"],
    "prison_law": ["prison", "prisoner", "jail", "custody", "convict", "parole", "remission"],
    "remission": ["remission", "premature release", "commutation", "release of prisoner"],
    "property_law": ["property", "land", "tenant", "lease", "sale deed", "title", "possession", "partition"],
}


def extract_topics(text):
    lower = text.lower()
    return sorted(topic for topic, words in TOPIC_KEYWORDS.items() if any(word in lower for word in words))


def infer_role(text):
    lower = text.lower()
    if any(word in lower for word in ("we hold", "we have held", "accordingly, we")):
        return "holding"
    if any(word in lower for word in ("therefore", "in our view", "we are of the opinion")):
        return "reasoning"
    if any(word in lower for word in ("prayer", "we direct", "is directed")):
        return "direction"
    if any(word in lower for word in ("submitted", "contended", "learned counsel")):
        return "argument"
    return "general"


def load_metadata(metadata_dirs):
    metadata = {}
    for directory in metadata_dirs:
        for path in Path(directory).rglob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(data, dict):
                continue
            case_id = data.get("case_id") or path.stem
            key = str(case_id).lower()
            title = data.get("case_title") or data.get("title") or data.get("case_name") or data.get("name") or ""
            year = data.get("year")
            if year is None:
                match = re.match(r"(\d{4})_", str(case_id))
                year = int(match.group(1)) if match else None
            try:
                year = int(year) if year is not None else None
            except (TypeError, ValueError):
                year = None
            metadata[key] = {"case_title": normalize_title(title), "year": year, "court": data.get("court") or COURT}
    return metadata


def discover_cases(input_dirs):
    cases = []
    seen_ids = set()
    for directory in input_dirs:
        root = Path(directory)
        if root.is_file() and root.suffix.lower() == ".pdf":
            pdfs = [root]
        else:
            pdfs = sorted(root.rglob("*.pdf"))
        for pdf in pdfs:
            case_id = pdf.stem
            if case_id.lower() in seen_ids:
                relative_parent = pdf.parent.name
                case_id = f"{relative_parent}_{case_id}"
                suffix = 2
                while case_id.lower() in seen_ids:
                    case_id = f"{relative_parent}_{pdf.stem}_{suffix}"
                    suffix += 1
            seen_ids.add(case_id.lower())
            cases.append((case_id, ("pdf", pdf)))
        for page in root.rglob("page_*.txt"):
            case_id = page.parent.name
            if case_id.lower() not in seen_ids:
                seen_ids.add(case_id.lower())
                cases.append((case_id, ("pages", page.parent)))
    return sorted(cases, key=lambda item: item[0].lower())


def process_case(case_id, source, metadata):
    kind, path = source
    pages = read_pdf(path) if kind == "pdf" else read_page_folder(path)
    paragraphs = reconstruct_paragraphs(case_id, pages)
    if not paragraphs:
        fallback_text = clean_text("\n".join(page["text"] for page in pages))
        if fallback_text:
            page_numbers = [page["page"] for page in pages]
            paragraphs = [{
                "case_id": case_id,
                "paragraph_no": 1,
                "text": fallback_text,
                "start_page": min(page_numbers) if page_numbers else None,
                "end_page": max(page_numbers) if page_numbers else None,
                "pages": page_numbers,
            }]
    info = metadata.get(case_id.lower(), {})
    title = info.get("case_title") or title_from_text(" ".join(p["text"] for p in paragraphs[:8]))
    year = info.get("year")
    if year is None:
        match = re.match(r"(\d{4})_", case_id)
        year = int(match.group(1)) if match else None
    records = []
    for paragraph in paragraphs:
        text = clean_text(paragraph["text"])
        statutes = extract_statutes(text)
        precedents = extract_precedents(text, title)
        topics = extract_topics(text)
        record = {
            "id": f"{case_id}_p{paragraph['paragraph_no']}", "case_id": case_id,
            "case_title": title or None, "year": year, "court": info.get("court", COURT),
            "paragraph_no": paragraph["paragraph_no"], "paragraph_type": None, "section": None,
            "text": text, "clean_text": text,
            "legal_role": infer_role(text), "statutes": statutes, "precedents": precedents,
            "legal_topics": topics, "start_page": paragraph.get("start_page"),
            "end_page": paragraph.get("end_page"), "pages": paragraph.get("pages", []),
        }
        record["search_text"] = " ".join([title, " ".join(topics), " ".join(statutes), " ".join(precedents), text]).strip()
        records.append(record)
    return records


def process_batch(batch, metadata, workers):
    """Process a bounded batch concurrently and return deterministic results."""
    results = {}
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="judgment") as executor:
        futures = {
            executor.submit(process_case, case_id, source, metadata): case_id
            for case_id, source in batch
        }
        for future in as_completed(futures):
            case_id = futures[future]
            results[case_id] = future.result()
    return [(case_id, results[case_id]) for case_id, _ in sorted(batch, key=lambda item: item[0].lower())]


def write_case(case_path, records):
    case_path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_jsonl(jsonl_path, cases_dir):
    """Rebuild the combined file from per-case files for resume safety."""
    with jsonl_path.open("w", encoding="utf-8") as output:
        for case_path in sorted(cases_dir.glob("*.json"), key=lambda path: path.name.lower()):
            try:
                records = json.loads(case_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                print(f"WARNING: Could not include {case_path.name}: {error}")
                continue
            for record in records:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="Folders containing PDFs and/or page_XXX.txt case folders")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output directory")
    parser.add_argument("-m", "--metadata", type=Path, action="append", default=[], help="Optional metadata JSON folder; repeatable")
    parser.add_argument(
        "--workers",
        type=int,
        default=min(32, (os.cpu_count() or 1) + 4),
        help="Concurrent PDF workers (default: %(default)s)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of cases submitted at once (default: %(default)s)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip cases whose per-case JSON already exists",
    )
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    if args.batch_size < 1:
        parser.error("--batch-size must be at least 1")
    cases = discover_cases(args.inputs)
    if not cases:
        parser.error("No PDFs or page_XXX.txt files found in the input folders")
    metadata = load_metadata(args.metadata)
    args.output.mkdir(parents=True, exist_ok=True)
    cases_dir = args.output / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    if args.resume:
        cases = [
            (case_id, source)
            for case_id, source in cases
            if not (cases_dir / f"{case_id}.json").exists()
        ]
    total_cases = len(cases)
    failed_cases = 0
    completed_cases = 0
    total_paragraphs = 0
    print(f"Cases queued: {total_cases}")
    print(f"Workers: {args.workers}; batch size: {args.batch_size}")
    for start in range(0, total_cases, args.batch_size):
        batch = cases[start:start + args.batch_size]
        try:
            results = process_batch(batch, metadata, args.workers)
        except Exception as error:
            # A failed future should not discard the rest of the batch.
            results = []
            for case_id, source in batch:
                try:
                    results.append((case_id, process_case(case_id, source, metadata)))
                except Exception as case_error:
                    failed_cases += 1
                    print(f"ERROR {case_id}: {case_error}")
            if not results:
                print(f"ERROR: Batch starting at case {start + 1} failed: {error}")
        for case_id, records in results:
            write_case(cases_dir / f"{case_id}.json", records)
            completed_cases += 1
            total_paragraphs += len(records)
            print(f"[{completed_cases}/{total_cases}] {case_id}: {len(records)} paragraphs")
        print(f"Batch complete: {min(start + len(batch), total_cases)}/{total_cases} cases")
    jsonl_path = args.output / "legal_dataset_cleaned.jsonl"
    write_jsonl(jsonl_path, cases_dir)
    print(f"Processed cases this run: {completed_cases}")
    print(f"Processed paragraphs this run: {total_paragraphs}")
    print(f"Failed cases this run: {failed_cases}")
    print(f"JSONL output: {jsonl_path}")
    print(f"Per-case JSON output: {cases_dir}")


if __name__ == "__main__":
    main()