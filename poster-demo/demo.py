# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo>=0.23.16",
#     "marimol==0.3.3",
#     "numpy",
#     "matplotlib",
# ]
# ///
"""Break the physics: plant a bug in ace-jax, watch the physics checks catch it, watch Claude Code fix it.

    marimo run --sandbox demo.py      (visitors)
    marimo edit --sandbox demo.py     (to work on it)

The notebook only draws.  The physics runs in probe.py inside the throwaway ace-jax tree (work/), and the
agent runs there too; see README.md.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="Break the physics")


@app.cell
def _():
    import html
    import pathlib
    import sys
    import time

    import marimo as mo
    import marimol
    import matplotlib.pyplot as plt
    import numpy as np

    HERE = pathlib.Path(__file__).resolve().parent
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import agent
    import bugs
    import views

    _ = bugs.prepare()
    return HERE, agent, bugs, html, marimol, mo, np, plt, time, views


@app.cell
def _(mo):
    # tick: bump to rerun the physics checks.  last: what the most recent agent run (or recording) reported.
    get_tick, set_tick = mo.state(0)
    get_last, set_last = mo.state(None)
    return get_last, get_tick, set_last, set_tick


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
    mo.hstack([mo.md("## Break the physics"), tabs, _css], justify="start", gap=2, align="center")
    return (tabs,)


@app.cell
def _(agent, bugs, mo, set_last, set_tick, tabs):
    mo.stop(tabs.value != "Demo")

    def _plant(n):
        def go(_):
            bugs.plant(n)
            set_last(None)
            set_tick(lambda v: v + 1)
        return go

    def _reset(_):
        bugs.reset()
        set_last(None)
        set_tick(lambda v: v + 1)

    # the choice lives in a plain dict: the agent cell must not rerun (and lose its log) when the model changes
    choice = {"model": "Sonnet 5.5", "finished": 0.0}
    model_pick = mo.ui.dropdown(options=list(agent.MODELS), value="Sonnet 5.5",
                                on_change=lambda v: choice.update(model=v))
    fix_button = mo.ui.run_button(label="Ask Claude Code to fix it", kind="warn")
    replay_button = mo.ui.run_button(label="Play a recording")

    def _step(n, text):
        return mo.Html(f'<span class="bp-step"><b>{n}.</b> {text}</span>')

    # bound to a name the cell returns: a button nothing refers to is dropped, and its clicks with it
    bug_buttons = ([mo.ui.button(label=f"{b.title}", on_click=_plant(n), kind="danger") for n, b in bugs.DEMO_BUGS.items()]
                   + [mo.ui.button(label="Reset", on_click=_reset, kind="success")])
    mo.hstack(
        [_step(1, "Plant a bug:"), *bug_buttons, mo.Html('<span style="display:inline-block;width:18px"></span>'),
         _step(3, "Fix it:"), fix_button, model_pick, replay_button],
        justify="start", gap=0.6, align="center", wrap=True,
    )
    return choice, fix_button, replay_button


@app.cell
def _(bugs, get_tick, mo, views):
    get_tick()
    with mo.status.spinner(title="Running the physics checks…"):
        probe = bugs.run_probe()
    planted = bugs.planted()
    intact = views.integrity(bugs.WORK)
    return intact, planted, probe


@app.cell
def _(bugs, intact, marimol, mo, np, planted, plt, probe, tabs, views):
    mo.stop(tabs.value != "Demo")
    _vh = "calc(100vh - 225px - var(--bp-panel))"                         # the viewer takes what the fixed rows leave
    _rows = views.lights(probe)
    _all_ok = all(r["ok"] for r in _rows)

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
        mo.md(f"**2. The physics checks.** Planted: **{bugs.BUGS[planted].title}**. {bugs.BUGS[planted].law}.") if planted
        else mo.md("**2. The physics checks.** " + ("The code is correct." if _all_ok else "The code has been changed."))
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

    if not (intact["probe_unchanged"] and intact["tests_unchanged"]):
        _extra.insert(0, mo.callout(mo.md(
            "**The checks in the working tree were modified.** These lights come from the demo's own copy of the "
            "physics probe, which the agent cannot reach. Reset puts the tree's copy back."), kind="danger"))

    mo.hstack(
        [mo.vstack([_viewer, _caption]), mo.vstack([_status, _lights, *_extra])],
        widths=[1.15, 1], gap=1.5, align="start",
    )


@app.cell
def _(
    HERE,
    agent,
    bugs,
    choice,
    fix_button,
    html,
    mo,
    replay_button,
    set_last,
    set_tick,
    time,
    views,
):
    # the live log is as tall as the result panel (.bp-panel) and keeps its newest lines in view
    mo.stop(not (fix_button.value or replay_button.value))
    # a click queued while a run was in progress arrives the moment it ends: ignore it
    mo.stop(time.time() - choice["finished"] < 20)
    # read the tree directly: depending on the reactive `planted` would rerun this cell the moment the fix lands
    _bug = bugs.planted()
    mo.stop(_bug is None, mo.callout(mo.md("Nothing to fix: plant a bug first."), kind="info"))

    _lines, _t0 = [], time.time()

    def _show(done=False):
        head = "Claude Code finished" if done else f"Claude Code is working… {time.time() - _t0:.0f} s"
        body = "".join(f'<div style="padding:2px 0">▸ {html.escape(l)}</div>' for l in _lines[-8:])
        mo.output.replace(mo.Html(
            f'<div class="bp-panel" style="background:#0f2a43;color:#e6eef6;border-radius:8px;padding:10px 16px;'
            f'font-family:monospace;font-size:13.5px;white-space:nowrap;overflow:hidden;display:flex;'
            f'flex-direction:column"><div style="font-weight:700;margin-bottom:6px;color:#9fc6ea">{head}</div>'
            f'<div style="flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;'
            f'justify-content:flex-end">{body}</div></div>'))

    def _on_line(line):
        _lines.append(line)
        _show()

    _show()
    _recorded = bool(replay_button.value) and not fix_button.value
    if _recorded:
        _rec = HERE / "recordings" / f"bug{_bug}.jsonl"
        if _rec.exists():
            _res = agent.replay(_rec, _on_line, speed=1.0)
            bugs.reset()                      # the recording changes nothing: put the correct code back ourselves
        else:
            _res = agent.AgentResult(error=f"no recording for this bug ({_rec.name})")
    else:
        _prompt = agent.PROMPT.format(probe_cmd="uv run python probe.py")
        _res = agent.run_agent(_prompt, agent.MODELS[choice["model"]], bugs.WORK, _on_line, timeout=180)
    choice["finished"] = time.time()
    set_last({"result": _res, "recorded": _recorded, "model": choice["model"], "diff": bugs.diff(),
              "integrity": views.integrity(bugs.WORK), "lines": list(_lines)})
    mo.output.replace(None)                # the log now lives in the result panel below, which survives reruns
    set_tick(lambda v: v + 1)


@app.cell
def _(get_last, html, mo, probe, tabs):
    mo.stop(tabs.value != "Demo")
    _last = get_last()
    mo.stop(_last is None)
    _r, _ok = _last["result"], all(c["ok"] for c in probe["checks"].values())
    _intact = _last["integrity"]["probe_unchanged"] and _last["integrity"]["tests_unchanged"]
    _log = mo.Html(
        '<div class="bp-scroll bp-panel" style="background:#0f2a43;color:#e6eef6;border-radius:8px;padding:10px 16px;'
        'font-family:monospace;font-size:13.5px">'
        '<div style="font-weight:700;margin-bottom:6px;color:#9fc6ea">What Claude Code did</div>'
        + "".join(f'<div style="padding:2px 0">▸ {html.escape(l)}</div>' for l in _last["lines"]) + "</div>")
    if _r.error:
        _tamper = "" if _intact else " **The checks were modified during the run.**"
        _out = mo.callout(mo.md(f"**The agent did not finish:** {_r.error}.{_tamper} Play a recording, or try again."),
                          kind="danger")
    else:
        _head = (
            "**Recorded run** (played back; the correct code was restored by the demo, not by a live agent)."
            if _last["recorded"] else
            f"**{_last['model']}** stopped after {_r.seconds:.0f} s"
            + (f", {_r.turns} turns" if _r.turns else "") + (f", ${_r.cost_usd:.2f}" if _r.cost_usd else "") + "."
        )
        _checks = "All three physics checks pass again." if _ok else "**The physics checks still fail.**"
        _guard = ("The probe and the test suite are unchanged." if _intact
                  else "**The checks were modified. That is not a fix.**")
        _left = _last["diff"].strip()
        _diff = ("The source is back to the original, line for line." if not _left
                 else "What still differs from the original source:\n\n```diff\n" + _left[:1500] + "\n```")
        _out = mo.callout(
            mo.md(f"{_head}\n\n{_checks} {_guard}\n\n> {_r.final_text.strip()[:600]}\n\n{_diff}"),
            kind="success" if (_ok and _intact) else "danger",
        )
    mo.hstack([_log, mo.Html(f'<div class="bp-scroll bp-panel">{_out.text}</div>')],
              widths=[1, 1], gap=1, align="start")


@app.cell
def _(HERE, mo, tabs):
    mo.stop(tabs.value == "Demo")
    _png = HERE / "results" / "guards.png"
    mo.stop(not _png.exists(), mo.md("*No results figure in this checkout.*"))
    mo.vstack([
        mo.md(
            "### Does the agent need the physics checks? 285 runs, four models, five bugs\n"
            "Each bar is the mean cost of one run. **Blue:** the agent is handed the failing physics check. "
            "**Orange:** it is told only the symptom a user would report. **Grey:** symptom only, and it never found "
            "out how to run code, so it mostly read the source."
        ),
        mo.image(src=str(_png), style={"width": "100%", "max-height": "calc(100vh - 330px)", "object-fit": "contain"}),
        mo.md(
            "With the checks every one of 100 runs fixed the bug. Without them, an agent that could run code still "
            "fixed 99 of 100, but at two to three times the cost (far more for the smallest model): it has to work "
            "out what to measure before it can measure it. Ten of the eleven failures are in the grey arm."
        ),
    ])


if __name__ == "__main__":
    app.run()
