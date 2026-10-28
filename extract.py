import os
import re
import json
from pathlib import Path


# ============================================================
# CONFIG
# ============================================================

DATA_DIR = Path("data")
OUTPUT_DIR = Path("paragraphs")

# Maximum paragraph number expected for a case.
# Used only as a sanity check.
MAX_PARAGRAPH_NUMBER = 1000


# ============================================================
# REGEX
# ============================================================

# Paragraph starts generally look like:
#
# 1. Leave granted.
# 2. Aggrieved against...
#
# We deliberately require:
#   - number
#   - period
#   - whitespace
#
# so that dates like 31.08.1998 are not treated as paragraphs.
PARAGRAPH_START_RE = re.compile(
    r"(?m)^\s*(\d{1,3})\.\s+(?=[A-Z\"'])"
)


# ============================================================
# HELPERS
# ============================================================

def clean_line(line):
    """
    Basic OCR/text cleanup.
    """
    line = line.replace("\ufb01", "fi")
    line = line.replace("\ufb02", "fl")
    line = line.replace("ﬁ", "fi")
    line = line.replace("ﬂ", "fl")
    line = line.replace("ﬀ", "ff")
    line = line.replace("ﬃ", "ffi")
    line = line.replace("ﬄ", "ffl")

    # Remove excessive whitespace
    line = re.sub(r"[ \t]+", " ", line)

    return line.strip()


def clean_paragraph(text):
    """
    Convert page-extracted text into a clean paragraph.
    """

    lines = []

    for line in text.splitlines():
        line = clean_line(line)

        if not line:
            continue

        lines.append(line)

    if not lines:
        return ""

    # Join lines.
    text = " ".join(lines)

    # Remove spaces before punctuation.
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)

    # Fix common OCR spacing.
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)

    # Multiple spaces.
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def get_page_number(path):
    """
    page_003.txt -> 3
    page_015.txt -> 15
    """

    match = re.search(r"page_(\d+)\.txt$", path.name)

    if match:
        return int(match.group(1))

    return None


def get_page_files(case_dir):
    """
    Return page files in numerical order.
    """

    files = list(case_dir.glob("page_*.txt"))

    files.sort(
        key=lambda p: get_page_number(p)
        if get_page_number(p) is not None
        else 999999
    )

    return files


# ============================================================
# DETECT PARAGRAPH STARTS
# ============================================================

def detect_paragraph_starts(text):
    """
    Detect possible paragraph starts.

    Returns:
        [
            {
                "number": 1,
                "position": 0
            },
            ...
        ]
    """

    candidates = []

    for match in PARAGRAPH_START_RE.finditer(text):

        number = int(match.group(1))

        if number <= 0 or number > MAX_PARAGRAPH_NUMBER:
            continue

        candidates.append({
            "number": number,
            "position": match.start()
        })

    return candidates


# ============================================================
# SEQUENTIAL FILTER
# ============================================================

def choose_sequential_paragraphs(candidates, expected_start=1):
    """
    Paragraph numbers in judgments normally increase sequentially.

    Example:

        1, 2, 3, 4, 5, 6, ...

    OCR can however produce false candidates such as:

        5, 1, 6, 7

    We therefore retain candidates that fit the expected sequence.

    This is intentionally conservative.
    """

    selected = []

    expected = expected_start

    for candidate in candidates:

        number = candidate["number"]

        # Exact expected number
        if number == expected:
            selected.append(candidate)
            expected += 1

        # Ignore numbers smaller than expected.
        elif number < expected:
            continue

        # If we encounter a future number, don't immediately accept it.
        # This prevents things like footnotes/reference numbers from
        # breaking the sequence.
        else:
            continue

    return selected


# ============================================================
# PAGE PROCESSING
# ============================================================

def read_pages(case_dir):
    """
    Read all pages and return:

        [
            {
                "page": 3,
                "text": "..."
            },
            ...
        ]
    """

    pages = []

    for path in get_page_files(case_dir):

        page_no = get_page_number(path)

        try:
            text = path.read_text(
                encoding="utf-8",
                errors="ignore"
            )
        except Exception as e:
            print(f"ERROR reading {path}: {e}")
            continue

        pages.append({
            "page": page_no,
            "text": text
        })

    return pages


# ============================================================
# GLOBAL PARAGRAPH RECONSTRUCTION
# ============================================================

def reconstruct_paragraphs(pages):
    """
    Reconstruct paragraphs across page boundaries.

    Example:

        page 3:
            3. Briefly stating...
            some text

        page 4:
            continuation of paragraph 3
            4. The appellant...

    becomes:

        paragraph 3:
            full text from page 3 + page 4

        paragraph 4:
            ...
    """

    # --------------------------------------------------------
    # Step 1:
    # Combine all pages into one document while remembering
    # page boundaries.
    # --------------------------------------------------------

    full_text_parts = []

    for page in pages:

        marker = f"\n\n__PAGE_{page['page']}__\n\n"

        full_text_parts.append(marker)
        full_text_parts.append(page["text"])

    full_text = "".join(full_text_parts)

    # --------------------------------------------------------
    # Step 2:
    # Find paragraph candidates.
    # --------------------------------------------------------

    candidates = detect_paragraph_starts(full_text)

    if not candidates:
        return []

    # --------------------------------------------------------
    # Step 3:
    # We cannot blindly apply sequential filtering globally
    # because some pages may contain missing OCR text.
    #
    # Instead, find the first genuine "1."
    # and then follow the sequence.
    # --------------------------------------------------------

    first_one = None

    for candidate in candidates:

        if candidate["number"] == 1:
            first_one = candidate
            break

    if first_one is None:
        print("WARNING: Could not find paragraph 1.")
        return []

    selected = [first_one]
    expected = 2

    for candidate in candidates:

        if candidate["position"] <= first_one["position"]:
            continue

        number = candidate["number"]

        if number == expected:
            selected.append(candidate)
            expected += 1

    # --------------------------------------------------------
    # Step 4:
    # Extract text between consecutive paragraph starts.
    # --------------------------------------------------------

    paragraphs = []

    for i, start in enumerate(selected):

        start_pos = start["position"]

        if i + 1 < len(selected):
            end_pos = selected[i + 1]["position"]
        else:
            end_pos = len(full_text)

        raw_text = full_text[start_pos:end_pos]

        # ----------------------------------------------------
        # Determine pages touched by paragraph.
        # ----------------------------------------------------

        page_numbers = [
            int(x)
            for x in re.findall(
                r"__PAGE_(\d+)__",
                raw_text
            )
        ]

        # Remove page markers.
        raw_text = re.sub(
            r"__PAGE_\d+__",
            " ",
            raw_text
        )

        # ----------------------------------------------------
        # Remove paragraph number itself.
        # ----------------------------------------------------

        raw_text = re.sub(
            rf"^\s*{start['number']}\.\s+",
            "",
            raw_text,
            count=1
        )

        text = clean_paragraph(raw_text)

        if not text:
            continue

        paragraphs.append({
            "paragraph_no": start["number"],
            "text": text,
            "pages": sorted(set(page_numbers)),
            "page_start": min(page_numbers) if page_numbers else None,
            "page_end": max(page_numbers) if page_numbers else None
        })

    return paragraphs


# ============================================================
# SANITY CHECK
# ============================================================

def validate_paragraphs(paragraphs, case_id):

    numbers = [
        p["paragraph_no"]
        for p in paragraphs
    ]

    print()
    print("=" * 70)
    print(f"CASE: {case_id}")
    print("=" * 70)

    if not numbers:
        print("ERROR: No paragraphs detected.")
        return False

    expected = list(
        range(1, numbers[-1] + 1)
    )

    if numbers == expected:

        print(
            f"✓ Sequential paragraphs: "
            f"1 → {numbers[-1]}"
        )

    else:

        print("⚠ Paragraph sequence problem")

        for i, (actual, exp) in enumerate(
            zip(numbers, expected)
        ):

            if actual != exp:

                print(
                    f"Expected {exp}, "
                    f"found {actual} "
                    f"at index {i}"
                )

                break

    print(
        f"Paragraphs extracted: {len(paragraphs)}"
    )

    return numbers == expected


# ============================================================
# PROCESS ONE CASE
# ============================================================

def process_case(case_dir):

    case_id = case_dir.name

    pages = read_pages(case_dir)

    if not pages:
        print(
            f"WARNING: No pages found for {case_id}"
        )
        return None

    paragraphs = reconstruct_paragraphs(pages)

    validate_paragraphs(
        paragraphs,
        case_id
    )

    return {
        "case_id": case_id,
        "total_pages": len(pages),
        "total_paragraphs": len(paragraphs),
        "paragraphs": paragraphs
    }


# ============================================================
# MAIN
# ============================================================

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    case_dirs = [
        p for p in DATA_DIR.iterdir()
        if p.is_dir()
    ]

    if not case_dirs:

        print(
            f"No case directories found inside "
            f"{DATA_DIR}"
        )

        return

    all_results = []

    for case_dir in sorted(case_dirs):

        result = process_case(case_dir)

        if result is None:
            continue

        all_results.append(result)

        output_file = (
            OUTPUT_DIR /
            f"{case_dir.name}.json"
        )

        with open(
            output_file,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                result,
                f,
                ensure_ascii=False,
                indent=2
            )

        print(
            f"Saved → {output_file}"
        )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)

    for result in all_results:

        print(
            f"{result['case_id']}: "
            f"{result['total_paragraphs']} paragraphs, "
            f"{result['total_pages']} pages"
        )


if __name__ == "__main__":
    main()