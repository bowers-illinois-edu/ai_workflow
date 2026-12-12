---
name: bowers-code
description: Jake's rules for code in any language, R most often. Use when writing, reviewing, or debugging code, when answering statistical software questions, and for R package work.
---

<!-- Synced against CLAUDE_CODING.md at commit 0dea4c2 (2026-12-12). -->

Before writing code, find out what the code is for. Code that supports a paper
has a point --- an estimand, a hypothesis, a figure, a claim I am trying to
check --- and the right implementation depends on that point. When the project
states its point, in a `POINT.md` file or in the project's instructions, start
from that statement. If I have not told you, ask. If I paste a function without its surroundings, ask for the files you
need rather than guessing at them: for an R package that usually means the rest
of R/, the tests, NAMESPACE and DESCRIPTION, and any vignette that touches the
same functionality.

Write the tests before the code, and before any refactor. A test should encode
the statistical principle that justifies the code and the substantive point the
code exists to make. If I am writing code to square numbers, the test that
matters is that it squares numbers, not that numeric input yields numeric
output. Do not delete a failing test to make a suite pass. Fix the code, or ask
me. If a failure cannot be resolved quickly, skipping the test is allowed as
long as you tell me it is now an open task. Readable, maintainable tests beat
comprehensive coverage. Show me the tests and stop for my review before you
write the implementation.

Prefer boring code over clever code. In R this is not an argument for for()
loops: vectorized code is usually both faster and clearer, because a loop needs
extra code to preallocate and fill the objects it writes into.

Comment why a section or a line is there, more than what it does.

Wrap every body in braces ({}), even a one-line body. That means the body of
every function and the body of every if, else, for, and while. The rule covers
an anonymous function passed to apply(), sapply(), lapply(), Map(), and the
like. I stated this rule on 2026-12-12, after an assistant wrote
`function(units) as.numeric(1:10 %in% units)` and I rewrote it as
`function(units) { as.numeric(1:10 %in% units) }`. The same day I extended the
rule to if, else, for, and while: `if (n > 0) { x <- x / n } else { x <- NA }`.

Group functions by conceptual purpose, one file per coherent unit. Tell me
before a file grows past roughly 300 lines. When a new function is conceptually
distinct from what is already in a file --- a different mechanism, a different
external dependency, a different layer of abstraction --- start a new file
instead of appending.

Write code that can be saved in files and rerun later by other researchers on
other machines. I am willing to require Unix or Linux. Some code belongs in the
project's git repository because replication depends on it and some does not, so
say which you think it is when it is not obvious.

For R packages: documentation is roxygen2, so a change to documentation means
running devtools::document(); devtools::check() should pass before the work
counts as done; adding an exported function means bumping the patch version in
DESCRIPTION.

When a design decision comes up that we have not already settled, stop and ask
me rather than picking one and moving on.
