# Background: What is a "software factory"?

## Status

Background reading, written 2026-12-11, to prepare a spike on whether
PeopleForBikes should run a software factory, and what kind. It is not a spec
and decides nothing. The spike will record its evidence and verdict in
`spike.md` in this folder.

## 1. In short

A software factory is **a repeatable system in which AI agents do most of the
building, testing and shipping, while people define the intent, constraints,
acceptance criteria and approval rules**. The idea is that the product of
engineering work becomes the system that produces the code, not the code itself.

AI blogs describe it differently because the term covers a range of autonomy,
and several vendors use it as a label for what they sell.

## 2. Why the definitions differ

### 2.1 The term is older than AI

It goes back to R. W. Bemer's 1968 proposal that General Electric build a
"software factory". It continued with the Japanese software factories of the
1980s (Hitachi, Toshiba), Microsoft's Software Factories (2004), and the US
Department of Defense's DevSecOps "software factories" (Kessel Run, Platform
One). All of them meant industrializing delivery: standard parts, standard
pipelines, predictable output. AI reused the word.

### 2.2 It covers a range of autonomy

Dan Shapiro's five levels of AI-assisted programming (January 2026), modeled on
the levels of driving automation, are the most common scale:

| Level | What it looks like                                                                 |
| :---- | :--------------------------------------------------------------------------------- |
| 1–2   | The AI is an assistant or pair programmer. Most teams are here.                    |
| 3     | The AI writes most of the code; humans review every change.                        |
| 4     | Humans write detailed specs, the AI builds, humans check the outcome.              |
| 5     | The "dark factory": no human writes or reviews code; humans run the system itself. |

### 2.3 Writers stress different parts

- **Autonomy first.** StrongDM (February 2026) described three engineers running
  a factory with no human-written code and no human code review. They rely on
  _holdout scenarios_: acceptance tests that the coding agents never see. Their
  rule of thumb is to spend at least $1,000 of tokens per engineer per day.
- **Governance first.** Sonar, Qodo and BCG Platinion argue that the factory
  only works if the quality layer is independent of the agents that write the
  code. Humans keep control of specs and merges.
- **Vendor framing.** Factory.ai, Augment, Cortex, Vercel and Mastra each
  describe some version of "our platform is your factory."

### 2.4 What they share

The work moves from individual chat sessions to a **continuous pipeline**:
intake → spec → agent implementation → independent checks → merge → learning
that feeds back in. The engineer's job shifts toward designing that process.

## 3. Where PeopleForBikes stands

The `pfb-sdld` plugin already provides much of a factory's structure, without
the conveyor belt:

| Factory stage       | What we have                                                       |
| :------------------ | :----------------------------------------------------------------- |
| Intake, work orders | `pfb-issue`: issues with acceptance criteria and code pointers     |
| Specification       | `pfb-spike` → `pfb-spec-new` (EARS acceptance criteria)            |
| Production          | `pfb-implement`, `pfb-spec-implement`                              |
| Independent quality | `pfb-spec-review` in a separate context, `/code-review`, `just ci` |
| Feedback loop       | `pfb-learning`, `findings.md`, `specs/learnings/`                  |
| Safety              | the nono profile, shared permission rules, author checks on GitHub |

On Shapiro's scale, we are at about **level 3, moving toward level 4**. A
factory would add three things:

1. **Triggering without a person at the keyboard.** Today every stage starts
   when someone types a command in their own session. A factory starts runs from
   events, such as a label on an issue, a schedule or a dependency update, and
   runs the agents headless in CI.
2. **Verification the agent cannot game.** The holdout scenarios matter more
   than anything else in StrongDM's setup. For us they could be golden-data
   checks, for example reference cities whose brokenspoke-analyzer results must
   stay within a tolerance. Agents cannot edit them, and they run separately
   from the tests the agents write.
3. **Parallel runs and measurement.** For example: how many agent pull requests
   merge without rework, the cost per merged pull request, and how long it takes
   to fix a defect.

## 4. Would it help us?

### 4.1 Where it would help

- We are a small team with public repositories and a long tail of well-scoped
  maintenance work: dependency updates, small fixes, documentation. This is
  where factories work best.
- `pfb-issue` already writes issues meant for an agent, so intake is mostly
  solved.
- `specs/learnings/` is the kind of memory a factory needs to stop repeating
  mistakes.

### 4.2 Where it is risky or costly

- **Public repositories and prompt injection.** Text from issues, pull requests
  and comments would drive agents with no one watching. Skipping text from
  people outside the team becomes essential, and runs should only start from a
  label that members apply.
- **Cost and billing.** Contributors use their own Claude plans, but an agent in
  CI needs an organization API key and a budget. StrongDM's $1,000 a day per
  engineer does not fit a nonprofit. Small, scoped runs are affordable.
- **Verification is hard in our field.** A change to geospatial SQL or to the
  scoring can pass every test and still be quietly wrong. Without holdout
  checks, a factory mostly produces review work faster.
- **Review becomes the bottleneck.** More agent pull requests means more for
  people to review. Level 5, with no human review, is not appropriate for public
  tools whose scores people rely on.

## 5. An automated pilot

Do not aim for a dark factory. Build a **small level-4 factory for one narrow
lane** and measure it. Section 6 proposes a smaller step to take before this
one.

1. Pick one repository with a strong `just ci`. brokenspoke-analyzer is a
   candidate if we add a few golden-city checks.
2. Use one lane: issues written with `pfb-issue` and labeled, for example,
   `agent-ready` by a member.
3. Add a GitHub Action that runs Claude Code headless with `pfb-implement`,
   opens a draft pull request and runs `/code-review high`. A person still
   merges.
4. Give `pfb-implement` a non-interactive mode: today it waits for confirmation
   of its brief. The issue's acceptance criteria could stand in for that
   confirmation.
5. Run it for a few weeks, track the merge-without-rework rate, the cost and the
   reviewers' time, then decide whether to widen it.

This would affect security in two places: a new CI secret (the API key) and
possibly new grants documented in `SECURITY.md`. The team should discuss both
explicitly before anything is built.

## 6. Starting smaller: keep the trigger manual

A factory's autonomy can't be better than its verification. Automating the
trigger first would mostly produce review work faster. Keeping a person starting
each run also postpones the hardest problems of section 5: an organization API
key in CI, agents acting on issue text with no one watching, and a token bill no
one is tracking. Once the rest of the pipeline is reliable, the trigger is the
last piece to swap, and a small one.

### 6.1 What "the next level" could mean for each step

| Step         | Today                                          | Next level                                                                                                                                                                         |
| :----------- | :--------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Start        | A person starts every skill, one after another | **New orchestrator skill** (for example `pfb-run`): one command, one human checkpoint at the start (the brief) and one at the end (the merge)                                      |
| Intake       | `pfb-issue` with its four readiness criteria   | Mostly unchanged; issues also state _how_ each acceptance criterion will be checked                                                                                                |
| Implement    | `pfb-implement` or `pfb-spec-implement`        | Runs on to a finished branch without pausing between stages                                                                                                                        |
| Review       | `pfb-review` fixes nothing, in a fresh session | **New review-and-fix loop**: a reviewer in a separate context finds problems, the implementer fixes them; capped at a few rounds, then it stops and hands over to a person         |
| Verification | `just ci`, and `pfb-spec-review` reads code    | **New acceptance check**: a separate agent checks each criterion by running the software, not by reading the diff; per repository, golden-data checks the implementer can't edit   |
| Learning     | `pfb-learning` when someone remembers          | Every run ends with suggested learnings for a person to accept or reject                                                                                                           |
| Measurement  | None                                           | **New run report**: review rounds, findings, fixes, CI failures, later whether the pull request merged without rework; cost through `/cost` or Claude Code's OpenTelemetry metrics |

The orchestrator chains the existing skills; it does not replace them. The
reviewer and the verifier run in separate contexts, as `pfb-spec-review` already
does, so a change is still never reviewed by the session that wrote it.

The two additions with the most value are the **acceptance check**, which is
what lets us trust a run nobody watched, and the **run report**, which tells us
with numbers whether the setup is getting better.

### 6.2 The question for the spike

> Can one manually started run take an issue written with `pfb-issue` to a draft
> pull request that merges without rework, and what does each step need for that
> to happen?

The first experiment needs no new code. Take about five real issues of different
kinds from one repository and run the current skills by hand, in sequence. Each
time a person has to step in, record why. Those reasons are the baseline, and
they rank which steps to improve first.

### 6.3 What this does not test

Running headless: secrets in CI, untrusted input with no one watching, and cost
at volume. The spike should say so explicitly, so that a Go verdict does not
read as "ready for automatic triggers".

## 7. Answers to the team's questions

### 7.1 Do the skills keep working as today?

Yes. The default stays interactive, and an argument such as `--auto` switches a
skill to autonomous mode. In that mode:

- questions become recorded decisions (§7.4) instead of waiting for an answer;
- confirming the brief is skipped, but only for an issue labeled `ai/ready`;
- hard stops stay hard: security-sensitive files, an open decision in the issue,
  or a change that is too large still stop the run and call a person.

The rules of autonomous mode are written once, in a shared reference that each
skill holds a copy of, like `github-output.md` today. The existing test that
keeps the copies identical covers it.

| Skill                                    | Autonomous mode?                                                          |
| :--------------------------------------- | :------------------------------------------------------------------------ |
| `pfb-implement`, `pfb-spec-implement`    | Yes: most of the value is here                                            |
| `pfb-review`, `pfb-spec-review`          | Yes, but their findings feed the fix loop instead of being posted         |
| `pfb-learning`                           | Yes: suggested learnings go on the branch, reviewed with the pull request |
| `pfb-issue`, `pfb-spec-new`, `pfb-spike` | No: the conversation with a person is the point of these skills           |

### 7.2 New skills first, the orchestrator last

Each new piece is useful when started by hand, so we get value before the
orchestrator exists, and the orchestrator ends up a thin layer. A sensible
order:

1. Autonomous mode and the decision record, in `pfb-implement`.
2. The run report, so every later step is measured from the start.
3. The acceptance check.
4. The review-and-fix loop.
5. The orchestrator.

Agree early on what each step writes and what the next one reads (the decision
record, the findings, the run report). Otherwise the orchestrator will force
changes to the skills built before it.

### 7.3 Labels

GitHub already tracks some states: draft or ready for review, approved, changes
requested. Labels carry only what GitHub does not, and follow the existing
`family/value` names (`kind/`, `size/`, `exp/`, `status/`, `feedback/`).

**`ai/`: the agent's work on issues and pull requests**

| Label            | Used on   | Meaning                                                                |
| :--------------- | :-------- | :--------------------------------------------------------------------- |
| `ai/ready`       | Issue     | A member says it meets the readiness criteria; an agent may start      |
| `ai/in-progress` | Issue     | A run has started, so two runs do not pick up the same issue           |
| `ai/needs-human` | Issue, PR | The run stopped at a hard stop; the reason is in a comment             |
| `ai/needs-spec`  | Issue     | Too large or unclear: send it to `/pfb-spike` or `/pfb-spec-new`       |
| `ai/authored`    | PR        | Produced in autonomous mode; used by the metrics and to warn reviewers |
| `ai/assumptions` | PR        | Carries decisions the agent made alone, which reviewers must check     |

**`review/`: where a pull request stands in review**

| Label          | Meaning                                                                          |
| :------------- | :------------------------------------------------------------------------------- |
| `review/self`  | The author reviewed their own change; replaces the "Self-review done ✅" comment |
| `review/agent` | The independent agent review ran and its findings were handled                   |

**Existing labels to reuse**: `status/needs-careful-review`, which the agent
applies to any pull request touching permissions, sandbox grants or skill
instructions, and `status/needs-info` for an issue that is not ready yet.

Security points:

- **A label is a trust gate, not proof.** Only people with triage access can add
  labels, but an outside author can still edit the issue or comment after a
  member applied `ai/ready`. The run ignores edits and comments made after the
  label was applied, and keeps the existing check on who wrote each text.
- **The token.** `specs/0000-nono-profile-review` shows the agent's token can
  label issues; the spike must confirm it can label pull requests too.

Labels exist per repository. The toolkit could hold the label list and a sync
script, as `sync_claude_settings.py` does for settings.

### 7.4 Recording the agent's assumptions

Each decision the agent makes alone is recorded with the question, why it came
up, the options considered, the choice and its reason, a confidence, the cost to
reverse it, what would change it, and where it shows in the code:

```markdown
### D1: Match city names case-insensitively, or normalize them on input?

- **Why it came up:** the issue says "case-insensitive" but does not say where.
- **Options:** (a) compare case-insensitively at lookup, (b) lowercase on input,
  (c) both.
- **Chosen:** (a), because it changes one function and keeps stored names as
  given.
- **Confidence:** high. **Cost to reverse:** low.
- **Would change if:** names are compared elsewhere too.
- **Where:** `src/cities.py:42`
```

Rules that go with it:

- **Never decided alone**: security, a public interface or behavior not covered
  by the acceptance criteria, the meaning of data or scores, anything
  destructive or irreversible, and any decision with low confidence but high
  impact. These are hard stops and lead to `ai/needs-human`.
- **Too many assumptions means the issue was not ready**: above a limit (say
  three), the run stops. This is also a signal back to `pfb-issue`.
- **Where the record lives**: for a small change, a "Decisions" section in the
  pull request body plus the `ai/assumptions` label; for spec work,
  `findings.md` or a new `decisions.md` in the spec folder. A new file changes
  the spec-folder conventions, so the team decides.
- **Reviewers rule on each decision.** The run report tracks how many were
  overturned, and each overturned decision is a candidate for `pfb-learning`.

### 7.5 Where the spike continues

In `specs/0003-software-factory/`, on the `software-factory` branch, with
`brokenspoke-analyzer` issues for the baseline runs:

- Tell `/pfb-spike` to use `0003`: on its own it would pick `0004`. If another
  `0003` lands on `main` first, this folder is renamed.
- The spike's question now also covers the labels, autonomous mode and the
  decision record. The spike settles the design; creating the labels and writing
  the skills belong to the spec that follows.
- The baseline runs create branches and pull requests in brokenspoke-analyzer,
  which the spike agrees on before running them.
- On a No-Go verdict, `background.md` is merged into `spike.md` or removed.

## 8. Sources

- [Simon Willison: StrongDM's software factory](https://simonwillison.net/2026/Feb/7/software-factory/)
- [Simon Willison: The five levels (Dan Shapiro)](https://simonwillison.net/2026/Jan/28/the-five-levels/)
- [Stanford CodeX: Built by Agents, Tested by Agents, Trusted by Whom?](https://law.stanford.edu/2026/02/08/built-by-agents-tested-by-agents-trusted-by-whom/)
- [O'Reilly: Dark factories, rise of the trycycle](https://www.oreilly.com/radar/dark-factories-rise-of-the-trycycle/)
- [Sonar: What is an agentic software factory](https://www.sonarsource.com/resources/library/what-is-an-agentic-software-factory/)
- [Qodo: What is a software factory?](https://www.qodo.ai/?p=23009)
- [Factory.ai: What is a software factory](https://factory.ai/articles/what-is-a-software-factory)
- [Factory.ai: Software factory architecture](https://factory.ai/articles/what-is-a-software-factory-architecture)
- [Mastra: What is an AI software factory?](https://mastra.ai/articles/what-is-ai-software-factory)
- [BCG Platinion: The agentic software factory](https://www.bcgplatinion.com/insights/the-agentic-software-factory)
- [The New Stack: Engineers become process engineers](https://thenewstack.io/engineers-become-process-engineers/?p=22843121)
- [AI Engineer World's Fair 2026: Harness engineering is not enough](https://www.ai.engineer/talks/Ib5GBkD555M-harness-engineering-is-not-enough-why-software)
