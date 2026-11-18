# Courtroom Simulator web app

A courtroom page for the legal simulator. You upload or pick a case JSON, the app runs
`main.py --skip-analysis`, and then the hearing plays in a drawn courtroom. Each person has
a portrait and their own voice, the speaker is lit by a lamp, the beliefs update live, and you
can open a live graph, click the phase timeline and play, pause or seek.

It uses only the Python standard library, so there is nothing to install.

## Run it (PowerShell)

```powershell
cd C:\Users\aritg\Downloads\legal_sim_from_server\legal_sim
python webapp\server.py
```

Microsoft Edge opens at http://127.0.0.1:8000. Press **Begin hearing**.
To stop the app, press `Ctrl+C` in the PowerShell window.

If port 8000 is busy:

```powershell
python webapp\server.py --port 8010
```

Then open http://127.0.0.1:8010 yourself.

## Voices

The voices come from the browser. **Use Microsoft Edge.** It has natural neural voices,
including Indian English ones (Neerja, Prabhat), and the app gives each person a different one.
Chrome works too, but it has fewer and more robotic voices.
Open **Cast & voices** to hear each voice, change it, or change pitch and speed. Your choices
are saved in the browser for that case.

## What is on the page

| Part | What it does |
|---|---|
| Courtroom | Judge at the bench, court clerk, witness box, investigator, both counsel, both parties and the waiting witnesses. The speaker's lamp switches on and the room dims around them. Click anyone to see who they are. |
| Caption | The line being spoken. The current sentence and word are highlighted. Exhibit and fact chips under it open a card. |
| Controls | Play/pause, previous/next line, previous/next phase, a seek bar, speed, voice on/off, read notes aloud, step-by-step mode, pause at each phase, sounds. |
| Phase timeline | One block per phase, with markers for exhibits admitted or excluded, witnesses impeached, and objections. Click to jump. |
| Live beliefs | The probability of each fact, with the change (▲/▼) when evidence is heard, and the proof threshold marked on each bar. |
| Live graph | Press **Live graph** or `G`. It shows one line per fact, drawn up to the current line. Hover to read values and click to jump. There is also a table view. |
| Transcript, Exhibits, Case | The full transcript (click a line to jump there), each exhibit's status as the hearing goes on, and the case summary. |

### The other tabs (top right)

The hearing keeps playing when you switch tabs. A small player bar at the top lets you pause or skip from any tab.

| Tab | What it shows |
|---|---|
| Explanations | For the current line, **why it happened**: which module produced it (CSP admissibility, minimax, planner, Bayesian update, RL investigator, LLM agents, judge), the numbers behind it, the grounded draft and any LLM rewordings that were rejected. There is also a list of every line with a one-line reason, and **the 11 steps** of the pipeline (from `pipeline_report.md`), which follow the current line. |
| Dispute graph | Exhibits → facts ← arguments → top legal authority, with live beliefs on the facts. Exhibits turn green when admitted and red when excluded, and the boxes mentioned in the current line glow. Click a box to highlight its links. |
| People & exhibits | A card per person (reliability, bias, statement, hidden knowledge, what they concede, impeachments so far, exhibits they are the source of). A card per exhibit (authenticity, persuasiveness, links, CSP ruling, how it moved the beliefs, which arguments use it). |

Keyboard shortcuts: `Space` play/pause, `←` `→` line, `Shift+←` `Shift+→` phase, `G` graph, `M` voice, `S` step mode.

## New hearing

Press **New hearing**, then pick a case from `cases\` or upload a `.json` file.
Choose **Rules only** for a fast run with no model. **Auto** uses Ollama if it is running.
Each run is saved in `outputs\webapp_runs\<time>_<case>\`, so `outputs\` itself is never
overwritten. Uploaded cases are saved in `cases\uploaded\`. Old runs can be replayed from the
**Replay** list. "Last command-line run" is whatever `main.py` last wrote to `outputs\`.

## Files

- `server.py`: the backend. It serves the page, starts `main.py` and turns `run_audit.json`, `pipeline_report.md` and the case file into one "show" (cast, phases, lines, belief changes).
- `static/index.html`, `style.css`: the page.
- `static/room.js`: the courtroom drawing, lamps and spotlight.
- `static/portraits.js`: the SVG portraits.
- `static/speech.js`: picks a voice for each person and speaks.
- `static/chart.js`: the live belief graph.
- `static/app.js`: playback, belief panel, timeline, transcript and dialogs.
- `static/pages.js`: the Explanations, Dispute graph and People & exhibits tabs.
