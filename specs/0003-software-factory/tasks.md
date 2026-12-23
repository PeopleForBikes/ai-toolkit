# Implementation Plan: A Manually Started Software Factory

## Overview

The tasks follow the five phases of `requirements.md`. Each phase is one pull
request, can be released alone, and ends with a checkpoint and real runs. Within
a phase, the order is: check the assumptions the phase rests on, then the script
and the settings, then the shared references together with the skills that use
them, then the documentation.

Paths are relative to the repository's root. "Design §N" is a numbered component
of `design.md`.

Tasks marked **(with a person)** need someone to type a command only a person
can start, or to agree to a write on GitHub. The agent prepares them, gives the
commands, and records the results.

## Tasks

### Phase 1: Autonomous mode, decisions and labels

- [x] 1. Check the assumptions of phase 1 **(with a person)**
  - With a throwaway plugin in the scratch directory, check in the default
    permission mode that a script pre-approved by `allowed-tools` still runs
    without a prompt after an agent reports back.
  - Check that `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` are replaced
    in a `SKILL.md`, both when the plugin is installed and with
    `claude --plugin-dir`, and that the script can write to the data folder
    inside the nono sandbox without a new grant.
  - On a draft pull request the person names, check that the agent's token can
    add and remove a label.
  - Record the results in `specs/0003-software-factory/findings.md`. Where an
    assumption does not hold, apply the fallback of the design's "Assumptions to
    check first" and update `specs/0003-software-factory/design.md` before going
    on.
  - _Requirements: 6.2, 6.3, 11.4, 11.5, 20.4_

- [x] 2. Write the run script
  - [x] 2.1 Create `plugins/pfb-sdld/scripts/pfb_run.py` with the commands
        `start` and `branch`, `run.json` (schema 1) under the folder given by
        `--data`, the exit codes of design §6, and a clear refusal below Python
        3.10. Create `scripts/test_pfb_run.py`, which loads the script by its
        path, runs its doctests, and covers both commands, wrong arguments, and
        an unknown schema.
    - _Requirements: 20.1, 20.4_
  - [x] 2.2 Add `save` and `load`: validate every form of the design's "Data
        Models", number the results, refuse a fourth decision in the run (exit
        4), and refuse a missing result or one whose commit is not `HEAD` (exit
        5). Test each valid form, each missing or wrong field, the fourth
        decision spread over two steps, and an outdated commit.
    - _Requirements: 4.1, 4.3, 20.1, 20.3, 20.5_
  - [x] 2.3 Add `sensitive`: list the files of design §3 that the branch changes
        compared with its base, renames and deletions included (exit 6). Test
        each pattern, a renamed file, a nested `CLAUDE.md`, and a branch that
        touches none.
    - _Requirements: 5.1_

- [x] 3. Allow issue comments in the shared settings
  - In `claude/settings/base.json`, remove `Bash(gh issue comment*)` from the
    ask list, add `Bash(gh issue comment *)` to the allow list, and add the ask
    rules of design §12 in the forms `gh pr comment` uses.
  - In `scripts/test_claude_settings.py`, move
    `gh issue comment 12 --body-file /tmp/comment.md` from `ASKED` to `ALLOWED`;
    add each risky form to `ASKED`, `.env` and `secrets/` files included; add to
    `ALLOWED` the label commands of design §5. Check that every `git push` still
    asks.
  - In `SECURITY.md`, "What the shared configuration grants", state the new
    permission, why it is needed, and what an agent steered by injected text
    could do with it.
  - _Requirements: 11.1, 11.2, 11.3, 11.6_

- [x] 4. Apply the labels in interactive runs
  - [x] 4.1 Add rule 9, on labels, to `references/github-output.md`: the table
        of design §5, the check that the repository has a label, the labels in
        the commands handed to the user, what to do when GitHub refuses one, and
        no label in another organization's repository. Keep the four copies
        identical: `plugins/pfb-sdld/skills/pfb-implement/`, `pfb-issue/`,
        `pfb-review/` and `pfb-spec-implement/`. Test the rule's main statements
        in `scripts/test_skill_references.py`.
    - _Requirements: 7.3, 7.4, 8.9, 9.6, 10.1, 10.2, 10.3, 10.4, 10.5_
  - [x] 4.2 In `plugins/pfb-sdld/skills/pfb-issue/SKILL.md`, list the `ai/*`
        labels in the draft (Step 4), including the swap for a restatement and
        the case of an `ai/authored` issue; apply them in Step 5; post a
        restatement in the current repository without `--repo`.
    - _Requirements: 7.1, 8.1, 8.2, 8.3, 8.4_
  - [x] 4.3 In `plugins/pfb-sdld/skills/pfb-implement/SKILL.md`, say in the
        brief that confirming it labels the issue `ai/in-progress` (Step 5),
        offer the label swap when redirecting (Step 4), and create the pull
        request with `--label ai/assisted`, then remove `ai/in-progress` (Step
        7).
    - _Requirements: 7.1, 7.4, 8.6, 8.9, 8.10, 12.2_
  - [x] 4.4 In `plugins/pfb-sdld/skills/pfb-spec-implement/SKILL.md`, when the
        specification names its issue, tell the user and set `ai/in-progress` at
        the first task, remove `ai/needs-spec`, create the pull request with
        `--label ai/assisted`, then remove `ai/in-progress`.
    - _Requirements: 7.1, 7.4, 8.7, 8.8, 8.9, 12.2_
  - [x] 4.5 In `plugins/pfb-sdld/skills/pfb-review/SKILL.md`, Step 7, propose
        with the summary to add or remove `review/agent`, after checking that
        `headRefOid` is still the reviewed commit, and name the findings the
        user chose to leave.
    - _Requirements: 9.1, 9.2, 9.3, 9.5, 9.6_
  - [x] 4.6 In `scripts/test_skill_references.py`, check that every
        `gh pr create` and `gh issue create` in the skills passes a label,
        except those for another repository, and that no skill names
        `review/human` in a command.
    - _Requirements: 7.1, 7.4, 9.6, 10.4_

- [x] 5. Add the autonomous mode
  - [x] 5.1 Write `references/autonomous.md` (start gate, work without waiting,
        decisions, hard stops, publication; design §2 to §4, checks 7 and the
        cost part of 8 left to their phases) and `references/run-results.md`
        (the form of the results and the script's commands). Put both in
        `plugins/pfb-sdld/skills/pfb-implement/`.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 3.1, 3.3, 3.4, 4.1, 4.2,
      4.3, 4.4, 4.5, 4.6, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 6.1, 6.2, 6.3,
      6.4, 6.5, 6.6, 7.2, 8.5, 8.9, 20.1, 20.4, 20.5_
  - [x] 5.2 In the same commit, add `--auto` to
        `plugins/pfb-sdld/skills/pfb-implement/SKILL.md`: `argument-hint`, the
        `allowed-tools` of design §6, the full script command, the branch to
        `autonomous.md` at Step 1, the brief shown without waiting, "in an
        interactive run" in the hard rule on the brief, and the result saved at
        Step 7. The mode never changes during a run.
    - _Requirements: 1.7, 1.8, 3.1, 3.2, 3.3, 3.5, 12.1, 12.3, 20.2_
  - [x] 5.3 Add `--auto` to
        `plugins/pfb-sdld/skills/pfb-spec-implement/SKILL.md` the same way, with
        copies of `autonomous.md`, `run-results.md` and `github-input.md` in its
        `references/`: the gate for a specification, a deviation counted as a
        decision, and the stop reason given in the session when no issue is
        named.
    - _Requirements: 1.8, 2.1, 2.2, 2.3, 3.3, 4.2, 5.9, 8.5, 8.8, 12.1, 12.3,
      20.2_
  - [x] 5.4 In `scripts/test_skill_references.py`, list the new copies (with 5.2
        and 5.3, so that each commit passes), check that both skills keep
        `disable-model-invocation: true`, and check with `decide` from
        `scripts/test_claude_settings.py` that the commands of `autonomous.md`
        match no ask rule except `git push`.
    - _Requirements: 1.8, 3.1, 11.3, 11.4_

- [x] 6. Document phase 1
  - `SECURITY.md`: add an "Autonomous runs" section with the content listed
    under the design's "Integration", and correct the two passages saying that
    nothing changes before the brief and nothing is posted before approval.
  - `README.md`: `--auto`, the start gate, the labels, the sandboxed recipe for
    an unattended run, the block of commands to expect at the end, and the
    settings to synchronize again.
  - `CLAUDE.md`: the script and the autonomous mode. `CHANGELOG.md`: one short
    line per change under `Unreleased`.
  - _Requirements: 11.5, 11.6, 12.1_

- [x] 7. Checkpoint - Phase 1
  - Run `just fmt-md`, then `just ci`.
  - Check that `git diff origin/main -- nono/` is empty.

- [x] 8. Run phase 1 for real **(with a person)**
  - With `claude --plugin-dir`, in a project whose files are not
    security-sensitive: one issue taken to a draft pull request, one issue that
    must stop, one that fails the gate, and one small merged specification.
  - Run `/pfb-implement` once without `--auto` and check that only the labels
    changed.
  - Record what happened in `specs/0003-software-factory/findings.md`, and fix
    what fails before the pull request.
  - Not done: no specification was left to implement, so only the refusals of
    the gate were tried on one. The next specification the team merges is the
    first real run (`findings.md` §3.4).
  - _Requirements: 1.4, 2.1, 3.1, 5.3, 6.2, 6.3, 12.1, 12.2_

### Phase 2: Run report and cost limit

- [x] 9. Measure a run
  - [x] 9.1 In `plugins/pfb-sdld/scripts/pfb_run.py`, read the transcripts as
        design §6 describes: every session of the run and its agents, records
        after the start only, each API call counted once, the user's messages
        from the main session only. Test on made-up transcripts in
        `scripts/test_pfb_run.py`: repeated message IDs, agents, a truncated
        last line, a message before the start, a missing transcript.
    - _Requirements: 13.3, 13.4, 13.5_
  - [x] 9.2 Add the price table, with prices and date read from Anthropic's
        pricing page that day, and the command `cost`. Test each price type, an
        unknown model and a call not at standard speed. Compare the result with
        the spike's five published figures (design §6) and record it in
        `specs/0003-software-factory/findings.md`.
    - _Requirements: 13.2, 13.4, 13.5, 14.2_

- [x] 10. Enforce the cost limit
  - [x] 10.1 Add `--limit <usd>|none` to `start`, $10 by default; refuse to
        start when the cost cannot be measured and the limit is on (exit 2);
        return 3 from `cost` once the limit is passed; go on when the cost
        becomes unreadable during the run. Test each case.
    - _Requirements: 14.1, 14.3, 14.5, 14.6_
  - [x] 10.2 In both copies of `autonomous.md`, have the gate announce the limit
        and by how much a run can pass it, and add the hard stop. In the
        `SKILL.md` of `pfb-implement` and `pfb-spec-implement`, accept
        `--limit`, and run `cost` after the step, or after each task of a
        specification.
    - _Requirements: 5.1, 14.1, 14.2, 14.3, 14.4, 14.6_

- [x] 11. Write the run report
  - [x] 11.1 Add the command `report`, in the form shown in the design's "Data
        Models", with "not available" for a figure that cannot be measured and
        "not run" for a step that did not run. Test a full run, a stopped run,
        missing figures, and that planted text, local paths, names and email
        addresses never appear.
    - _Requirements: 13.2, 13.5, 13.6, 13.7_
  - [x] 11.2 In both copies of `autonomous.md` and `run-results.md`, put the
        report at the end of the pull request's description or of the stop
        comment, and say so in its place when it cannot be produced.
    - _Requirements: 5.3, 6.2, 13.1, 13.8_

- [x] 12. Document phase 2
  - `README.md`: the limit, the report, and why its cost can be slightly low.
    `CONTRIBUTING.md`: how to update the price table. `SECURITY.md`: what the
    script reads and what the report makes public. `CHANGELOG.md`.
  - _Requirements: 13.6, 14.1, 14.4_

- [x] 13. Checkpoint - Phase 2
  - Run `just fmt-md`, then `just ci`.

- [x] 14. Run phase 2 for real **(with a person)**
  - One run whose report is compared with `/usage`, and one whose limit is low
    enough to stop it. Record both in `specs/0003-software-factory/findings.md`.
  - _Requirements: 13.1, 13.4, 14.3_

### Phase 3: Acceptance check

- [x] 15. Write the acceptance check
  - [x] 15.1 Create
        `plugins/pfb-sdld/skills/pfb-verify/references/acceptance-check.md`
        (design §8): the expected result written first, the software run for
        each criterion, the evidence, and the repository checks read from the
        default branch and run from a detached worktree of the base.
    - _Requirements: 15.2, 15.3, 15.4, 16.1, 16.2, 16.3, 16.4, 16.5, 16.8_
  - [x] 15.2 Create `plugins/pfb-sdld/agents/verifier.md`, without Edit or
        Write. It receives the criteria, the base and the branch, not the
        implementer's reasoning or tests, and returns a `verify` result.
    - _Requirements: 15.1, 15.3, 15.5, 20.1_
  - [x] 15.3 Create `plugins/pfb-sdld/skills/pfb-verify/SKILL.md`, with
        `disable-model-invocation: true` and copies of `github-input.md`,
        `github-output.md` and `run-results.md`: find the criteria, start the
        verifier, compare the branch and the working tree before and after, save
        the result, report it, and post it only if the user agrees. The run
        script records a check started by hand as a run of its own, tested in
        `scripts/test_pfb_run.py`.
    - _Requirements: 15.1, 15.5, 15.8, 16.8, 20.2, 20.3_
  - [x] 15.4 In `scripts/test_skill_references.py`, list the new copies (with
        15.3), and check that the verifier has no Edit or Write and that the
        skill cannot be invoked by the model.
    - _Requirements: 1.8, 15.5_

- [x] 16. Declare the checks of brokenspoke-analyzer **(with a person)**
  - In a separate pull request in `PeopleForBikes/brokenspoke-analyzer`, add an
    "Acceptance checks" section to its `CLAUDE.md` for `bna-bench`, in the form
    of design §8, with commands tried there first.
  - _Requirements: 16.1, 16.2_

- [x] 17. Document phase 3
  - `README.md`: `pfb-verify`, how a repository declares its checks, and the
    layout. `CLAUDE.md`: the skill and the agent. `SECURITY.md`: the check runs
    the branch's code on the contributor's machine. `CHANGELOG.md`.
  - _Requirements: 11.6, 15.8, 16.2_

- [x] 18. Checkpoint - Phase 3
  - Run `just fmt-md`, then `just ci`.

- [x] 19. Run phase 3 for real **(with a person)**
  - `/pfb-verify` on a spike pull request whose result is known, on a branch
    with a planted error, and with the database stopped halfway. Record the runs
    in `specs/0003-software-factory/findings.md`.
  - A check started on the number of a real pull request, with its comment, was
    run on phase 3's own (`findings.md` §3.12), before its review was fixed. Run
    the merged version on another one before a release.
  - _Requirements: 15.2, 15.3, 16.3, 16.5_

### Phase 4: Review-and-fix loop

- [x] 20. Check the assumptions of phase 4 **(with a person)**
  - Check that `/code-review high --include-pre-existing <base>...<branch>` runs
    on a local branch without a prompt, and that a finished agent can be
    continued with `SendMessage`. Check that an agent's commands see the
    `CLAUDE_CODE_SESSION_ID` of the main session. Record the results in
    `specs/0003-software-factory/findings.md` and apply the design's fallbacks
    if needed.
  - _Requirements: 3.1, 17.1, 17.3_

- [x] 21. Share the triage rules
  - Move the classes of Step 3 of `plugins/pfb-sdld/skills/pfb-review/SKILL.md`
    to its `references/review-triage.md`, without changing how `pfb-review`
    works: it still asks the user about a finding it cannot classify. List the
    reference in `scripts/test_skill_references.py`.
  - _Requirements: 12.1, 17.2_

- [x] 22. Write the agents of the loop
  - [x] 22.1 Create `plugins/pfb-sdld/agents/reviewer.md`, without Edit or
        Write: check each finding against the code, classify it, flag a
        suspected vulnerability, return a `review` result. Check its tools in
        `scripts/test_skill_references.py`.
    - _Requirements: 17.1, 17.2, 17.7, 17.8, 18.5, 20.1_
  - [x] 22.2 Create `plugins/pfb-sdld/agents/implementer.md` (design §7):
        implement from a skill's autonomous path, or fix the findings it is
        given; dispute one with a reason; run the quality command; commit; never
        publish; return an `implement` or `fix` result.
    - _Requirements: 3.5, 6.1, 17.3, 17.6, 20.1_

- [x] 23. Write `pfb-review-local-fix`
  - [x] 23.1 Create
        `plugins/pfb-sdld/skills/pfb-review-local-fix/references/review-loop.md`
        (design §9): the rounds, at most three reviews, the comparison of the
        branch before and after a review, `cost` after each round, the disputed
        and unclear findings, the failed acceptance check, the hard stop, and
        the older problems with their duplicate search.
    - _Requirements: 5.1, 14.2, 15.6, 15.7, 17.1, 17.3, 17.4, 17.5, 17.6, 17.7,
      17.8, 17.9, 18.1, 18.2, 18.3, 18.4, 18.5, 18.6, 18.7_
  - [x] 23.2 Create `plugins/pfb-sdld/skills/pfb-review-local-fix/SKILL.md`,
        with `disable-model-invocation: true` and copies of `autonomous.md`,
        `run-results.md`, `github-output.md` and `review-triage.md`. Its
        description says that it reviews a local branch and fixes what it finds,
        and points to `pfb-review` for a pull request. It runs gate checks 2, 5
        and 8, accepts `--limit`, and writes nothing on GitHub.
    - _Requirements: 1.8, 14.1, 17.10, 20.2, 20.3_
  - [x] 23.3 In every copy of `autonomous.md`, add the parts of publication that
        depend on a review: the issues for older problems, `review/agent`, and
        the "Review" and "Left for a person" sections.
    - _Requirements: 6.2, 9.4, 9.5, 17.6, 17.9, 18.1, 18.6, 18.7_
  - [x] 23.4 In `scripts/test_skill_references.py`, list the new copies (with
        23.2), and check that the skill cannot be invoked by the model and that
        the issues for older problems carry `ai/authored` and neither `ai/ready`
        nor a milestone.
    - _Requirements: 1.8, 7.2, 18.1, 18.4_

- [x] 24. Document phase 4
  - `README.md`: `pfb-review-local-fix` and how it differs from `pfb-review`,
    and the layout. `CLAUDE.md`: the skill and the agents. `SECURITY.md`: issues
    filed without approval, and vulnerabilities kept off GitHub. `CHANGELOG.md`.
  - _Requirements: 11.6, 17.10, 18.5_

- [x] 25. Checkpoint - Phase 4
  - Run `just fmt-md`, then `just ci`.

- [x] 26. Run phase 4 for real **(with a person)**
  - `/pfb-review-local-fix` on a branch with two planted problems: one to fix,
    one older. Record the run in `specs/0003-software-factory/findings.md`.
  - _Requirements: 17.2, 17.3, 17.8, 17.10_

### Phase 5: Orchestrator

- [x] 27. Write the orchestrator
  - [x] 27.1 In every copy of `autonomous.md`, add gate check 7 (what the
        repository checks need), and the parts of publication that depend on the
        acceptance check: its results, a modified repository check, and a check
        that could not run, with `ai/needs-human`.
    - _Requirements: 6.2, 16.4, 16.6, 16.7_
  - [x] 27.2 Create `plugins/pfb-sdld/skills/pfb-run/SKILL.md` (design §10),
        with `disable-model-invocation: true` and copies of `autonomous.md`,
        `run-results.md`, `github-input.md`, `github-output.md`,
        `acceptance-check.md`, `review-triage.md` and `review-loop.md`: the
        order of the steps, each one announced and saved, `cost` between them, a
        failed criterion sent back to the loop, and a missing result treated as
        a hard stop.
    - _Requirements: 1.8, 14.2, 15.6, 15.7, 19.1, 19.2, 19.3, 19.4, 19.5, 19.6,
      19.7, 20.2, 20.3_
  - [x] 27.3 In `scripts/test_skill_references.py`, list the new copies (with
        27.2), and check that the skill cannot be invoked by the model. In
        `scripts/test_pfb_run.py`, test a whole run's results and report:
        implementation, two reviews, a fix, a failed then passed check.
    - _Requirements: 1.8, 13.2, 13.3, 19.3, 20.1, 20.3_

- [x] 28. Document phase 5
  - `README.md`: `pfb-run`, the typical flow and the layout. `CLAUDE.md`: the
    list of skills. `SECURITY.md`: the whole chain under "Autonomous runs".
    `CHANGELOG.md`.
  - _Requirements: 11.6, 19.1, 19.2_

- [x] 29. Checkpoint - Phase 5
  - Run `just fmt-md`, then `just ci`.

- [ ] 30. Run phase 5 for real **(with a person)**
  - `/pfb-run` on one issue and on one merged specification. Compare the reports
    with the spike's runs and record them in
    `specs/0003-software-factory/findings.md`.
  - Done on an issue (`findings.md` §3.18). Left: a merged specification, since
    none was available. A candidate: `packages/lib/specs/0002-hybrid-detour` of
    brokenspoke-analyzer, until PeopleForBikes/brokenspoke-analyzer#1418, which
    implements it, is merged.
  - _Requirements: 16.6, 19.1, 19.2, 19.7, 13.3_

## Notes

- **Before task 1**: the three specification documents must be reviewed and on
  `main`. The `software-factory` branch holds the skills as of 1.2.0, so merge
  `main` into it before opening that pull request.
- **One phase at a time**: give each phase its own branch from an up-to-date
  `main`, such as `0003-software-factory-phase-1`, and start it with
  `/pfb-spec-implement specs/0003-software-factory`, naming the phase and the
  branch. Stop at the end of the phase, and start the next one after the merge.
- **Interactive only**: these tasks change skills, agents, settings and
  `CLAUDE.md`, which always stop an autonomous run. The factory cannot build
  itself.
- **Commits that pass**: `scripts/test_skill_references.py` fails when a copy
  exists without being listed and mentioned in its `SKILL.md`. Commit a
  reference, its copies, the mentions and the test's list together.
- **Permissions**: task 3 holds the only change to the shared permissions. If
  another one or a nono grant seems needed, stop and ask.
- **Releases**: the version changes in a separate pull request after a phase, as
  today. The release note of phase 1 asks contributors to run
  `just sync-claude-settings <project> force`.
- **After the last phase**: `/pfb-learning specs/0003-software-factory` reviews
  `findings.md`. Propose to record there that the script and the agents exist
  once in the plugin, an exception to
  `specs/learnings/architecture-decisions/shared-skill-references-are-copied.md`.
