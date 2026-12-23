# The results of an autonomous run

Each step of an autonomous run leaves a result in the form below, so that the
next step, in this session or in another one, starts from what was really done.
The run script checks the form, stores the results outside the repository, and
counts the decisions of the whole run. They can hold details that must not be
public: never commit one or post it as it is.

## The run script

The skill's `SKILL.md` gives the full command; `<run script>` stands for it, up
to the script's path. Run it from the repository, always with the same `--data`,
and one command at a time.

| Command                                                                      | Does                                                                                  |
| :--------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ |
| `<run script> start --skill <skill> --source <source> --base <ref> --data …` | Creates the run, prints its ID on the first line, then the start message for the user |
| `<run script> branch <run> <branch> --brief <brief.md> --data …`             | Records the run's branch, once it exists, and the brief, which it prints for the user |
| `<run script> save <run> --file <result.json> --data …`                      | Checks a step's result and stores it                                                  |
| `<run script> load <run> <step> --data …`                                    | Prints the last result of a step, if it covers the current commit                     |
| `<run script> load <step> --branch <branch> --data …`                        | The same, for the latest run on a branch that has one                                 |
| `<run script> can-review <run> --data …`                                     | Says whether the run may start another review; run it before each one                 |
| `<run script> sensitive --base <ref> --data …`                               | Lists the security-sensitive files the branch changes since its base                  |
| `<run script> cost <run> --data …`                                           | Prints what the run has cost so far, and compares it with the limit                   |
| `<run script> report <run> --data …`                                         | Prints the run report, in Markdown                                                    |

`load` compares the result with the commit checked out. To ask about another
one, such as the last commit of a branch that is not checked out, add
`--commit <hash>`.

`start` also takes `--limit <usd>` or `--limit none`, from the user's command
only, and applies a limit of $10 without it. It refuses to start when the run
has a limit and its cost cannot be measured, or the session's latest call has no
price (on a model the script does not know, for example), and returns 3 when the
start gate alone cost more than the limit.

`cost` and `report` read the transcripts of the run's sessions and their agents,
from the user's command on. `branch`, `save` and `cost` add the session they run
in to the run's sessions: a session which takes over joins the run at its first
comparison, and all its work since the user's command counts. Run them only in a
session that works on the run. In `start` and `cost`, a call whose price is not
known leaves the limit compared with the others alone, unless it is the
session's latest call, in `start`, which then refuses to start, or any call of
the sessions or their agents since the start, in `cost`, which then returns 3. A
call belongs to the step whose result is saved next, so save each result as soon
as its step ends. The report takes the rest from the results, as counts and
fixed words: it shows no text from them but the quality command, when that is a
plain one.

`<source>` is the issue's number, the specification's folder from the
repository's root, or, for `pfb-review-local-fix` only, `branch:<branch>`: that
run has its branch from the start, and neither a brief nor the `branch` command.
`<ref>` is the base with its remote, such as `origin/main`. `--brief` is needed
when the run starts from an issue, and refused for a specification, which is its
own brief. `save` refuses a step that is `done` in a run without a recorded
branch.

A check that a person starts by hand with `/pfb-verify` is a run of its own,
with one result. It starts with `--limit none`, since the person is there, and
its brief is the criteria. Its branch can be one that only `origin` has.

| Exit code | Meaning                                                                                            |
| --------: | :------------------------------------------------------------------------------------------------- |
|         0 | Fine                                                                                               |
|         2 | Wrong use, a result in the wrong form, or the script cannot run; it says why                       |
|         3 | The run has cost more than its limit, or its work has no price                                     |
|         4 | Too many decisions in the run, or a fourth review: it must not start, and its result is not stored |
|         5 | No such result, or it does not cover the commit asked for                                          |
|         6 | The branch changes security-sensitive files, which it lists                                        |

## A result

Write it to a file in the scratch or temporary directory, then `save` it. Here
is one of the step `implement`:

```json
{
  "schema": 1,
  "step": "implement",
  "outcome": "done",
  "commit": "7cc4c5200000000000000000000000000000beef",
  "brief": "**Goal**: `--city` ignores case (#12). …",
  "quality": { "command": "just ci", "result": "passed" },
  "decisions": [
    {
      "question": "Compare names without case, or normalize them on input?",
      "why": "The issue does not say where the case is ignored.",
      "options": ["compare without case at lookup", "lowercase on input"],
      "chosen": "compare without case at lookup",
      "reason": "It changes one function and keeps the names as given.",
      "confidence": "high",
      "reversal_cost": "low",
      "would_change_if": "Names are compared elsewhere too.",
      "where": "src/cities.py:42"
    }
  ],
  "findings": [],
  "criteria": [],
  "open": [],
  "learnings": []
}
```

Every field is needed, and no other is accepted:

- `step` is `implement`, `review`, `fix` or `verify`.
- `brief` belongs to `implement` only: the text of the brief, or the path of the
  specification's folder.
- `quality` belongs to `implement` and `fix` only: the quality command with its
  last result, `passed` or `failed`.
- `outcome` is `done` or `stopped`. An `implement` or `fix` step is `done` only
  when its quality command passed.
- `commit` is the full hash of the commit the result covers:
  `git log -1 --format=%H`. Commit first, then save.
- `decisions` are those the run made alone during the step. `confidence` and
  `reversal_cost` are `low`, `medium` or `high`. The script counts each question
  once per run, so a step saved again, for a new commit, repeats its decisions
  word for word.
- `open` lists, as texts, what the step leaves for a person; `learnings`, what
  it suggests keeping. Both can be published. An entry of `open` that shows or
  asks about a suspected vulnerability starts with `Suspected vulnerability:`,
  which keeps it off GitHub; when in doubt, it does. `learnings` never holds
  one.
- `findings` and `criteria` are filled by a review and an acceptance check:
  - a finding has `title`, `class` (`branch`, `older`, `dependency`, `none` or
    `unclear`), `where`, `scenario`, `expected`, `vulnerability` (`true` or
    `false`) and `status` (`open`, `fixed`, or `disputed` with its `reason`);
  - a finding keeps its title, word for word, from one step to the next: the run
    recognizes it by its title. The result of a `fix` step has each finding the
    step was given, `fixed` or `disputed`, or still `open` when the step stopped
    and its fix is not finished;
  - a criterion has `id`, `text`, `method`, `expected`, `observed`,
    `vulnerability` (`true` or `false`) and `result` (`passed`, `failed`, or
    `not-run` with its `reason`).

A step that reached a hard stop has the outcome `stopped` and one more field:

```json
"stop": { "reason": "scope", "message": "The importer needs the change too." }
```

`reason` is one of `size`, `decision`, `sensitive`, `scope`, `requirement`,
`covered`, `dependency`, `quality`, `cost`, `findings` and `no-result`. `commit`
is then the current commit, even if files changed since, and `brief` and
`quality` are `null` when the step stopped before it had them. A run that stops
on a fourth decision lists the first three, and puts the fourth in `message`.

In the result of a `verify` step, the `id` of a check the repository declares is
`check: <name>`, and the other criteria keep the one they were given. The step
is `done` when every criterion has a result, failed ones included.

When `save` refuses the form, it names each wrong field: correct them and save
again, once. If it still fails, the run has no result to go on from.
