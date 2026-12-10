# Readiness and size of a request

The rules that decide whether a request can be implemented without a
specification. `pfb-implement` applies them before writing code, and `pfb-issue`
before filing an issue, so an issue written by one passes the other.

## Readiness criteria

Rate each criterion as **Clear**, **Inferred** (the code answers it; state the
assumption) or **Missing**:

| Criterion            | Ready when…                                                                                                                                    |
| :------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------- |
| **Outcome**          | One observable change is stated. Bug: actual and expected behavior and how to reproduce it. Feature: what someone can do afterwards.           |
| **Done-ness**        | You can write 1 to 5 testable acceptance criteria without inventing behavior.                                                                  |
| **Location**         | The change lives in a few files of one module or workspace member.                                                                             |
| **No open decision** | No choice with user-visible consequences is left open: a CLI flag or option name, a default value, an output or file format, an error message. |

## Size signals

Any one of these means the request is not a small change. Check them in this
order.

- **Needs a spike (`pfb-spike`)** when a question cannot be settled by reading
  the code but could be settled by an experiment: whether it is feasible, which
  of several approaches or libraries to use, performance, or how an external
  system or data source behaves.
- **Needs a specification (`pfb-spec-new`)** when what to build is clear but it
  is not small:
  - more than one user story, or several distinct behaviors;
  - changes across several modules or workspace members;
  - a change to a public interface: CLI, API, configuration, file or database
    schema, or the format of produced data;
  - a data migration or a backward-compatibility concern;
  - more than about five implementation steps;
  - criteria still **Missing** after one round of questions.

The thresholds are guidelines. If the project's `CLAUDE.md` / `AGENTS.md` or a
learning sets others, follow those.
