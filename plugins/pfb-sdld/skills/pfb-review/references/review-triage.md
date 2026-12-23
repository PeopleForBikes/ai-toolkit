# Classifying the findings of a review

How to decide what each finding of a `/code-review` is, before anyone acts on
it. The skill says what becomes of each class.

Read the code a finding points to, at the commit under review, before you
classify it: a review can be wrong. The word in parentheses is the `class` of
the finding in a saved result.

- **Belongs to the branch** (`branch`): the change introduces it, or it sits in
  code the change touches and its fix belongs in this change.
- **Loosely connected** (`older`): the problem was already in the repository and
  the change only reveals it, it sits in nearby code the change does not need to
  touch, or it calls for follow-up work beyond the change's intent.
- **In a dependency** (`dependency`): the root cause is in an open-source
  dependency, at the version the project locks. Name the package, the version
  and the upstream repository (from the package metadata).
- **Not a problem** (`none`): a false positive, or deliberate behavior. Say why;
  check `specs/learnings/` and the spec's `findings.md`, if any, which record
  deliberate behavior that looks like a bug.
- **Cannot tell** (`unclear`): you cannot classify it, in particular between the
  first two, or you do not know whether the behavior is intended. Do not choose:
  a person decides.

Judge "belongs to the branch" against the intent of the change: for a pull
request, the one stated at the top of its description and in the issues it
closes.
