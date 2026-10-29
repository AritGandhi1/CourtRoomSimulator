# Instructions for GitHub Copilot

## Context
We have updated our Statutory Corpus in the Legal AI project. Instead of relying on brittle scraped `.txt` files, the user has downloaded official, government-amended `.pdf` files into the `bare_acts/` directories.

## Task
Please update `src/utils/rag_loaders.py`. Specifically, rewrite the `StatutoryCorpusLoader` class and its helper functions so that it:
1. Searches for `**/*.pdf` instead of `**/*.txt` in the `bare_acts` directory.
2. Uses `langchain_community.document_loaders.PyPDFLoader` (or `pdfplumber` / `PyMuPDFLoader` if preferred) to extract the text from the PDFs.
3. Passes the extracted text from the PDF into the existing `_section_documents()` generator.
4. **Crucial**: Keep the exact same `_SECTION_HEADING` regex, section-chunking logic, and metadata formatting (attaching `act_name`, `section`, and `domain`) as the original implementation. Do not change the chunking logic; just change the file-reading mechanism.

After you provide the updated code, please remind the user what `pip` or `uv` command they need to run to install the necessary PDF dependencies (e.g., `pypdf` or `pymupdf`).

##
