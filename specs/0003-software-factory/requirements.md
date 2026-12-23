# Requirements Document: A Manually Started Software Factory

## Introduction

This feature builds the software factory that the spike in this folder
recommends (`spike.md` §6 and §8): one command, typed by a person, takes an
issue or a specification to a draft pull request that was reviewed, fixed and
checked against its acceptance criteria. A person decides what may start and
what merges. In between, the run works alone, and stops to call a person where
only a person should decide.

Today a person starts every skill, carries review findings from one session to
another, and checks the result by hand. The spike found that these relays go
wrong (a review left unposted, a fix sent to the wrong session), and that CI
alone misses changes that alter results.

The feature also makes the skills apply the labels that say how an agent took
part in an issue or a pull request (PeopleForBikes/ai-toolkit#39).

The feature ships in five phases. Each one is useful by hand, before the next
one exists:

| Phase | What it adds                                                                                         | Requirements |
| :---- | :--------------------------------------------------------------------------------------------------- | :----------- |
| 1     | Autonomous mode of `pfb-implement` and `pfb-spec-implement`, with the decision record and the labels | 1 to 12      |
| 2     | Run report and cost limit                                                                            | 13 and 14    |
| 3     | Acceptance check                                                                                     | 15 and 16    |
| 4     | Review-and-fix loop                                                                                  | 17 and 18    |
| 5     | Orchestrator                                                                                         | 19 and 20    |

A criterion that mentions something a later phase adds applies from that phase
on.

**In scope**:

- an autonomous mode for `pfb-implement` and `pfb-spec-implement`, and for the
  review inside the review loop;
- the record of the decisions a run makes alone;
- a run report that adds up every session of a run, and a cost limit;
- three new capabilities: the acceptance check, the review loop and the
  orchestrator;
- the `ai/*` and `review/agent` labels in every skill that creates or works on
  an issue or a pull request;
- the permission that lets a run comment on an issue without a prompt.

**Out of scope**:

- automatic triggers (a label, a schedule, CI): the team chose to keep a person
  starting each run, and the spike did not test running headless (`spike.md`
  §1);
- an autonomous mode for `pfb-issue`, `pfb-spec-new` and `pfb-spike`, whose
  point is the conversation with a person, and for `pfb-learning` and
  `pfb-spec-review`;
- a run report for interactive runs;
- writing the repository checks themselves, such as new reference cities: each
  repository owns its checks;
- resuming an interrupted run where it stopped;
- the `review/human` label, which records that a person read every line, and the
  `kind/*`, `size/*`, `exp/*` and `status/*` labels;
- creating labels or syncing them into a repository;
- allowing `git push` without a prompt, or through the sandbox.

## Glossary

- **Run**: the work done from one command a person types to a pull request or a
  stop, in one or several sessions.
- **Interactive run**: a run as it works today, with questions and
  confirmations. It is the default.
- **Autonomous run**: a run that asks no question once it has started, because a
  person started a skill with `--auto` or started the orchestrator.
- **Step**: one part of an autonomous run: implementation, review loop,
  acceptance check, publication.
- **Implementer**: the agent context that writes the change.
- **Reviewer**, **Verifier**: the agent contexts that review the change and
  check it against its acceptance criteria. Neither is the implementer.
- **Start gate**: the conditions that must hold before an autonomous run does
  anything.
- **Brief**: the goal, readiness, acceptance criteria, plan and out-of-scope
  list that `pfb-implement` writes before changing code.
- **Decision**: a choice that the request, the user's command and the code leave
  open, which an autonomous run makes alone.
- **Hard stop**: a condition under which an autonomous run ends and calls a
  person instead of deciding.
- **Stop comment**: the comment on the issue that explains a hard stop.
- **Run report**: the measurements of one autonomous run.
- **Cost limit**: the API-equivalent cost above which a run stops.
- **Acceptance check**: checking each acceptance criterion by running the
  software, not by reading the change.
- **Repository check**: a check a repository declares for its own results, such
  as `bna-bench` on reference cities in brokenspoke-analyzer.
- **Review loop**: a review, the fix of its findings, and a new review, until
  nothing is left to fix or the limit is reached.
- **Review round**: one review and the fixes it leads to.
- **Older problem**: a problem a review finds that the change did not cause.
- **Orchestrator**: the skill that chains the steps from one command.
- **Trusted author**: an owner, member or collaborator of the repository, as
  `references/github-input.md` defines it.
- **Size signal**: a sign that a request needs a spike or a specification, as
  `references/readiness.md` defines it.
- **Quality command**: the command the project's instructions name to check a
  change, such as `just ci`.
- **Security-sensitive file**: a file that holds or controls credentials,
  authentication, permission rules, sandbox grants, agent or skill instructions,
  CI workflows or Git hooks, or that the project's instructions call
  security-sensitive.

## Requirements

## Phase 1: Autonomous mode, decisions and labels

### Requirement 1: Start an autonomous run on an issue

**User Story:** As a contributor, I want to start an autonomous run only on an
issue a member vouched for, so that an agent never works alone on a request
nobody checked.

#### Acceptance Criteria

1. WHEN a person starts an autonomous run on an issue, the system SHALL check
   the start gate before it changes a file, creates a branch or writes on
   GitHub.
2. The start gate SHALL require that the issue:
   - belongs to the repository of the checkout;
   - is open;
   - was opened by a trusted author;
   - carries `ai/ready`;
   - carries none of `ai/authored`, `ai/in-progress`, `ai/needs-human` and
     `ai/needs-spec`;
   - does not carry `status/claimed`, which a maintainer removes after checking
     that the person who claimed the issue no longer works on it;
   - has no linked pull request.
3. The start gate SHALL require that the checkout has no uncommitted change.
4. IF a condition of the start gate is not met, THEN the system SHALL end the
   run without writing on GitHub, name every condition that failed, and say how
   to meet them or how to start an interactive run instead.
5. IF an autonomous run is started with a pull request, free text or no request,
   THEN the system SHALL refuse it as in criterion 4.
6. IF the base branch cannot be confirmed up to date, THEN the system SHALL ask
   the user to update it before the unattended part of the run starts.
7. The system SHALL treat text the user writes after the issue in the command as
   the user's own instructions, which can settle a gap in the issue.
8. The system SHALL start a run only when a person types the command. Within a
   run a person started, the orchestrator may start the steps.

### Requirement 2: Start an autonomous run on a specification

**User Story:** As a contributor, I want to start an autonomous run on a
specification the team merged, so that larger work can run unattended once its
design was reviewed.

#### Acceptance Criteria

1. WHEN a person starts an autonomous run on a specification folder, the start
   gate SHALL require that:
   - `requirements.md`, `design.md` and `tasks.md` are on the repository's
     default branch, and the checkout holds the same content;
   - the folder is not yanked;
   - `tasks.md` has an unchecked task;
   - the documents hold no question marked as open;
   - no branch or open pull request for the specification exists.
2. The start gate SHALL apply criteria 1.3, 1.4, 1.6 and 1.8 to a specification.
3. WHERE the specification names the issue it comes from, the start gate SHALL
   also require that the issue is open and carries none of `ai/in-progress`,
   `ai/needs-human` and `status/claimed`.

### Requirement 3: Work without waiting

**User Story:** As a contributor, I want a run to work without waiting for me,
so that I can do something else meanwhile.

#### Acceptance Criteria

1. WHILE an autonomous run is between the start gate and publication, the system
   SHALL NOT ask the user a question or wait for a confirmation.
2. WHEN a run starts from an issue, the system SHALL write and show the same
   brief as in an interactive run, and go on without waiting for it to be
   confirmed.
3. The system SHALL apply to an autonomous run every rule of an interactive run
   that this document does not change, including the reading of GitHub content
   as untrusted data, the tests, the quality command, the branch of its own, and
   for a specification the order of the tasks, one commit per task and
   `findings.md`.
4. WHERE the user's command names a pull request to stack on, the system SHALL
   base the branch on that pull request's branch.
5. WHEN the quality command passes, the system SHALL commit the change on the
   run's branch.

### Requirement 4: Record the decisions made alone

**User Story:** As a reviewer, I want to see each decision the agent made alone,
so that I can check the assumptions behind a change without searching the diff.

#### Acceptance Criteria

1. WHEN an autonomous run makes a decision, the system SHALL record the
   question, why it came up, the options considered, the choice and its reason,
   the confidence, the cost to reverse it, what would change it, and where it
   shows in the code.
2. The system SHALL count as a decision:
   - each readiness criterion it rates **Inferred** where the code leaves more
     than one reasonable answer;
   - each gap it would have asked about in an interactive run;
   - each deviation from a specification's `design.md` or `tasks.md`.
3. The system SHALL make at most three decisions in one run, all steps included.
4. The system SHALL NOT make a decision alone about:
   - security;
   - a public interface or a behavior the acceptance criteria do not cover;
   - the meaning of data or scores;
   - anything destructive or irreversible;
   - a choice with low confidence and a high impact.
5. WHEN a run that made decisions opens a pull request, the system SHALL list
   them in a "Decisions" section of its description and label the pull request
   `ai/assumptions`.
6. WHEN a run made no decision, the system SHALL say so in the pull request's
   description and leave `ai/assumptions` off.

### Requirement 5: Stop and call a person

**User Story:** As a maintainer, I want a run to stop where a person must
decide, and to say why on the issue, so that nobody has to read a terminal to
pick the work up.

#### Acceptance Criteria

1. The system SHALL treat each of these as a hard stop:
   - a size signal, when the run started from an issue;
   - a fourth decision, or a decision that criterion 4.4 excludes;
   - a change that needs a security-sensitive file;
   - work that grows beyond the brief or the specification;
   - a requirement that proves wrong, contradictory or infeasible;
   - a specification, a No-Go spike or a yanked folder that covers the issue;
   - a dependency on an unmerged pull request the user's command did not name;
   - a quality command that still fails after the run tried to fix it within the
     brief or the specification;
   - the cost limit (Requirement 14);
   - findings left after the last review round (Requirement 17).
2. WHEN a hard stop occurs, the system SHALL stop changing code and push
   nothing.
3. WHEN a hard stop occurs, the system SHALL post one stop comment on the issue
   that gives the reason, what the run found, the question a person must answer
   or the command to run next, and the run report.
4. WHEN the hard stop is a size signal, the system SHALL label the issue
   `ai/needs-spec`; for any other hard stop, `ai/needs-human`.
5. WHEN a hard stop occurs, the system SHALL remove `ai/ready` and
   `ai/in-progress` from the issue.
6. WHEN a hard stop leaves changes in the working tree or commits on a local
   branch, the system SHALL tell the user where they are, and SHALL NOT discard
   them.
7. The stop comment SHALL NOT contain secrets, local paths or text from authors
   who are not trusted.
8. IF the stop comment cannot be posted, THEN the system SHALL still set the
   labels it can, and show the comment and the command that posts it.
9. IF the run started from a specification that names no issue, THEN the system
   SHALL give the content of the stop comment in the session instead.

### Requirement 6: Publish once, at the end

**User Story:** As a contributor, I want one publication step at the end of the
run, so that I keep the last word before the code is public.

#### Acceptance Criteria

1. WHEN the last step before publication ends without a hard stop, the system
   SHALL try to push the run's branch once. No earlier step SHALL push.
2. WHEN the push succeeds, the system SHALL open a draft pull request whose
   description holds the intent, the issue it closes, the brief or a link to the
   specification, the decisions, the results of the review and of the acceptance
   check, the learnings the run suggests keeping, and the run report.
3. IF the sandbox or GitHub blocks the push or the pull request, THEN the system
   SHALL give the user every remaining command in one block, complete and in
   order, including those that set and remove labels.
4. IF the user declines the push, THEN the system SHALL NOT hand the command
   over, SHALL remove `ai/in-progress` from the issue, and SHALL name the branch
   and its last commit.
5. WHEN the pull request exists and no review loop ran, the system SHALL give
   the user the `/pfb-review` command to run in a new session.
6. The system SHALL NOT mark a pull request ready for review, approve it or
   merge it.

### Requirement 7: Label what an agent wrote

**User Story:** As a reviewer, I want issues and pull requests written with an
agent to say so, so that I can tell them apart, filter them and review them
accordingly.

#### Acceptance Criteria

1. WHEN a skill creates an issue or a pull request in the current repository and
   a person approved its text, its brief or its specification in an interactive
   run, the system SHALL label it `ai/assisted`.
2. WHEN an autonomous run creates an issue or a pull request, the system SHALL
   label it `ai/authored`.
3. The system SHALL NOT put `ai/assisted` and `ai/authored` on the same issue or
   pull request.
4. WHERE a skill hands the user a command that creates an issue or a pull
   request, the system SHALL include the same labels in that command.

### Requirement 8: Label where an issue stands

**User Story:** As a maintainer, I want an issue's labels to say whether an
agent may start, has started or needs something, so that I can see the state of
the work from the issue list and two runs never pick up the same issue.

#### Acceptance Criteria

1. WHEN `pfb-issue` classifies an issue as Ready, the system SHALL propose
   `ai/ready` with the draft, and apply it only with the user's approval.
2. WHEN `pfb-issue` classifies an issue as needing a spike or a specification,
   the system SHALL propose `ai/needs-spec` the same way.
3. WHEN `pfb-issue` restates an existing issue, the system SHALL propose to
   replace the one of `ai/ready` and `ai/needs-spec` that no longer applies.
4. The system SHALL NOT propose `ai/ready` for an issue labeled `ai/authored`
   unless a member vouches for it, in which case it SHALL propose to remove
   `ai/authored` too.
5. WHEN an autonomous run passes the start gate, the system SHALL label the
   issue `ai/in-progress`.
6. WHEN the user confirms the brief of an interactive run that started from an
   issue, the system SHALL label the issue `ai/in-progress`; the brief SHALL say
   so beforehand.
7. WHEN an interactive `pfb-spec-implement` starts the first task of a
   specification that names its issue, the system SHALL label that issue
   `ai/in-progress`, after telling the user.
8. WHEN work starts on a specification that names its issue, the system SHALL
   remove `ai/needs-spec` from that issue.
9. WHEN the pull request for an issue opens, or the run on it ends without one,
   the system SHALL remove `ai/in-progress` from the issue.
10. WHEN an interactive run redirects an issue to a spike or a specification,
    the system SHALL offer to replace `ai/ready` with `ai/needs-spec`, and do it
    only if the user agrees.

### Requirement 9: Label a finished agent review

**User Story:** As a human reviewer, I want to know that the agent review ran
and left nothing to fix, so that I spend my time on pull requests that are ready
for it.

#### Acceptance Criteria

1. WHEN an interactive `pfb-review` ends with no finding left to fix on the
   branch, and the user approves its summary, the system SHALL label the pull
   request `review/agent`.
2. The system SHALL NOT count as left to fix a finding the user chose to leave
   as it is; the summary SHALL name it.
3. WHEN an interactive `pfb-review` ends with findings left to fix on a pull
   request labeled `review/agent`, the system SHALL remove the label, with the
   same approval.
4. WHEN an autonomous run opens a pull request whose last commit was reviewed
   with nothing left to fix, the system SHALL label it `review/agent`.
5. IF the pull request holds a commit that the review did not cover, THEN the
   system SHALL NOT add `review/agent`, and SHALL say so.
6. The system SHALL NOT add or remove `review/human`.

### Requirement 10: Handle labels safely

**User Story:** As a contributor, I want a missing label never to block my work,
so that the skills stay usable in any repository.

#### Acceptance Criteria

1. The system SHALL check that the repository has a label before it applies it.
2. IF the repository does not have the label, THEN the system SHALL go on
   without it and SHALL NOT create it; in a PeopleForBikes repository, it SHALL
   also tell the user that the labels are not synced.
3. IF GitHub refuses a label, THEN the system SHALL still create the issue or
   the pull request, and tell the user which label is missing.
4. The system SHALL NOT label an issue or a pull request in another
   organization's repository.
5. The system SHALL leave every label this document does not name as it is.

### Requirement 11: Keep the permissions narrow and documented

**User Story:** As a contributor, I want to know what an unattended run may do
on my machine and under my name, so that I can decide whether to use it.

#### Acceptance Criteria

1. The shared settings SHALL allow a comment on an issue of the current
   repository without a prompt.
2. The shared settings SHALL still ask before an issue comment that names
   another repository, edits or deletes a comment, opens an editor or a browser,
   or names `.env` or `secrets/`.
3. The shared settings SHALL keep asking before every `git push`.
4. The commands the skills give for an autonomous run SHALL match no ask rule of
   the shared settings, except `git push`.
5. The system SHALL NOT widen the nono profile.
6. `SECURITY.md` SHALL state what an autonomous run does and publishes without a
   person, what an agent steered by injected text could do with the new
   permission, and what still stops it.

### Requirement 12: Keep interactive runs as they are

**User Story:** As a contributor, I want the skills to work as before when I do
not ask for autonomy, so that the change costs me nothing.

#### Acceptance Criteria

1. WHEN a person starts an existing skill without `--auto`, the system SHALL ask
   its questions, wait for its confirmations, and publish only when the user
   asks, as before.
2. The only changes to interactive runs SHALL be the labels of requirements 7
   to 10.
3. The system SHALL NOT switch from one mode to the other during a run.

## Phase 2: Run report and cost limit

### Requirement 13: Report on each autonomous run

**User Story:** As a maintainer, I want each autonomous run measured the same
way, so that we can tell with numbers whether the factory is getting better.

#### Acceptance Criteria

1. The system SHALL produce one run report for each autonomous run that passes
   the start gate, in the pull request's description or with the stop comment.
2. The run report SHALL give:
   - the outcome: a pull request, or the hard stop's reason;
   - the duration from the command to the report;
   - the models, the effort, and the versions of the plugin and of the agent;
   - the tokens by type and the estimated API-equivalent cost in US dollars, for
     each step and in total, with the date of the prices used;
   - the cost limit that applied;
   - the number of messages the user sent after the command;
   - the number of decisions;
   - the number of review rounds, of findings and of findings fixed;
   - the result of the acceptance check;
   - the quality command and its last result.
3. The report SHALL cover every session and agent context the run used.
4. The system SHALL compute the duration, tokens, cost and messages from the
   sessions' own records, never from the agent's estimate.
5. IF a figure cannot be measured, or a model's prices are not known, THEN the
   run report SHALL show that figure as not available.
6. The run report SHALL say that it covers the run up to its publication.
7. The run report SHALL NOT contain the text of any message, command or file,
   any local path, or the user's name or email address.
8. IF the run report cannot be produced, THEN the system SHALL say so in its
   place and go on with the publication or the stop comment.

### Requirement 14: Limit what a run costs

**User Story:** As a contributor paying for my own plan, I want a run to stop at
a cost I know in advance, so that an unattended run cannot use up my limits.

#### Acceptance Criteria

1. The system SHALL apply a cost limit of $10 to each autonomous run, unless the
   command sets another limit or turns it off.
2. The system SHALL compare the cost with the limit after each step, each review
   round and each task of a specification.
3. WHEN the cost passes the limit, the system SHALL treat it as a hard stop.
4. The system SHALL tell the user at the start which limit applies, and that a
   run can pass it by the cost of the work between two comparisons.
5. IF the cost cannot be measured when the run starts and the command did not
   turn the limit off, THEN the start gate SHALL refuse the run.
6. IF the cost can no longer be measured during the run, THEN the system SHALL
   go on and say in the run report that the limit was not enforced.

## Phase 3: Acceptance check

### Requirement 15: Check each acceptance criterion by running the software

**User Story:** As a reviewer, I want evidence that each acceptance criterion
holds when the software runs, so that I can trust a change nobody watched being
written.

#### Acceptance Criteria

1. The system SHALL check the acceptance criteria of the brief or of
   `requirements.md` in an agent context that did not write or review the
   change.
2. The system SHALL give each criterion one result, with the evidence for it:
   passed, failed, or not checked and why.
3. The system SHALL mark a criterion as passed only after running the software
   and observing the result, never from reading the change or from the tests the
   implementer wrote.
4. The system SHALL write down the expected result of each check before running
   it.
5. The verifier SHALL NOT change the files of the change under check.
6. WHEN a criterion fails, the system SHALL return it to the implementer as a
   finding of the review loop.
7. WHEN the change is fixed after a failed check, the system SHALL review the
   fix and run the acceptance check again.
8. WHEN a person starts the acceptance check by hand on a branch or a pull
   request, the system SHALL report the results in the session, fix nothing, and
   post them only if the user agrees.

### Requirement 16: Run the repository's own checks

**User Story:** As a maintainer of brokenspoke-analyzer, I want a run to compare
the results of a change with those of the base branch, so that a change that
quietly shifts scores is caught before the review.

#### Acceptance Criteria

1. WHERE a repository declares repository checks in its instructions, the
   acceptance check SHALL run those that apply to the files the change touches.
2. A declaration SHALL state the command, what must be running or available,
   which changes it applies to, and how to read its result.
3. The system SHALL run the repository checks, and read their reference data, as
   they are on the base branch.
4. IF the change modifies a repository check or its reference data, THEN the
   system SHALL name it in the pull request's description as something a person
   must check.
5. WHEN a repository check shows a difference that the expected result does not
   include, the system SHALL treat it as a failed criterion.
6. The start gate SHALL require that what the applicable repository checks need
   is available; where the files to change are not known yet, it SHALL test
   every declared check.
7. IF a check planned for the run can no longer run after the start gate, THEN
   the system SHALL publish the draft pull request, mark the check as not run
   with the reason, and label the pull request `ai/needs-human`.
8. WHERE a repository declares no repository check, the system SHALL check the
   acceptance criteria alone, and say so.

## Phase 4: Review-and-fix loop

### Requirement 17: Review and fix until nothing is left

**User Story:** As a contributor, I want the findings of a review fixed and
reviewed again without carrying them myself, so that a branch reaches me already
clean.

#### Acceptance Criteria

1. WHEN the implementation is committed, the system SHALL review what the branch
   adds to its base, in an agent context that did not write the change. Runs of
   `pfb-implement --auto` and `pfb-spec-implement --auto` are the exception:
   they publish without a review, and the pull request SHALL say so.
2. The reviewer SHALL classify each finding as `pfb-review` does: for the
   branch, an older problem, in a dependency, or not a problem.
3. WHEN a review leaves findings for the branch, the implementer SHALL fix them,
   run the quality command and commit, and the system SHALL review the branch
   again.
4. The system SHALL run at most three reviews in one run, including those that
   follow a failed acceptance check.
5. IF the third review leaves findings for the branch, or the acceptance check
   fails when no review is left, THEN the system SHALL treat it as a hard stop
   and give those findings in the stop comment.
6. IF the implementer disagrees with a finding, THEN the system SHALL keep both
   positions, list the finding in the pull request's description for a person to
   decide, and leave `review/agent` off.
7. IF the reviewer cannot classify a finding, THEN the system SHALL handle it as
   in criterion 6.
8. The reviewer SHALL NOT change the files of the change under review.
9. The system SHALL report nothing to a dependency's project; it SHALL list the
   findings in a dependency in the pull request's description.
10. WHEN a person starts the review loop by hand on a local branch, the system
    SHALL apply the same rules and end without publishing.

### Requirement 18: Record the older problems

**User Story:** As a maintainer, I want the older problems a run finds recorded
as issues, so that nothing it learned is lost and I can triage them later.

#### Acceptance Criteria

1. WHEN an autonomous run publishes its pull request or reaches a hard stop, the
   system SHALL create one issue for each older problem its reviews found,
   labeled `ai/authored`. A review loop started by hand on a local branch
   (criterion 17.10) SHALL create none, even at a hard stop, and SHALL list
   these problems in the session instead.
2. The system SHALL look for duplicates first, and SHALL NOT create an issue for
   a problem an existing issue covers.
3. Each issue SHALL give the problem, the failure scenario, the expected
   behavior, links to the code on the base branch, and the issue or pull request
   it was found from.
4. The system SHALL NOT give these issues `ai/ready` or a milestone.
5. IF an older problem is a security vulnerability, THEN the system SHALL NOT
   create an issue or mention it on GitHub; it SHALL tell the user in the
   session to report it privately.
6. The pull request's description or the stop comment SHALL list the issues
   created and the existing ones that matched.
7. IF an issue cannot be created, THEN the system SHALL give the user its text
   and the command that creates it, and go on.

## Phase 5: Orchestrator

### Requirement 19: Go from one command to a draft pull request

**User Story:** As a contributor, I want one command that takes an issue or a
specification to a reviewed and checked draft pull request, so that I no longer
start each skill and carry results between them.

#### Acceptance Criteria

1. WHEN a person starts the orchestrator with an issue, the system SHALL run the
   start gate, `pfb-implement`, the review loop, the acceptance check and the
   publication, in this order.
2. WHEN a person starts the orchestrator with a specification folder, the system
   SHALL do the same with `pfb-spec-implement`.
3. The orchestrator SHALL always be autonomous, with the start gate, the
   decision limit, the hard stops and the cost limit applied once to the whole
   run.
4. The orchestrator SHALL NOT change the code itself, nor overrule the result of
   a step.
5. WHEN a step reaches a hard stop, the orchestrator SHALL start no further step
   except the stop comment, the labels and the issues of Requirement 18.
6. IF a step ends without a result, THEN the orchestrator SHALL treat it as a
   hard stop, and SHALL NOT assume that the step succeeded.
7. The orchestrator SHALL tell the user, as each step starts, which step it is.

### Requirement 20: Pass results from step to step

**User Story:** As a maintainer of the skills, I want each step to write a
result the next one reads, so that steps can run by hand or in a chain and
change without breaking each other.

#### Acceptance Criteria

1. Each step SHALL write its result in a documented form: its outcome, the
   commit it covers, its decisions, its findings and what it leaves open.
2. Each step SHALL produce the same result whether a person or the orchestrator
   started it.
3. WHEN a step starts from an earlier result, the system SHALL check that the
   result covers the branch's current commit, and treat a result that does not
   as missing.
4. The results SHALL stay outside the repository's working tree and SHALL NOT be
   committed.
5. The documented form SHALL be in place from Phase 1, so that a later phase
   reads the results of the earlier ones without changing them.
