# Graph-Based Test Selection and Navigation Reuse for Selenium Regression Testing

Code, test suites and experimental data for the Master of Computer Science dissertation

> **Design and Evaluation of a Graph-Based Test Selection and Navigation Algorithm in Selenium Tool Testing**
> Gunawathi D/O Subramaniam (MEC255025), Faculty of Computing, Universiti Teknologi Malaysia, 2026.
> Supervisor: Dr. Johanna Binti Ahmad.

The approach records a **UI state-transition graph** from the existing Selenium tests of a web application,
links every state and transition to the source files and executed lines that produce it, and uses the graph to

1. **select** the Selenium tests affected by a code change (Algorithm 1, `tools/selector.py`), and
2. **plan** the order of the selected tests so that they share one browser session and reuse navigation
   steps such as logging in (Algorithm 2, `tools/planner.py`).

## Repository structure

| Folder | Contents |
|---|---|
| `runners/` | The scripts that were run, in this order, from IDLE on the author's laptop. Each one writes the tools and tests it needs into `Documents\dissertation` and then runs a step of the experiment. |
| `tools/` | The prototype: recorder support, graph builder, artefact mapper, test selector, navigation planner, execution controller and experiment driver, plus the seeded faults (`mutants*.py`). |
| `tests/` | The Selenium test suites (pytest, Page Object pattern): Microblog (20 tests), Wagtail Bakery Demo (22), Baby Buddy (25). |
| `results/` | The measured data: `experiment_<app>.csv` (200 runs per application), the recorded graphs (`<app>_base/graph.json`, `graph.png`, `traces/`), the artefact maps and per-test coverage used by the baseline. |
| `analysis/` | `analyse_results.py`, which reproduces the tables, statistical tests and charts of Chapter 4 from the CSV files. |

## Subject applications

| Application | Source | Version used | Licence |
|---|---|---|---|
| Microblog (Flask) | https://github.com/miguelgrinberg/microblog | a975ef6 | MIT |
| Wagtail Bakery Demo (Django + Wagtail) | https://github.com/wagtail/bakerydemo | 890285b | BSD-style |
| Baby Buddy (Django) | https://github.com/babybuddy/babybuddy | 1638cfb | BSD 2-Clause |

The applications themselves are **not** included; the setup scripts in `runners/` download them and pin these versions.

## Configurations compared

| ID | Configuration |
|---|---|
| C1 | Retest-all, default order, a new browser per test |
| C2 | Change-based baseline: tests whose per-test coverage includes a changed file |
| C3 | Graph-based selection (Algorithm 1) |
| C4 | Graph-based selection + navigation reuse planning (Algorithm 2), one browser session |

Each application has 10 seeded faults; each configuration was run 5 times per fault (600 runs in total).

## Main results (all 600 runs)

| | Tests executed | TSR | Faults detected | Mean time | Time reduction vs C1 |
|---|---|---|---|---|---|
| C1 | 22.3 | 0% | 100% | 118.7 s | – |
| C2 | 12.1 | 45.5% | 100% | 70.2 s | 40.9% |
| C3 | 7.2 | 68.2% | 100% | 50.1 s | 57.8% |
| C4 | 7.2 | 68.2% | 100% | 29.4 s | 75.2% |

Run `python analysis/analyse_results.py` to reproduce these numbers and the statistical tests
(Friedman, Wilcoxon signed-rank with Holm correction, Vargha–Delaney Â12).

## How to repeat the experiment (Windows, no administrator rights needed)

Requirements: Python 3.14 (installed for the current user), Google Chrome, and the packages
`selenium pytest networkx coverage dulwich psutil pandas scipy matplotlib`.
Open each script in IDLE and press F5, in this order:

1. Microblog: `step1_setup_microblog.py` → `step2_run_microblog_tests.py` → `step3_full_microblog_suite.py` →
   `step4_record_graph.py` → `step5_test_selection.py` → `step6_navigation_planning.py` → `step7_full_experiment.py`
2. Bakery Demo: `stepB1_setup_bakerydemo.py` → `stepB2_bakerydemo_graph.py` → `stepB3_bakerydemo_experiment.py`
   (`stepB4_rerun_one_run.py` repeated one run that was interrupted when the laptop paused)
3. Baby Buddy: `stepC1_setup_babybuddy.py` → `stepC2_babybuddy_graph.py` → `stepC3_babybuddy_experiment.py`

All files are written under `Documents\dissertation` (apps, venvs, snapshots, tools, tests, results).
The experiment scripts can be stopped and started again; they continue from the last completed run.

Note: the Microblog experiment was run with the step-7 version of the tools (embedded in
`runners/step7_full_experiment.py`); the files in `tools/` are the later, application-independent
versions used for the Bakery Demo and Baby Buddy.

## Acknowledgement of AI assistance

The scripts in this repository were developed with the assistance of an AI assistant (Claude, by Anthropic).
All experiments were run by the author on her own laptop, and all data in `results/` are the measurements
produced by those runs.

## Licence

The code in `runners/`, `tools/`, `tests/` and `analysis/` is released under the MIT Licence (see `LICENSE`).
The subject applications keep their own licences.
