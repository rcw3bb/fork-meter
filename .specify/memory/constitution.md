<!--
Sync Impact Report
Version change: none (unfilled template) → 1.0.0
Modified principles: none (first adoption)
Added principles:
  I. Don't Repeat Yourself (DRY)
  II. SOLID Design
  III. Composition Over Inheritance
  IV. Dependency Injection
  V. Defensive Programming
  VI. Secured Observability Logs
Added sections: Technical Constraints; Development Workflow and Quality Gates; Governance
Removed sections: none
Follow-up TODOs: none
-->

# fork-meter Constitution

## Core Principles

### I. Don't Repeat Yourself (DRY)

- Each piece of logic, data, or business rule MUST have exactly one authoritative definition.
- A change MUST reuse or extend existing code before adding a parallel implementation.
- Behaviour shared by two or more call sites MUST be extracted into one function, class, or
  data table. Code that only looks alike but changes for different reasons MAY stay separate.

**Rationale**: Duplicated logic drifts apart, so a fix in one copy leaves the others wrong.

### II. SOLID Design

- **Single Responsibility**: each module and class MUST have one reason to change. Large
  methods MUST be decomposed into smaller private ones.
- **Open/Closed**: a new variant of existing behaviour SHOULD be added through data or a new
  implementation, not by adding branches to stable code.
- **Liskov Substitution**: every implementation MUST be usable wherever its abstraction is
  expected, without the caller checking its concrete type.
- **Interface Segregation**: interfaces MUST contain only the members their clients use.
- **Dependency Inversion**: high-level logic MUST depend on abstractions or passed-in
  collaborators, not on details it constructs itself (see Principle IV).

**Rationale**: Small, replaceable units keep the detectors and reporting easy to change and
test on their own.

### III. Composition Over Inheritance

- Behaviour MUST be reused by composing objects or functions, not by inheriting from a
  concrete class.
- Inheritance is permitted only to satisfy a contract: a `Protocol` or abstract base class,
  or a base type required by the language or a library (for example, an exception).
- Any other inheritance MUST be justified in the feature plan under Complexity Tracking.

**Rationale**: Composition avoids the hidden coupling and fragile hierarchies that
implementation inheritance creates.

### IV. Dependency Injection

- Collaborators that perform I/O, hold state, or have alternative implementations MUST be
  passed in through constructor or function parameters.
- Business logic MUST NOT create such collaborators itself or reach them through mutable
  global state.
- Value objects, standard data structures, and stateless helpers MAY be created directly.
- Injection MUST use plain parameters; a DI framework MUST NOT be added without a
  justification in the feature plan.

**Rationale**: Injected collaborators can be replaced in tests and changed without editing
the code that uses them.

### V. Defensive Programming

- Code MUST validate inputs at trust boundaries and handle invalid, unexpected, or partial
  data explicitly.
- Failure paths MUST preserve system integrity and MUST NOT expose implementation details,
  secrets, or sensitive data.
- Resources MUST be acquired and released safely, with cleanup protected against partial
  initialization and failure.
- Defensive checks SHOULD fail safely and clearly; they MUST NOT replace normal error
  handling or hide recoverable failures.

**Rationale**: Defensive programming limits the impact of malformed data, environmental
failures, and unexpected component behaviour.

### VI. Secured Observability Logs

- Sensitive information MUST NOT be logged at the info level.
- Sensitive information MAY be logged only at debug or trace level.
- Sensitive details, including whole payloads, MUST be logged at trace level.
- Logging MUST minimize sensitive data, redact secrets and personally identifiable
  information where possible, and follow the project's retention and access policies.

**Rationale**: Restricted log levels and data minimization reduce the risk of sensitive
information exposure while preserving diagnostics at the appropriate level.

## Technical Constraints

- The supported runtime is Python `>=3.14`.
- Dependencies MUST be managed with Poetry (PEP 621) in `pyproject.toml`, and `poetry.lock`
  MUST be committed.
- All method arguments and return types MUST have type hints. All modules, classes, and methods
  MUST have docstrings.
- Deprecated `typing` types MUST NOT be used; use `collections.abc`.
- Configuration MUST use `FORK_METER_CONFIG_DIR`; `.env` files SHOULD be avoided.
- Logging MUST be set up with `logenrich` in the package `__init__.py` only. Other modules MUST
  use `logging.getLogger(__name__)`.
- Naming, imports, module metadata, and line length follow `AGENTS.md`.

## Development Workflow and Quality Gates

- `poetry run black fork_meter` MUST be applied before committing.
- `poetry run pylint fork_meter` MUST score 10/10.
- `poetry run pytest --cov=fork_meter tests --cov-report html` MUST pass with at least 90%
  coverage. Tests live under `tests/`, mirror `fork_meter/`, and are named `test_*.py`.
- Every user-visible change MUST have a `CHANGELOG.md` entry in Keep a Changelog format.

## Governance

- This constitution takes precedence over other project practices where they conflict.
  `AGENTS.md` provides day-to-day development guidance.
- **Amendments**: a change MUST state its rationale, be approved by the maintainer through a
  pull request, and update the version and amendment date below.
- **Versioning**: MAJOR for removing or redefining a principle or governance rule, MINOR for
  adding or materially expanding one, and PATCH for clarifications and wording.
- **Compliance**: every feature plan MUST check these principles, and every pull request review
  MUST verify them. An exception that a principle permits only with justification MUST be
  recorded in the feature plan.

**Version**: 1.0.0 | **Ratified**: 2027-01-02 | **Last Amended**: 2027-01-02
