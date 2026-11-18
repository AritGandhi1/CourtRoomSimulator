"""Phase 2: connect the simulator to the legal knowledge base (fixes A2, A11, C2, C3).

Two retrievers share one interface, `search(query, k) -> List[Precedent]`:

- ChromaRetriever reads the team's ChromaDB (`chroma_db/`, collection `legal_corpus`,
  all-MiniLM-L6-v2 embeddings, built by build_vector_store.py). Needs the RAG packages
  (`uv sync`) and the folder on disk.
- LocalRetriever searches knowledge_base/supplementary_authorities.json with TF-IDF. It
  needs nothing installed and covers the IT Act / Evidence Act gap in the Chroma corpus.

get_retriever() uses both when ChromaDB is available and the local one otherwise, so the
simulator always runs.
"""

import json
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

from src.simulator.dispute_schema import FictionalDispute, Precedent

ROOT = Path(__file__).resolve().parents[2]
SUPPLEMENTARY = ROOT / "knowledge_base" / "supplementary_authorities.json"
DEFAULT_CHROMA_DIR = ROOT / "chroma_db"

_STOP = set("""a an the of to in on for by or and is are be was were with without from as at that this it its any
such which who whom whose shall may must not no if than then there their his her he she they them under into
other person persons""".split())


def _tokens(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        if w in _STOP or len(w) < 3:
            continue
        # light stemming so "downloads"/"downloading" meet "download"
        for suffix in ("ing", "ed", "es", "s"):
            if w.endswith(suffix) and len(w) - len(suffix) >= 4:
                w = w[: -len(suffix)]
                break
        out.append(w)
    return out


class LocalRetriever:
    name = "local TF-IDF (knowledge_base/supplementary_authorities.json)"
    # TF-IDF cosine runs lower than embedding similarity; scale it onto a comparable 0..1 range
    SCALE = 1.5

    def __init__(self, path: Path = SUPPLEMENTARY, docs: Optional[List[Dict]] = None, name: Optional[str] = None,
                 source: str = "local"):
        if docs is None:
            with Path(path).open(encoding="utf-8") as fh:
                docs = json.load(fh)["authorities"]
        self.docs = docs
        self.source = source
        if name:
            self.name = name
        self.doc_tokens = [_tokens(f"{d['act']} {d['section']} {d['text']}") for d in self.docs]
        df = Counter()
        for toks in self.doc_tokens:
            df.update(set(toks))
        n = len(self.docs)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1.0 for t, c in df.items()}
        self.vectors = [self._vec(toks) for toks in self.doc_tokens]

    def _vec(self, toks: List[str]) -> Dict[str, float]:
        tf = Counter(toks)
        v = {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def search(self, query: str, k: int = 3) -> List[Precedent]:
        q = self._vec(_tokens(query))
        scored = []
        for doc, vec in zip(self.docs, self.vectors):
            cos = sum(w * vec.get(t, 0.0) for t, w in q.items())
            scored.append((cos, doc))
        scored.sort(key=lambda x: -x[0])
        out = []
        for cos, doc in scored[:k]:
            is_case = doc["kind"] in ("case", "fictional_case")
            citation = doc["section"] if is_case else f"{doc['section']}, {doc['act']}"
            out.append(Precedent(id=doc["id"], title=f"{doc['act']} - {doc['section']}", kind=doc["kind"],
                                 citation=citation, text=doc["text"], relevance=round(min(1.0, cos * self.SCALE), 3),
                                 source=self.source, favours=doc.get("favours"), elements=list(doc.get("elements", []))))
        return out


class ChromaRetriever:
    name = "ChromaDB legal_corpus"

    def __init__(self, persist_dir: Path = DEFAULT_CHROMA_DIR):
        # Imported lazily so the simulator runs without the RAG packages installed
        from langchain_chroma import Chroma
        from langchain_huggingface import HuggingFaceEmbeddings

        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        self.store = Chroma(collection_name="legal_corpus", embedding_function=embeddings,
                            persist_directory=str(persist_dir))
        self.name = f"ChromaDB legal_corpus at {persist_dir}"

    def search(self, query: str, k: int = 3) -> List[Precedent]:
        out = []
        for doc, score in self.store.similarity_search_with_relevance_scores(query, k=k):
            meta = doc.metadata or {}
            if meta.get("authority_id"):  # one of our supplementary summaries, already in the local file
                kind = "statute" if "act_name" in meta else "case"
                citation = f"{meta.get('section', '')}, {meta['act_name']}" if kind == "statute" else meta.get("case_id", "")
                pid = meta["authority_id"]
            elif "act_name" in meta:
                kind, citation = "statute", f"{meta.get('section', '')}, {meta['act_name']}"
                pid = f"chroma:{meta['act_name']}:{meta.get('section', '')}"
            else:
                kind = "case"
                citation = _case_citation(meta, doc.page_content)
                pid = f"chroma:{meta.get('case_id', '?')}:{meta.get('paragraph_start')}"
            out.append(Precedent(id=pid, title=citation, kind=kind, citation=citation, text=doc.page_content[:600],
                                 relevance=round(max(0.0, min(1.0, float(score))), 3), source="chroma"))
        return out


_CASE_TITLE = re.compile(r"\b([A-Z][A-Z .,&'\-]{3,80}?\s+v(?:s)?\.?\s+[A-Z][A-Z0-9 .,&()'\-]{2,80}?)(?=\s*(?:\[|\d|$|[a-z]))")


def _case_citation(meta: Dict, text: str) -> str:
    """Readable citation for a Supreme Court paragraph: the case title if the text carries it."""
    m = _CASE_TITLE.search(text or "")
    year = meta.get("year") or "?"
    paras = f"paras {meta.get('paragraph_start')}-{meta.get('paragraph_end')}"
    if m:
        return f"{m.group(1).strip().title()} ({year}), Supreme Court, {paras}"
    return f"SC case {meta.get('case_id', '?')} ({year}), {paras}"


class ChromaKeywordRetriever:
    """Searches the team's ChromaDB without any extra packages.

    ChromaDB stores every chunk's text in SQLite together with an FTS5 full-text index
    (`embedding_fulltext_search`). This retriever runs a keyword (BM25) search on that index,
    then scores each candidate by how much of the query it covers. It finds the same documents
    the vector search would look in, but by words rather than by meaning, so use ChromaRetriever
    (embeddings) when the RAG packages are installed.
    """

    # Keyword coverage of a long paragraph is easy to get, so it is discounted to stay comparable
    # with the TF-IDF and embedding scores of the other sources
    SCALE = 0.8

    def __init__(self, db_dir: Path, candidates: int = 25):
        import sqlite3
        self.db_path = Path(db_dir) / "chroma.sqlite3"
        uri = "file:" + self.db_path.resolve().as_posix() + "?mode=ro"
        self.conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
        self.conn.execute("select rowid from embedding_fulltext_search limit 1").fetchone()  # fails fast if no index
        self.candidates = candidates
        self.name = f"ChromaDB legal_corpus at {db_dir} (keyword search)"
        self._cache: Dict = {}

    def _meta(self, rowid: int) -> Dict:
        meta = {}
        for key, sv, iv in self.conn.execute(
                "select key, string_value, int_value from embedding_metadata where id = ?", (rowid,)):
            meta[key] = sv if sv is not None else iv
        return meta

    def search(self, query: str, k: int = 3) -> List[Precedent]:
        key = (query, k)
        if key in self._cache:
            return self._cache[key]
        terms = list(dict.fromkeys(t for t in _tokens(query) if len(t) >= 4))
        if not terms:
            return []
        match = " OR ".join('"' + t.replace('"', "") + '"' for t in terms)
        rows = self.conn.execute(
            "select rowid from embedding_fulltext_search where embedding_fulltext_search match ? "
            "order by bm25(embedding_fulltext_search) limit ?", (match, self.candidates)).fetchall()
        scored = []
        for (rowid,) in rows:
            meta = self._meta(rowid)
            text = meta.get("chroma:document", "") or ""
            doc_terms = set(_tokens(text))
            coverage = sum(1 for t in terms if t in doc_terms) / len(terms)
            scored.append((coverage, rowid, meta, text))
        scored.sort(key=lambda x: -x[0])
        out = []
        for coverage, rowid, meta, text in scored[:k]:
            if "act_name" in meta:
                kind, citation = "statute", f"{meta.get('section', '')}, {meta['act_name']}"
                pid = f"chroma:{meta['act_name']}:{meta.get('section', '')}"
            else:
                kind, citation = "case", _case_citation(meta, text)
                pid = f"chroma:{meta.get('case_id', '?')}:{meta.get('paragraph_start')}"
            out.append(Precedent(id=pid, title=citation, kind=kind, citation=citation, text=text[:600],
                                 relevance=round(min(1.0, coverage * self.SCALE), 3), source="chroma"))
        self._cache[key] = out
        return out


class HybridRetriever:
    def __init__(self, retrievers: List):
        self.retrievers = retrievers
        self.name = " + ".join(r.name for r in retrievers)

    def search(self, query: str, k: int = 3) -> List[Precedent]:
        merged: Dict[str, Precedent] = {}
        for r in self.retrievers:
            for p in r.search(query, k):
                if p.id not in merged or merged[p.id].relevance < p.relevance:
                    merged[p.id] = p
        return sorted(merged.values(), key=lambda p: -p.relevance)[:k]


def find_chroma_dir(path: Path) -> Optional[Path]:
    """The folder that actually holds chroma.sqlite3. Copying a chroma_db folder into another
    chroma_db folder is common, so one level of nesting is accepted."""
    for candidate in (path, path / "chroma_db"):
        if (candidate / "chroma.sqlite3").is_file():
            return candidate
    return None


def get_retriever(chroma_dir: Optional[str] = None, verbose: bool = True):
    """Hybrid retriever when ChromaDB can be opened, local-only otherwise.
    Vector search when the RAG packages are installed; otherwise keyword search on the same database."""
    local = LocalRetriever()
    given = Path(chroma_dir or os.environ.get("LEGAL_CHROMA_DIR", DEFAULT_CHROMA_DIR))
    path = find_chroma_dir(given)
    if path is None:
        if verbose:
            print(f"[KB] No ChromaDB (chroma.sqlite3) at {given}; using the local authorities file only.")
        return local
    try:
        chroma = ChromaRetriever(path)
        how = "vector search"
    except Exception as exc:  # missing packages, model download blocked, wrong collection...
        try:
            chroma = ChromaKeywordRetriever(path)
            how = f"keyword search (vector search unavailable: {type(exc).__name__})"
        except Exception as exc2:
            if verbose:
                print(f"[KB] Could not open ChromaDB at {path} ({type(exc2).__name__}: {exc2}); using local file only.")
            return local
    if verbose:
        print(f"[KB] Using ChromaDB at {path} ({how}) plus the local authorities file.")
    return HybridRetriever([chroma, local])


def case_retriever(dispute: FictionalDispute) -> Optional[LocalRetriever]:
    """The fictional setting rules and precedents written into the case file, as a searchable index."""
    if not dispute.case_authorities:
        return None
    return LocalRetriever(docs=dispute.case_authorities, name="case file's fictional rules and precedents", source="case")


def with_case_authorities(dispute: FictionalDispute, retriever):
    own = case_retriever(dispute)
    return HybridRetriever([retriever, own]) if own else retriever


CASE_AUTHORITIES_PER_ARGUMENT = 2  # the case's own fictional law is always considered, beside the general top k
MIN_CASE_RELEVANCE = 0.25


def retrieve_precedents(dispute: FictionalDispute, retriever, k: int = 3, verbose: bool = True):
    """A2: fill each argument's authorities from the knowledge base using its legal issue.
    The case's own fictional rules and precedents are searched alongside the general knowledge base."""
    own = case_retriever(dispute)
    for arg in dispute.arguments:
        # The legal issue finds the rule; the claim itself finds precedents on the facts (motive, credentials...)
        query = f"{arg.legal_issue} {arg.claim}".strip()
        # Top k from the general knowledge base (ChromaDB + local file), plus the case's own fictional
        # law, so a large real corpus cannot crowd out the rules of the fictional setting
        found = retriever.search(query, k)
        if own:
            ids = {p.id for p in found}
            found += [p for p in own.search(query, CASE_AUTHORITIES_PER_ARGUMENT)
                      if p.relevance >= MIN_CASE_RELEVANCE and p.id not in ids]
        arg.retrieved = sorted(found, key=lambda p: -p.relevance)
        arg.supported_by_precedents = [p.citation for p in arg.retrieved]
        if verbose:
            print(f"\nArgument [{arg.id}] query: '{query}'")
            for p in arg.retrieved:
                print(f"   {p.relevance:.2f}  [{p.kind}] {p.citation}")


def authorities_for(retriever, topic: str, k: int = 2) -> List[Precedent]:
    """Short helper used by the hearing, e.g. to cite the rule behind an objection."""
    return retriever.search(topic, k)
