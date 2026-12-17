# Evidence fencing in the report step summary

The report step summary renders each piece of evidence inside a Markdown code fence. The fence is not always three backticks: `fence_for` in `src/airlock/report/summary.py` chooses a fence that is one backtick longer than the longest backtick run in the content, with a floor of three backticks.

## The rule

- The floor is three backticks, the ordinary Markdown fence, when no evidence line contains a longer run.
- Otherwise the fence has one more backtick than the longest run inside the block.
- A line with four backticks therefore gets a fence of five backticks.

## Why it matters

Evidence is attacker-controlled text from the scanned repository. `AGENTS.md` section 4 states: "Never render evidence text as raw markdown; it is attacker-controlled." If the renderer always used three backticks, a payload containing a run of three or more backticks could close the block early and turn the remaining evidence into page markup. Growing the fence past the longest run in the content keeps the whole block inside the code fence.

For example, an evidence line such as:

    ```` four backticks in the evidence

is rendered inside a fence of five backticks:

    `````
    ```` four backticks in the evidence
    `````

A fixed three-backtick fence would be closed by the evidence line itself.

## Tests that hold the rule

The rule is pinned by `tests/unit/test_report.py`, including:

- `test_three_backticks_is_the_ordinary_fence` in [tests/unit/test_report.py](../tests/unit/test_report.py)
- `test_the_fence_outlives_the_longest_run` in [tests/unit/test_report.py](../tests/unit/test_report.py)
- `test_the_fence_suits_every_block_inside` in [tests/unit/test_report.py](../tests/unit/test_report.py)

Run `python -m pytest tests/unit -k summary` and `python -m pytest tests/unit/test_report.py` to check both the step summary and the fence behaviour.
