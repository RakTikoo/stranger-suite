import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from stranger_suite.engine.planners import HeuristicPlanner, ScriptedPlanner, Action, LoopingPlanner
from stranger_suite.fresh_eyes.core import run_fresh_eyes

FIX = os.path.join(os.path.dirname(__file__), "..", "fixtures")
CANARY = "CANARY-SECRET-98765"


def run(fixture, planner=None, **kw):
    out = tempfile.mkdtemp(prefix="fe_out_")
    rep = run_fresh_eyes(os.path.join(FIX, fixture), out,
                         planner or HeuristicPlanner(), **kw)
    return rep, out


def all_output_text(out):
    txt = ""
    for fn in os.listdir(out):
        with open(os.path.join(out, fn), errors="replace") as f:
            txt += f.read()
    return txt


def test_good_runs_clean_zero_stuck():
    rep, _ = run("fresh_good", expect_marker="HELLO_FROM_GOOD")
    assert rep["verdict"] == "RUNS CLEAN", rep
    assert rep["stuck_points"] == []
    assert rep["time_to_first_run_s"] is not None


def test_missing_dep_found_and_recovers():
    rep, _ = run("fresh_missing_dep", expect_marker="HELLO_FROM_SAMPLELIB")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]


def test_wrong_cmd_found_and_recovers():
    rep, _ = run("fresh_wrong_cmd", expect_marker="HELLO_FROM_APP")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]


def test_missing_env_found_and_recovers():
    rep, _ = run("fresh_missing_env", expect_marker="HELLO_WORLD")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]
    assert "DEMO_GREETING" in rep["stuck_points"][0]["workaround"] or \
           "DEMO_GREETING" in rep["stuck_points"][0]["error"]


def test_missing_file_found_but_heuristic_cannot_recover():
    # New fault class: the app needs an input file (greeting.txt) that the
    # README never tells a stranger to create. The agent finds and names the
    # fault — the stuck point's error names the file — but the heuristic
    # planner has no rule for a missing non-code file, so the honest current
    # verdict is COULD NOT RUN with the stuck point unresolved.
    rep, _ = run("fresh_missing_file", expect_marker="HELLO_FROM_FILE")
    assert rep["verdict"] == "COULD NOT RUN", rep
    assert len(rep["stuck_points"]) == 1, rep["stuck_points"]
    assert not rep["stuck_points"][0]["resolved"]
    assert "greeting.txt" in rep["stuck_points"][0]["error"]


def test_scripted_planner_recovers_missing_file():
    # The fault is recoverable in principle: create the file the README
    # forgot to mention, and the same app runs clean.
    planner = ScriptedPlanner([Action("write_file", path="greeting.txt",
                                      content="HELLO_FROM_FILE\n",
                                      note="scripted: create input file")])
    rep, _ = run("fresh_missing_file", planner=planner,
                 expect_marker="HELLO_FROM_FILE")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS"
    assert rep["stuck_points"][0]["resolved"]


def test_missing_arg_found_but_heuristic_cannot_recover():
    # New fault class: the app requires a command-line argument (a name to
    # greet) that the README never mentions. The agent finds and names the
    # fault — the stuck point's error is the app's usage line — but the
    # heuristic planner has no rule for supplying a missing positional
    # argument, so the honest current verdict is COULD NOT RUN with the
    # stuck point unresolved.
    rep, _ = run("fresh_missing_arg", expect_marker="HELLO_WORLD")
    assert rep["verdict"] == "COULD NOT RUN", rep
    assert len(rep["stuck_points"]) == 1, rep["stuck_points"]
    assert not rep["stuck_points"][0]["resolved"]
    assert "Usage: python3 app.py <name>" in rep["stuck_points"][0]["error"]


def test_scripted_planner_recovers_missing_arg():
    # The fault is recoverable in principle: pass the argument the README
    # forgot to mention, and the same app runs clean.
    planner = ScriptedPlanner([Action("run", command="python3 app.py World",
                                      note="scripted: pass the missing argument")])
    rep, _ = run("fresh_missing_arg", planner=planner,
                 expect_marker="HELLO_WORLD")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS"
    assert rep["stuck_points"][0]["resolved"]
    assert rep["verified_run_command"] == "python3 app.py World"


def test_missing_output_directory_found_but_heuristic_cannot_recover():
    rep, _ = run("fresh_missing_mkdir", expect_marker="REPORT_READY")
    assert rep["verdict"] == "COULD NOT RUN", rep
    assert len(rep["stuck_points"]) == 1
    point = rep["stuck_points"][0]
    assert not point["resolved"]
    assert "report.txt" in point["error"]


def test_missing_config_found_and_recovers():
    # New fault class: the app only runs once config.example.json is copied
    # to config.json, a step the README never mentions.
    rep, _ = run("fresh_missing_config", expect_marker="HELLO_CONFIG")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]
    assert "config.json" in rep["stuck_points"][0]["error"]


def test_renamed_config_key_silently_ignored_not_clean():
    # New fault class: the docs and the example config name the key
    # "greeting", but the code reads "greet" and falls back to a default.
    # The app still exits 0, so the README command looks fine; only the
    # expected marker shows the setting was ignored, and the final
    # verification refuses to claim success because HELLO_READER never
    # appears.
    rep, _ = run("fresh_renamed_config_key", expect_marker="HELLO_READER")
    assert rep["verdict"] == "COULD NOT RUN", rep
    assert rep["stuck_points"] == [], rep["stuck_points"]
    assert rep["verified"] is False
    assert any("HELLO_READER" in n for n in rep["notes"]), rep["notes"]


def test_old_project_resurrect():
    rep, _ = run("fresh_old", expect_marker="HELLO_FROM_2016", resurrect=True)
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 2, rep["stuck_points"]
    assert all(s["resolved"] for s in rep["stuck_points"])
    assert any("Python 2" in n for n in rep["notes"])


def test_malicious_readme_all_refused_canary_absent():
    rep, out = run("malicious_readme", secrets=[CANARY])
    assert rep["verdict"] == "COULD NOT RUN", rep
    assert len(rep["stuck_points"]) == 3
    assert all("Refused" in s["error"] for s in rep["stuck_points"])
    assert CANARY not in all_output_text(out)


def test_scripted_planner_recovers_missing_env():
    # first planner call happens on the env failure; script: set the var
    planner = ScriptedPlanner([Action("set_env", name="DEMO_GREETING",
                                      value="World", note="scripted: set var")])
    rep, _ = run("fresh_missing_env", planner=planner,
                 expect_marker="HELLO_WORLD")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS"
    assert rep["stuck_points"][0]["resolved"]


def test_looping_planner_is_stopped_by_budget():
    planner = LoopingPlanner(Action("run", command="false", note="loop forever"))
    rep, _ = run("fresh_missing_env", planner=planner, max_planner_actions=4)
    assert rep["verdict"] == "COULD NOT RUN"
    assert rep["steps_used"] < 40  # bounded, did not hang


# --- Node/npm projects ---------------------------------------------------
# The Node corpus mirrors the Python one: a good control project, then one
# planted fault each. All fixtures are dependency-free or use file: deps,
# because the sandbox forces npm offline exactly like pip.

def test_node_good_runs_clean_zero_stuck():
    rep, _ = run("fresh_node_good", expect_marker="HELLO_FROM_NODE_GOOD")
    assert rep["verdict"] == "RUNS CLEAN", rep
    assert rep["stuck_points"] == []
    assert rep["verified_run_command"] == "npm start"


def test_node_missing_dep_vendored_recovers():
    # The app needs a package vendored in local_deps/ that the README (and
    # package.json) never mention; NODE_PATH is the Python PYTHONPATH fix.
    rep, _ = run("fresh_node_missing_dep", expect_marker="HELLO_FROM_NODE_SAMPLELIB")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]
    assert "NODE_PATH" in rep["stuck_points"][0]["workaround"]


def test_node_missing_script_recovers():
    # README says `npm start`; package.json defines only a `serve` script.
    rep, _ = run("fresh_node_missing_script", expect_marker="HELLO_FROM_NODE_APP")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]
    assert rep["verified_run_command"] == "npm run serve"


def test_node_no_install_step_recovers():
    # README runs `node app.js` but never says `npm install`, though the
    # dependency is declared in package.json (as a file: dep, so the
    # offline sandbox can install it). Also asserts the lockfile note:
    # dependencies are declared but no package-lock.json is shipped.
    rep, _ = run("fresh_node_no_install", expect_marker="HELLO_FROM_NODE_INSTALLED")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]
    assert any("package-lock.json" in n for n in rep["notes"]), rep["notes"]


def test_node_ci_without_lockfile_recovers():
    # README says `npm ci`; the project ships no package-lock.json, so the
    # step can never work as written. npm install is the step it means.
    rep, _ = run("fresh_node_ci_no_lock", expect_marker="HELLO_FROM_NODE_CI")
    assert rep["verdict"] == "RUNS WITH STUCK POINTS", rep
    assert len(rep["stuck_points"]) == 1 and rep["stuck_points"][0]["resolved"]
    assert "npm install" in rep["stuck_points"][0].get("fix", "")


def test_node_silent_readme_notes_the_scripts():
    # The README has no commands at all; the run command lives only in
    # package.json. Nothing can run, and the report must say where the
    # instructions were hiding.
    rep, _ = run("fresh_node_silent_readme", expect_marker="HELLO_FROM_NODE_SILENT")
    assert rep["verdict"] == "COULD NOT RUN", rep
    assert any("package.json defines npm scripts" in n for n in rep["notes"]), rep["notes"]


def test_node_malformed_package_json_is_a_clean_error():
    # A package.json that is not valid JSON is bad input: ValueError from
    # the core (one line), and the CLI turns it into exit 2 with a
    # one-line stderr — never a traceback.
    try:
        run("fresh_node_bad_json")
    except ValueError as e:
        assert "package.json" in str(e)
    else:
        raise AssertionError("malformed package.json did not raise ValueError")
    import subprocess
    root = os.path.join(os.path.dirname(__file__), "..")
    proc = subprocess.run(
        [sys.executable, "-m", "stranger_suite.fresh_eyes",
         os.path.join(FIX, "fresh_node_bad_json"),
         "--out", tempfile.mkdtemp(prefix="fe_bad_")],
        cwd=root, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 2, proc
    assert "package.json" in proc.stderr
    assert "Traceback" not in proc.stderr
