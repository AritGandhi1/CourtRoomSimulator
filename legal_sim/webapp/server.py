"""Courtroom web app for the legal simulator.

Run from the legal_sim folder:

    python webapp/server.py

then open http://127.0.0.1:8000 (the script opens it for you).
Add --lan to reach it from a phone on the same Wi-Fi (it prints the address to open).

Only the Python standard library is used, so nothing extra has to be installed.

What it does
------------
* GET  /                       the courtroom page (webapp/static/index.html)
* GET  /api/cases              the case files in cases/ (and cases/uploaded/)
* GET  /api/runs               finished runs that can be replayed
* GET  /api/show?run=<id>      one run turned into a "show": cast, phases, lines, beliefs
* POST /api/run                start main.py --skip-analysis on a case (uploaded JSON or a file name)
* GET  /api/run_status?id=<id> progress log of a run that is going on
* POST /api/cancel?id=<id>     stop a run

Every run writes to its own folder outputs/webapp_runs/<id>/, so the normal outputs/ folder is
never overwritten. The run "latest" is the normal outputs/ folder (the last command-line run).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # the legal_sim folder (where main.py is)
STATIC = HERE / "static"
CASES = ROOT / "cases"
UPLOADS = CASES / "uploaded"
OUTPUTS = ROOT / "outputs"
RUNS = OUTPUTS / "webapp_runs"

HOST = os.environ.get("SIM_HOST", "127.0.0.1")
PORT = int(os.environ.get("SIM_PORT", "8000"))
if "--port" in sys.argv:
    PORT = int(sys.argv[sys.argv.index("--port") + 1])
if "--host" in sys.argv:
    HOST = sys.argv[sys.argv.index("--host") + 1]
if "--lan" in sys.argv:          # reachable from a phone on the same Wi-Fi
    HOST = "0.0.0.0"


def lan_ip() -> str:
    """The laptop's address on the local network (no packets are sent)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

# ---------------------------------------------------------------- running the simulator

JOBS: dict[str, dict] = {}          # run id -> {"proc", "log", "state", "started", ...}
JOBS_LOCK = threading.Lock()


def _safe_name(name: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(name).stem).strip("._") or "case"
    return stem[:60]


def _case_path(file_name: str) -> Path:
    """A case file chosen from the list. Only files inside cases/ are allowed."""
    for base in (CASES, UPLOADS):
        p = (base / Path(file_name).name).resolve()
        if p.is_file() and p.suffix.lower() == ".json" and base.resolve() in p.parents:
            return p
    raise ValueError(f"case file not found: {file_name}")


def _check_case(data) -> None:
    """The fields the simulator cannot run without, checked before main.py is started."""
    if not isinstance(data, dict):
        raise ValueError("the case file must be one JSON object")
    missing = [k for k in ("title", "parties", "facts", "witnesses", "evidence", "arguments", "claim") if k not in data]
    if missing:
        raise ValueError("the case file is missing: " + ", ".join(missing))
    for key in ("facts", "witnesses", "evidence", "arguments"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"'{key}' must be a non-empty list")


def start_run(body: dict) -> str:
    if body.get("case_json") is not None:
        data = body["case_json"]
        if isinstance(data, str):
            data = json.loads(data)
        _check_case(data)
        UPLOADS.mkdir(parents=True, exist_ok=True)
        case_file = UPLOADS / f"{_safe_name(body.get('upload_name') or data.get('id') or 'case')}.json"
        case_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        case_file = _case_path(body.get("case_file") or "novatech_leak.json")
        _check_case(json.loads(case_file.read_text(encoding="utf-8")))

    run_id = time.strftime("%Y%m%d-%H%M%S") + "_" + _safe_name(case_file.name)
    out_dir = RUNS / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    llm = body.get("llm") if body.get("llm") in ("auto", "ollama", "rule") else "rule"
    cmd = [sys.executable, "-u", str(ROOT / "main.py"), "--case", str(case_file), "--skip-analysis",
           "--llm", llm, "--out-dir", str(out_dir)]
    model = str(body.get("model") or "").strip()
    if model and llm != "rule":
        cmd += ["--model", model]
    if body.get("standard") in ("serious", "civil"):
        cmd += ["--standard", body["standard"]]
    if not body.get("chroma", True):
        cmd.append("--no-chroma")
    if body.get("episodes"):
        cmd += ["--episodes", str(int(body["episodes"]))]

    meta = {"id": run_id, "case_file": str(case_file), "command": cmd[2:], "started": time.time(),
            "llm": llm, "model": model}
    (out_dir / "webapp_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    proc = subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=env, text=True, encoding="utf-8", errors="replace", bufsize=1)
    job = {"proc": proc, "log": [], "state": "running", "started": time.time(), "out_dir": out_dir}
    with JOBS_LOCK:
        JOBS[run_id] = job

    def pump():
        for line in proc.stdout:
            job["log"].append(line.rstrip("\n"))
            if len(job["log"]) > 4000:
                del job["log"][:1000]
        code = proc.wait()
        ok = code == 0 and (out_dir / "run_audit.json").is_file()
        job["state"] = "done" if ok else ("cancelled" if job.get("cancelled") else "failed")
        job["code"] = code
        job["ended"] = time.time()

    threading.Thread(target=pump, daemon=True).start()
    return run_id


def run_status(run_id: str) -> dict:
    job = JOBS.get(run_id)
    if not job:
        if (RUNS / run_id / "run_audit.json").is_file():
            return {"id": run_id, "state": "done", "log": [], "elapsed": 0}
        raise KeyError(run_id)
    end = job.get("ended") or time.time()
    return {"id": run_id, "state": job["state"], "code": job.get("code"), "log": job["log"][-300:],
            "elapsed": round(end - job["started"], 1)}


def cancel_run(run_id: str) -> dict:
    job = JOBS.get(run_id)
    if job and job["state"] == "running":
        job["cancelled"] = True
        job["proc"].terminate()
    return {"ok": True}


# ---------------------------------------------------------------- turning a run into a show

BELIEF = re.compile(r"P\((\w+)\)\s*([\d.]+)%\s*(?:->|→)\s*([\d.]+)%")
FINDING = re.compile(r"\[(f_\w+)\]:\s*([\d.]+)%")
DECISION_ROW = re.compile(r"^\|\s*(\w+):\s.*\|\s*([\d.]+)%\s*\|\s*([A-Za-z][A-Za-z ]*?)\s*\|\s*$")
THRESHOLD = re.compile(r"Fact decisions \(threshold ([\d.]+)%\)")


def _run_dir(run_id: str) -> Path:
    if run_id in ("", "latest"):
        return OUTPUTS
    p = (RUNS / Path(run_id).name).resolve()
    if RUNS.resolve() not in p.parents:
        raise KeyError(run_id)
    return p


def _case_for_run(run_dir: Path, title: str) -> Path | None:
    meta = run_dir / "webapp_meta.json"
    if meta.is_file():
        p = Path(json.loads(meta.read_text(encoding="utf-8"))["case_file"])
        if p.is_file():
            return p
    log = run_dir / "end_to_end_log.md"
    if log.is_file():
        m = re.search(r"Case file:\s*`([^`]+)`", log.read_text(encoding="utf-8", errors="replace"))
        if m:
            for cand in (ROOT / m.group(1), CASES / Path(m.group(1)).name, Path(m.group(1))):
                if cand.is_file():
                    return cand
    for p in list(CASES.glob("*.json")) + list(UPLOADS.glob("*.json")):  # fall back to the case title
        try:
            if json.loads(p.read_text(encoding="utf-8")).get("title") == title:
                return p
        except Exception:
            pass
    return None


def _seat(role: str, speaker: str) -> str:
    r = role.lower()
    if r == "system":
        return "clerk"
    if "judge" in r:
        return "judge"
    if "counsel for the plaintiff" in r or "plaintiff" in r and "counsel" in r:
        return "plaintiff"
    if "counsel for the defendant" in r or "defen" in r and "counsel" in r:
        return "defence"
    if "investigat" in r or speaker.lower().startswith("inspector"):
        return "investigator"
    return "witness"


def build_show(run_id: str) -> dict:
    run_dir = _run_dir(run_id)
    audit_path = run_dir / "run_audit.json"
    if not audit_path.is_file():
        raise KeyError(run_id)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    hearing = audit.get("hearing", [])

    report = (run_dir / "pipeline_report.md")
    report_text = report.read_text(encoding="utf-8", errors="replace") if report.is_file() else ""
    title_line = (run_dir / "hearing_transcript.md")
    title = ""
    if title_line.is_file():
        first = title_line.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
        title = first[0].replace("# Hearing transcript:", "").strip() if first else ""

    case_path = _case_for_run(run_dir, title)
    case = json.loads(case_path.read_text(encoding="utf-8")) if case_path else {}
    title = case.get("title") or title or "Hearing"

    facts = [{"id": f["id"], "description": f.get("description", f["id"])} for f in case.get("facts", [])]
    fact_ids = {f["id"] for f in facts}

    # ---- lines, belief changes and phases
    lines, phases = [], []
    beliefs: dict[str, float] = {}
    initial: dict[str, float] = {}
    for i, h in enumerate(hearing):
        text = h.get("final") or h.get("draft") or ""
        changes = [{"fact": m.group(1), "from": float(m.group(2)), "to": float(m.group(3))}
                   for m in BELIEF.finditer(text)] if h.get("role") == "system" else []
        for c in changes:
            initial.setdefault(c["fact"], c["from"])
            beliefs[c["fact"]] = c["to"]
            if c["fact"] not in fact_ids:
                fact_ids.add(c["fact"])
                facts.append({"id": c["fact"], "description": c["fact"]})
        kind = "note" if h.get("role") == "system" else "speech"
        tag = ""
        low = text.lower()
        if kind == "note":
            if " admitted" in low:
                tag = "admitted"
            elif "excluded" in low:
                tag = "excluded"
            elif "impeached" in low:
                tag = "impeached"
            elif "re-planning" in low:
                tag = "replan"
            elif "minimax" in low:
                tag = "minimax"
            elif "withdrawn" in low:
                tag = "withdrawn"
            elif changes:
                tag = "belief"
        elif low.startswith("objection") or "i object" in low:
            tag = "objection"
        elif "sustain" in low:
            tag = "ruling"
        phase = h.get("phase") or ""
        if not phases or phases[-1]["name"] != phase:
            phases.append({"name": phase, "start": len(lines)})
        lines.append({"i": len(lines), "phase": phase, "speaker": h.get("speaker", ""), "role": h.get("role", ""),
                      "seat": _seat(h.get("role", ""), h.get("speaker", "")), "text": text,
                      "cites": h.get("cites") or [], "via_llm": bool(h.get("via_llm")), "kind": kind,
                      "draft": h.get("draft") or "", "rejected": list(dict.fromkeys(h.get("rejected") or [])),
                      "tag": tag, "changes": changes})
    for p, nxt in zip(phases, phases[1:] + [None]):
        p["end"] = (nxt["start"] if nxt else len(lines)) - 1

    # ---- final numbers: judgment findings, then the step-10 table
    final, decisions = {}, {}
    for line in reversed(lines):
        if line["seat"] == "judge" and "Findings" in line["text"]:
            final = {m.group(1): float(m.group(2)) for m in FINDING.finditer(line["text"])}
            break
    for row in report_text.splitlines():
        m = DECISION_ROW.match(row.strip())
        if m and (m.group(1) in fact_ids or m.group(1).startswith("f_")):
            final.setdefault(m.group(1), float(m.group(2)))
            decisions[m.group(1)] = m.group(3)
    tm = THRESHOLD.search(report_text)
    threshold = float(tm.group(1)) if tm else 70.0
    om = re.search(r"\*\*Outcome:\s*(.+?)\*\*", report_text)
    outcome = om.group(1).strip().rstrip(".") if om else ""
    for f in facts:  # a fact no evidence touched starts where it ends
        initial.setdefault(f["id"], final.get(f["id"], 50.0))

    # ---- cast: everyone who speaks, plus the parties who sit at the tables
    cast, seen = [], set()
    witnesses = {w.get("name"): w for w in case.get("witnesses", [])}
    for line in lines:
        name = line["speaker"]
        if name in seen:
            continue
        seen.add(name)
        w = witnesses.get(name, {})
        cast.append({"name": name, "role": line["role"], "seat": line["seat"],
                     "side": w.get("side") or {"plaintiff": "Plaintiff", "defence": "Defendant"}.get(line["seat"], ""),
                     "statement": w.get("statement", ""), "reliability": w.get("reliability_score"),
                     "bias": w.get("bias_score"), "voice": w.get("voice") or w.get("gender") or ""})
    for w in case.get("witnesses", []):
        if w.get("name") not in seen:
            cast.append({"name": w.get("name"), "role": "witness (not called)", "seat": "gallery",
                         "side": w.get("side", ""), "statement": w.get("statement", ""),
                         "reliability": w.get("reliability_score"), "bias": w.get("bias_score"),
                         "absent": True, "voice": w.get("voice") or w.get("gender") or ""})

    # links actually used in the run (step 3 may change the case file's links)
    used_links, link_info = {}, {}
    m3 = re.search(r"## Step 3\..*?(?=\n## Step 4\.)", report_text, re.S)
    if m3:
        for m in re.finditer(r"^\|\s*(\w+)\s*\|\s*([\w-]+)\s*/\s*([\w-]+)\s*\|([^|]*)\|\s*([^|]*?)\s*\|", m3.group(0), re.M):
            used_links[m.group(1)] = (None if m.group(2) == "-" else m.group(2), None if m.group(3) == "-" else m.group(3))
            link_info[m.group(1)] = {"proposed_by": m.group(4).strip(), "same": m.group(5).strip().lower().startswith("y")}
    wit_by_id = {w.get("id"): w for w in case.get("witnesses", [])}
    evidence = []
    for e in case.get("evidence", []):
        sup, con = used_links.get(e["id"], (e.get("supports_fact"), e.get("contradicts_fact")))
        li = link_info.get(e["id"], {})
        src = wit_by_id.get(e.get("source_witness_id"), {})
        evidence.append({"id": e["id"], "type": e.get("type", ""), "description": e.get("description", ""),
                         "offered_by": e.get("offered_by", ""), "supports": sup, "contradicts": con,
                         "link_by": li.get("proposed_by"), "link_same": li.get("same", True),
                         "authenticity": e.get("authenticity_score"), "persuasiveness": e.get("persuasiveness_score"),
                         "source_witness": src.get("name"), "event_time": e.get("event_time"),
                         "location": e.get("location"), "subject": e.get("subject"),
                         "days_old": e.get("time_elapsed_days")})
    authorities = [{"id": a["id"], "title": a.get("section") or a["id"], "text": a.get("text", ""),
                    "source": a.get("act", ""), "favours": a.get("favours"), "elements": a.get("elements") or []}
                   for a in case.get("setting_rules", []) + case.get("precedents", [])]
    law = {}
    m5 = re.search(r"## Step 5\..*?(?=\n## Step 6\.)", report_text, re.S)
    if m5:
        for m in re.finditer(r"^\|\s*([pd]\d+)\s*\|\s*([^|]+?)\s*\|\s*([\d.]+)%\s*\|\s*([^|]*?)\s*\|", m5.group(0), re.M):
            law[m.group(1)] = {"authority": m.group(2), "certainty": float(m.group(3)),
                               "counters": [x.strip() for x in m.group(4).split(",") if x.strip() not in ("", "-")]}
    arguments = [{"id": a["id"], "side": a.get("side", ""), "claim": a.get("claim", ""),
                  "evidence": a.get("supported_by_evidence_ids") or [], "facts": a.get("fact_ids") or [],
                  "legal_issue": a.get("legal_issue", ""), **law.get(a["id"], {})} for a in case.get("arguments", [])]
    for c in cast:  # extra witness details for the person cards
        w = witnesses.get(c["name"])
        if w:
            c["hidden_knowledge"] = w.get("hidden_knowledge", "")
            c["concessions"] = [{"trigger": x.get("trigger"), "evidence": x.get("evidence_id"), "text": x.get("text")}
                                for x in (w.get("concessions") or [])]
            c["exhibits"] = [e["id"] for e in case.get("evidence", []) if e.get("source_witness_id") == w.get("id")]

    meta_file = run_dir / "webapp_meta.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.is_file() else {}
    steps = parse_steps(report_text)
    rulings = {}
    for st in steps:
        if st["number"] == 4:
            for m in re.finditer(r"^\|\s*(\w+)\s*\|\s*(ADMITTED|EXCLUDED[^|]*?)\s*\|", st["markdown"], re.M):
                rulings[m.group(1)] = m.group(2).strip()
    exclusive = []
    for st in steps:
        if st["number"] == 2:
            for m in re.finditer(r"(\w+) = ([\w, ]+)", st["markdown"]):
                exclusive.append({"group": m.group(1), "facts": [x.strip() for x in m.group(2).split(",")]})
    return {"steps": steps, "rulings": rulings, "exclusive": exclusive,
            "run": run_id or "latest", "title": title, "background": case.get("background_facts", ""),
            "parties": case.get("parties", {}), "claim": case.get("claim", ""), "facts": facts,
            "initial": initial, "final": final, "decisions": decisions, "threshold": threshold,
            "outcome": outcome, "phases": phases, "lines": lines, "cast": cast, "evidence": evidence,
            "authorities": authorities, "arguments": arguments, "llm": audit.get("llm"),
            "knowledge_base": audit.get("knowledge_base"), "meta": meta,
            "case_file": case_path.name if case_path else None}


def parse_steps(report_text: str) -> list:
    """The 11 steps of pipeline_report.md, each with its own markdown."""
    steps, cur = [], None
    for line in report_text.splitlines():
        m = re.match(r"^## Step (\d+)\.\s*(.+)$", line)
        if m:
            cur = {"number": int(m.group(1)), "title": m.group(2).strip(), "lines": []}
            steps.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    for st in steps:
        st["markdown"] = "\n".join(st.pop("lines")).strip()
    return steps


def list_runs() -> list:
    runs = []
    if (OUTPUTS / "run_audit.json").is_file():
        runs.append({"id": "latest", "label": "Last command-line run (outputs/)",
                     "time": (OUTPUTS / "run_audit.json").stat().st_mtime})
    if RUNS.is_dir():
        for d in RUNS.iterdir():
            if (d / "run_audit.json").is_file():
                runs.append({"id": d.name, "label": d.name, "time": (d / "run_audit.json").stat().st_mtime})
    return sorted(runs, key=lambda r: -r["time"])


def list_cases() -> list:
    out = []
    for base, tag in ((CASES, ""), (UPLOADS, "uploaded")):
        if not base.is_dir():
            continue
        for p in sorted(base.glob("*.json")):
            try:
                title = json.loads(p.read_text(encoding="utf-8")).get("title", p.stem)
            except Exception:
                title = p.stem + " (cannot be read)"
            out.append({"file": p.name, "title": title, "uploaded": bool(tag)})
    return out


# ---------------------------------------------------------------- HTTP

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(STATIC), **kw)

    def log_message(self, fmt, *args):  # keep the console quiet apart from errors
        if not str(args[1] if len(args) > 1 else "").startswith(("2", "3")):
            sys.stderr.write("[web] " + fmt % args + "\n")

    def _json(self, data, status=HTTPStatus.OK):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def end_headers(self):
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/cases":
                return self._json(list_cases())
            if url.path == "/api/runs":
                return self._json(list_runs())
            if url.path == "/api/show":
                return self._json(build_show(q.get("run", "latest")))
            if url.path == "/api/run_status":
                return self._json(run_status(q.get("id", "")))
            if url.path == "/api/case":
                p = _case_path(q.get("file", ""))
                return self._json(json.loads(p.read_text(encoding="utf-8")))
        except KeyError as exc:
            return self._json({"error": f"not found: {exc}"}, HTTPStatus.NOT_FOUND)
        except Exception as exc:  # report the problem to the page instead of crashing
            return self._json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)
        if url.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}") if length else {}
            if url.path == "/api/run":
                return self._json({"id": start_run(body)})
            if url.path == "/api/cancel":
                return self._json(cancel_run(q.get("id", "")))
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            return self._json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)
        return self._json({"error": "unknown endpoint"}, HTTPStatus.NOT_FOUND)


def open_browser(url: str) -> None:
    """On Windows open Microsoft Edge (it has the natural voices); elsewhere the default browser."""
    if sys.platform == "win32" and "--default-browser" not in sys.argv:
        for exe in (Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
                    Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe"):
            if exe.is_file():
                try:
                    subprocess.Popen([str(exe), url])
                    return
                except OSError:
                    break
    webbrowser.open(url)


def main():
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as exc:
        sys.exit(f"Port {PORT} is busy ({exc}). Start with another port, for example: python webapp/server.py --port 8010")
    url = f"http://{'127.0.0.1' if HOST == '0.0.0.0' else HOST}:{PORT}/"
    print(f"Courtroom app running at {url}  (press Ctrl+C to stop)")
    if HOST == "0.0.0.0":
        print(f"On your phone (same Wi-Fi) open http://{lan_ip()}:{PORT}/")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: open_browser(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        for job in JOBS.values():
            if job["state"] == "running":
                job["proc"].terminate()
        server.server_close()


if __name__ == "__main__":
    main()
