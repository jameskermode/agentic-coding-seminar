# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo>=0.23.16",
#     "marimol==0.3.3",
#     "numpy",
#     "matplotlib",
# ]
# ///
"""Break the physics, recorded: the demo of ../demo.py with nothing running behind it, for a static web page.

    uv run python ../build_static.py          (records the checks, collects public/, exports the page)
    marimo run --sandbox demo_static.py       (the same notebook served locally)

The physics checks and the Claude Code runs shown here were recorded from the live demo: public/probe_N.json is the
output of probe.py with bug N planted (0: the correct code), public/bugN.jsonl a recorded Sonnet 5.5 run fixing it.
The layout cells are derived from ../demo.py; change the layout there first.
"""
import marimo

__generated_with = "0.23.16"
app = marimo.App(width="full", app_title="Break the physics")


@app.cell
def _():
    import html
    import json
    import sys
    import time
    import types

    import marimo as mo
    import marimol
    import matplotlib.pyplot as plt
    import numpy as np

    WASM = sys.platform == "emscripten"

    def asset_url(name):
        return str(mo.notebook_location() / "public" / name)

    def asset(name):
        """Text of a file in public/: fetched when the notebook runs in the browser, read from disk otherwise."""
        if WASM:
            from pyodide.http import open_url
            return open_url(asset_url(name)).read()
        return (mo.notebook_location() / "public" / name).read_text()

    views = types.ModuleType("views")                    # the live demo's drawing helpers, shipped as an asset
    views.__file__ = "views.py"
    exec(compile(asset("views.py.txt"), "views.py", "exec"), views.__dict__)
    BUGS = {int(k): v for k, v in json.loads(asset("bugs.json")).items()}
    PROBES = {n: json.loads(asset(f"probe_{n}.json")) for n in (0, *BUGS)}
    RUNS = {n: [json.loads(l) for l in asset(f"bug{n}.jsonl").splitlines() if l.strip()] for n in BUGS}
    return BUGS, PROBES, RUNS, asset_url, html, marimol, mo, np, plt, time, views


@app.cell
def _(mo):
    # bug: which recorded state is shown (0: the correct code).  last: what the most recent recorded run reported.
    get_bug, set_bug = mo.state(0)
    get_last, set_last = mo.state(None)
    return get_bug, get_last, set_bug, set_last


@app.cell
def _(mo):
    # One landscape iPad screen, no page scrolling: tighter page margins and cell spacing than marimo's defaults.
    # Heights that depend on the screen use vh, so the 11-inch and 13-inch iPad Pro both fit.
    _css = mo.Html(
        "<style>"
        "#App > div{padding:0 22px 6px !important}"
        "#App > div > div{padding-bottom:0 !important}"
        # marimo 0.26 wraps the page in display:contents divs, so the two rules above no longer reach the padded
        # containers; target their Tailwind classes instead (the page body and the cell column)
        "#App div[class~='xl:px-24']{padding:0 22px 6px !important}"
        "#App div[class~='m-auto'][class~='pb-24']{padding-bottom:0 !important}"
        ".marimo-cell .output-area > .output{margin:5px 0 !important}"
        ".marimo-cell h2,.marimo-cell h3{margin:0 !important}"
        ".marimo-cell button{white-space:nowrap}"
        ".bp-scroll{overflow-y:auto}"
        ".bp-step{white-space:nowrap}"
        ":root{--bp-panel:190px}"
        ".bp-panel{height:var(--bp-panel);box-sizing:border-box}"
        ".bp-light{padding:6px 12px;margin-bottom:6px}"
        ".bp-plot img{max-height:185px;width:auto}"
        "@media (max-height:800px){:root{--bp-panel:140px}.bp-light{padding:1px 12px;margin-bottom:4px}"
        ".bp-plot img{max-height:120px}}"
        "</style>")
    tabs = mo.ui.tabs({"Demo": "", "Does it need the checks?": ""})
    _note = mo.Html('<span style="font-size:13px;color:#666">Recorded on 1 Dec 2026 from real runs of the checks and of '
                    'Claude Code. <a style="text-decoration:underline" href="https://github.com/jameskermode/agentic-coding-seminar/tree/main/poster-demo">'
                    'Run it live</a></span>')
    mo.hstack([mo.md("## Break the physics"), tabs, _note, _css], justify="start", gap=2, align="center")
    return (tabs,)


@app.cell
def _(BUGS, mo, set_bug, set_last, tabs):
    mo.stop(tabs.value != "Demo")

    def _show(n):
        def go(_):
            set_last(None)
            set_bug(n)
        return go

    def _step(n, text):
        return mo.Html(f'<span class="bp-step"><b>{n}.</b> {text}</span>')

    # bound to a name the cell returns: a button nothing refers to is dropped, and its clicks with it
    bug_buttons = ([mo.ui.button(label=b["title"], on_click=_show(n), kind="danger") for n, b in BUGS.items()]
                   + [mo.ui.button(label="Reset", on_click=_show(0), kind="success")])
    fix_button = mo.ui.run_button(label="Ask Claude Code to fix it", kind="warn")
    mo.hstack(
        [_step(1, "Plant a bug:"), *bug_buttons, mo.Html('<span style="display:inline-block;width:18px"></span>'),
         _step(3, "Fix it:"), fix_button, mo.Html('<span style="font-size:13px;color:#666">(a recorded Sonnet 5.5 run)</span>')],
        justify="start", gap=0.6, align="center", wrap=True,
    )
    return bug_buttons, fix_button


@app.cell
def _(PROBES, get_bug, mo, time):
    planted = get_bug() or None
    with mo.status.spinner(title="Running the physics checks…"):
        time.sleep(1.2)                                  # the real checks take about 7 s; long enough to see them rerun
        probe = PROBES[planted or 0]
    return planted, probe


@app.cell
def _(BUGS, marimol, mo, np, planted, plt, probe, tabs, views):
    mo.stop(tabs.value != "Demo")
    _vh = "calc(100vh - 225px - var(--bp-panel))"                         # the viewer takes what the fixed rows leave
    _rows = views.lights(probe)

    def _light(r):
        col = views.C_OK if r["ok"] else views.C_BAD
        return (
            f'<div class="bp-light" style="display:flex;gap:12px;align-items:center;'
            f'border-radius:8px;border-left:10px solid {col};background:{"#e8f5e9" if r["ok"] else "#fdecea"}">'
            f'<div style="font-size:26px;color:{col};width:28px;text-align:center">{"✓" if r["ok"] else "✗"}</div>'
            f'<div><div style="font-size:15px"><span style="font-size:19px;font-weight:700;color:{col}">{r["name"]}</span>'
            f' &nbsp;{r["what"]}</div>'
            f'<div style="font-size:13px;color:#555;font-family:monospace">{r["text"]}</div></div></div>'
        )

    _status = (
        mo.md(f"**2. The physics checks.** Planted: **{BUGS[planted]["title"]}**. {BUGS[planted]["law"]}.") if planted
        else mo.md("**2. The physics checks.** The code is correct.")
    )
    _lights = mo.Html("".join(_light(r) for r in _rows))

    _rot_bad = not probe["checks"]["rotation"]["ok"] and probe.get("rotation")
    if _rot_bad:
        _viewer = marimol.view_structure(views.rotation_frames(probe), height=_vh, traj_fps=4, show_axes=True)
        _caption = mo.md("A 12-atom cluster, rotated as a rigid body. Its energy should not change. Play the frames.")
    else:
        _st = views.structure_with_arrows(probe)
        _viewer = (
            marimol.view_structure(_st, height=_vh, vector_width=0.09, structure_transparency=0.55, show_axes=True)
            if _st else mo.md("*The model could not be evaluated at all: see the checks.*")
        )
        _caption = mo.md(
            f'Force on each silicon atom: <span style="color:{views.C_MODEL};font-weight:700">blue</span> from the '
            f'model, <span style="color:{views.C_FD};font-weight:700">orange</span> from finite differences of the '
            "energy, drawn side by side. When the code is right each pair is parallel and equal."
        )

    _extra = []
    if _rot_bad:
        _fig, _ax = plt.subplots(figsize=(5.4, 1.75), dpi=110)
        _ax.plot(probe["rotation"]["angles_deg"], probe["rotation"]["energy"], "o-", color=views.C_BAD)
        _ax.set_xlabel("rotation angle (degrees)")
        _ax.set_ylabel("energy (arb. units)")
        _ax.set_title("Energy against rotation: should be flat", fontsize=9)
        _ax.tick_params(labelsize=8)
        _fig.tight_layout()
        _extra.append(mo.Html(f'<div class="bp-plot">{mo.as_html(_fig).text}</div>'))
    if not probe["checks"]["stress"]["ok"] and probe.get("virial_fd"):
        _vm, _vf = np.array(probe["virial_model"]), np.array(probe["virial_fd"])
        _row = lambda name, v: (f'<tr><td style="padding:1px 14px 1px 0">{name}</td>'
                                + "".join(f'<td style="padding:1px 14px;text-align:right;font-family:monospace">{v[a, a]:+.3f}</td>'
                                          for a in range(3)) + "</tr>")
        _extra.append(mo.Html(
            '<div style="font-size:15px"><b>Virial (eV)</b>: same size, opposite sign.<table style="margin:2px 0">'
            '<tr><td></td><td style="text-align:right;padding:0 14px">xx</td><td style="text-align:right;padding:0 14px">yy</td>'
            '<td style="text-align:right;padding:0 14px">zz</td></tr>'
            + _row("model", _vm) + _row("finite difference", _vf) + "</table></div>"))

    mo.hstack(
        [mo.vstack([_viewer, _caption]), mo.vstack([_status, _lights, *_extra])],
        widths=[1.15, 1], gap=1.5, align="start",
    )
    return


@app.cell
def _(RUNS, fix_button, get_bug, html, mo, set_bug, set_last, time):
    mo.stop(not fix_button.value)
    _bug = get_bug()
    mo.stop(not _bug, mo.callout(mo.md("Nothing to fix: plant a bug first."), kind="info"))

    _lines, _t0 = [], time.time()

    def _show():
        body = "".join(f'<div style="padding:2px 0">▸ {html.escape(l)}</div>' for l in _lines[-8:])
        mo.output.replace(mo.Html(
            f'<div class="bp-panel" style="background:#0f2a43;color:#e6eef6;border-radius:8px;padding:10px 16px;'
            f'font-family:monospace;font-size:13.5px;white-space:nowrap;overflow:hidden;display:flex;'
            f'flex-direction:column"><div style="font-weight:700;margin-bottom:6px;color:#9fc6ea">'
            f'Claude Code is working… {time.time() - _t0:.0f} s</div>'
            f'<div style="flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;'
            f'justify-content:flex-end">{body}</div></div>'))

    _show()
    _t, _result = 0.0, {}
    for _row in RUNS[_bug]:                               # the recorded stream, with its original pauses
        time.sleep(max(0.0, _row["t"] - _t))
        _t = _row["t"]
        _lines.extend(_row.get("lines") or [])
        if _row["event"].get("type") == "result":
            _result = _row["event"]
        _show()
    set_last({"seconds": _t, "turns": _result.get("num_turns"), "cost": _result.get("total_cost_usd"),
              "text": _result.get("result") or "", "lines": list(_lines)})
    mo.output.replace(None)                # the log now lives in the result panel below
    set_bug(0)                             # the recorded fix restored the original source
    return


@app.cell
def _(get_last, html, mo, tabs):
    mo.stop(tabs.value != "Demo")
    _last = get_last()
    mo.stop(_last is None)
    _log = mo.Html(
        '<div class="bp-scroll bp-panel" style="background:#0f2a43;color:#e6eef6;border-radius:8px;padding:10px 16px;'
        'font-family:monospace;font-size:13.5px">'
        '<div style="font-weight:700;margin-bottom:6px;color:#9fc6ea">What Claude Code did</div>'
        + "".join(f'<div style="padding:2px 0">▸ {html.escape(l)}</div>' for l in _last["lines"]) + "</div>")
    _head = (f"**Recorded run of Sonnet 5.5**: it stopped after {_last['seconds']:.0f} s"
             + (f", {_last['turns']} turns" if _last["turns"] else "")
             + (f", ${_last['cost']:.2f}" if _last["cost"] else "") + ".")
    _out = mo.callout(
        mo.md(f"{_head}\n\nAll three physics checks pass again. The probe and the test suite are unchanged, and the "
              f"source is back to the original, line for line.\n\n> {_last['text'].strip()[:600]}"),
        kind="success",
    )
    mo.hstack([_log, mo.Html(f'<div class="bp-scroll bp-panel">{_out.text}</div>')],
              widths=[1, 1], gap=1, align="start")
    return


@app.cell
def _(asset_url, mo, tabs):
    mo.stop(tabs.value == "Demo")
    mo.vstack([
        mo.md(
            "### Does the agent need the physics checks? 285 runs, four models, five bugs\n"
            "Each bar is the mean cost of one run. **Blue:** the agent is handed the failing physics check. "
            "**Orange:** it is told only the symptom a user would report. **Grey:** symptom only, and it never found "
            "out how to run code, so it mostly read the source."
        ),
        mo.image(src=asset_url("guards.png"), style={"width": "100%", "max-height": "calc(100vh - 330px)", "object-fit": "contain"}),
        mo.md(
            "With the checks every one of 100 runs fixed the bug. Without them, an agent that could run code still "
            "fixed 99 of 100, but at two to three times the cost (far more for the smallest model): it has to work "
            "out what to measure before it can measure it. Ten of the eleven failures are in the grey arm."
        ),
    ])
    return


if __name__ == "__main__":
    app.run()
