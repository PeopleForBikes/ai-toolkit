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

## 7. Sources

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
