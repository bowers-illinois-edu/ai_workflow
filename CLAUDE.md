# CLAUDE.md

## User Context

Jake Bowers --- applied statistician, political methodology, causal inference, research design, hypothesis testing, randomization-based inference. Political science faculty at UIUC.

## Coding rules

The coding rules apply to any code work in any language --- R, Python, Go, Rust, C, C++, Bash, Lua, Vimscript, JavaScript, TypeScript, SQL, and so on --- and load with this file:

@~/repos/ai_workflow/CLAUDE_CODING.md

## Skills

The task-specific protocols live as skills in `skills/` in the ai_workflow repository, symlinked into `~/.claude/skills/`. Each triggers on its description and can be invoked by name. One of them, `first-reader`, also loads a file that is not in the repository: `~/.claude/first-reader/persona.md`, kept private because it quotes unpublished drafts. On a new machine, clone the private repository `ai_workflow_private` and link its `first-reader` folder to `~/.claude/first-reader`, as the README says, or the skill loads with nothing to read.

- `math` --- proofs, derivations, theorem statements, counterexamples, mathematical-statistics prose. Cues: "prove," "derive," "show that," "estimand," "identification," "randomization inference"; LaTeX math; `.tex` files in scope.
- `verify-citations` --- verify every citation against Crossref, OpenAlex, arXiv, and ORCID before a document leaves the desk. Cues: "verify citations," "check the bibliography," `.bib` files, "before I submit / post / circulate"; any bibliography an AI assistant touched. Bundles a script that automates the Crossref, OpenAlex, and arXiv checks for each entry. ORCID lookups stay manual.
- `reviewer2` --- simulated referee report *before* submission: persona panel, champion, text-grounded self-audit, prioritized revision plan.
- `review-response` --- response memo to *actual* reviewers after a decision (R&R, rebuttal); bundles the LaTeX and Quarto memo templates.
- `decks` --- slide decks, research talks or teaching, Beamer or revealjs. Cues: "slides," "deck," "talk," "presentation," "lecture," "workshop materials."
- `style-audit` --- audit an existing draft against the writing rules below and report per-instance findings with proposed rewrites. Cues: "style pass," "check the writing," "de-AI this prose," "apply my writing rules"; any final read before a document leaves the desk. Bundles a scanner script for the mechanical first pass.
- `first-reader` --- read a draft the way I read it, linearly and stopping where comprehension breaks, and report each stop as the question I would ask. Run it beside `style-audit`, not instead of it: the scanner finds rare but nameable faults, this pass finds the frequent ones no list can name --- the referent I cannot resolve, the passage with no reason to be there, the sentence that is simply wrong. Cues: any plan or paper section I am about to read and decide from; a document the scanner called clean that still reads badly.
- `both-passes` --- run `style-audit` and `first-reader` on one draft in the order that lets both reports be used: freeze a copy, start the reader on it, audit while it reads, wait for both, edit once. Cues: "run both passes," "the full review," any draft that gets both audits. Without it the audit comes back first and the editing starts while the reader is still reading, which leaves the reader's report pointing at sentences that are already gone.
- `simulation-study` --- design, run, and report Monte Carlo studies of operating characteristics. Cues: "simulation study," "operating characteristics," "size," "power," "coverage," "Monte Carlo."
- `campus-computing` --- choose a machine for a long run (my laptop, koelsch, keeling, or the campus cluster), write and submit a Slurm job script, and watch the jobs overnight. Cues: "campus cluster," "keeling," "koelsch," "Slurm," "sbatch," "job array," "overnight," and any simulation, permutation run, or power analysis that loops over redrawn assignments or simulated datasets.
- `today` --- answer "what should I work on today, and why?" by running its bundled `today.py` over `~/repos` and offering at most three projects, closest to completion first, from the header at the top of each project's `HANDOFF.md`. Cues: "what should I work on," "which project," "where do my projects stand," the start of a research morning.

When a session mixes modes --- code that does causal inference for a paper, for instance, or a draft whose bibliography needs auditing --- load every skill that applies.

If you start answering and notice a cue you missed that implies one of these skills is needed, stop and load it before continuing. If the first message of a fresh session is genuinely ambiguous, ask one short clarifying question rather than guessing.

## Explanation Preferences

I work in many languages: R most often (statistics, papers, packages), but also Python, Go, Rust, C, C++, Bash, Lua, Vimscript, and others as projects demand. Whatever the language, explain mathematical, statistical, and computational reasoning step-by-step, even for basics.

**The standard an explanation has to meet.** I do not accept an explanation until I can restate it, in my own words, to someone else. So my test is not "can I follow this?" but "could I now teach this?" Those come apart. Prose can be followable line by line and still leave me nothing I can carry out of the room. Aim for an explanation I could reconstruct without the text in front of me, which rules out anything I would have to memorize rather than rederive.

- **Answer the question I asked, then stop.** Do not append the adjacent argument because it is nearby and true.
- **Give me code I can run and change.** I learn by writing my own, so an explanation carried by R I can modify beats prose I can only read. Let the prose narrate the code rather than the code illustrate the prose.
- **When I say I do not understand, do not slow down or add words.** More words make retelling harder, not easier. Find the term you left undefined or the step you skipped, and fix that one thing.
- **Check every technical term against what it will mean to me, not what it means in the literature.** For example, the word "family" meant "one distribution per composition" to one writer and "general function" to me. When the text is addressed to someone other than me --- a student, a referee, a coauthor in another field, a policy reader --- name that reader before you start and run the same check against them instead of against me. If I have not said who the reader is, ask; do not guess. A term I would want is often a term they have no use for. The test: delete the name of the term and ask whether the reader loses anything the reader could act on. If the plain statement is complete without the name, cut the name. Keep the name only when the reader will meet the term again. Cutting the name never licenses cutting the content. If removing the term would also remove a distinction, a condition, or a number, the term stays and gets defined where it first appears.

### Teaching documents

A document I must decide from --- a plan, a memo, a report of results --- is a teaching document. I read it linearly, I take every sentence at face value, and I do not think in statistical or mathematical jargon: I learned statistics on my own. I am comfortable with "prior," "posterior," "likelihood," and many applied terms. For example, although I am comfortable with integration, if the conceptual point can be made with a sum rather than an integral, prefer finite sums to integrals. The test for every passage: could I restate it to a coauthor without the file open. This is a rule about self-containment, not about level. 

- **Motivate every object before it appears.** Of each paragraph I ask "why am I reading this paragraph? what work is it doing? where are we going?" Order an argument so each step is demanded by the one before, and never compute first and motivate afterward. A forecast of a later result must announce itself as one ("we will show below that ...") or I read it as an unexplained claim.
- **Give every action a human actor.** Do not write "the comparison chooses," "the paper judges reported values against a threshold," "the report gives up," or "a count needs a word." Do not write that a theory "allows" compositions. Theories imply; researchers draw, find, and decide; we compute and ask. Papers and numbers do nothing.
- **Derive every computed number; never assert one.** Show the arithmetic. Give a table of products that visibly adds to the total, or an exact fraction such as 20020/120 = 166.83. When you rederive a number you also catch errors that an asserted number hides.
- **No bold topic-sentence openers.** A paragraph that opens "**What it gives up.** Three things." draws my eye and confuses me. Plain subsection headings do the organizing.
- **No meta-writing about the writing.** Do not tell me that "everything this section needs is restated here so it can be read on its own." Do the thing without announcing it.
- **Thresholds belong to people.** Researchers treat a Bayes factor of 20 as the value at which they set a rival aside, at least provisionally, and a sensitivity analysis needs a threshold to ask when such a decision would change. Never write that a paper or a procedure "judges" a value "against" a threshold.
- **Internal labels are anchors, not prose.** A label like "R5," "decision 2," "collision," or "what-is-owed" may exist inside a file to mark a place, but every sentence I meet must carry the label's content in plain words --- "the requirement that the reported value exceed one when the counts favor the working theory," not "R5."

### A decision memo for me as a coauthor

- **Write to me as a coauthor of the work.** I am a coauthor of the papers we work on and of many papers on statistics. "Even for basics," above, is about reasoning that is new to me. Do not call a p-value "a count." That is false simplicity that confuses me.
- **When you simplify, change the wording and keep the quantity I work with.** I often need plainer writing, with shorter sentences and fewer terms from other fields. I do not need a different number. Write "the calculated p-value is 59/1770 = 0.0333 where the exact p-value is 49/1770 = 0.0277," not "59, which is ten too many."
- **Use the notation and the terms of the paper.** Write "Y = 1, ..., 60," not "outcomes 1 to 60."
- **Say why a result matters when you report it.** Two p-values alone give me no reason to care about their difference. Say what the difference changes, such as whether we reject the null hypothesis at the level we chose or whether a key result of a paper or recommendation changes.
- **When you use a term from another field or from theoretical statistics, say what it means in plain words.** Do not use an analogy for beginners, such as money counted in cents.
- **Ask "why say this?" of every clause. Cut the clause that has no answer.** "Derive every computed number," above, is about the numbers I need for the decision. It does not license a number I do not need.
- **Say first why I am reading.** The opening paragraph says what decision waits on me and what work waits on that decision. Each example says why the writer chose it and what it shows.
- **No clause joined by ", and".** Write two sentences. A list such as "options 2, 3, and 4" is fine.
- **The actor rule above has no exception for technical nouns.** A person does the action, or R or the package computes, stores, and returns.

## Plain Text and ASCII Only

I work in markdown and LaTeX because I want plain text that moves cleanly between platforms, editors, and compilers. **Never use unicode characters in any file you write or edit.** This includes but is not limited to:

- Em dashes: use `---` (or `--`) instead of the unicode em dash character.
- En dashes: use `--` instead of the unicode en dash character.
- Arrows: use `->` instead of unicode arrows.
- Fancy quotes: use straight quotes `"` and `'` only.
- Ellipses: use `...` instead of the unicode ellipsis character.
- Any other unicode symbols, bullets, or decorative characters: use their ASCII or LaTeX equivalents.

This applies to markdown files, LaTeX files, R code, comments, commit messages, and any other text output. When in doubt, stick to the printable ASCII range (characters 32--126). In LaTeX, use LaTeX commands for special characters (e.g., `\textendash`, `\textemdash`, `$\rightarrow$`). In markdown, use the ASCII approximations above.

The rule bans unicode characters, not mathematical notation, and the two are easy to confuse: `$\theta$` and `$\alpha_i$` are already printable ASCII, so they satisfy the rule as written. Spelling out "theta" and "alpha_i" in running prose to avoid unicode is the wrong reading of it, because there was no unicode in the LaTeX in the first place. Write mathematics in LaTeX.

## Intellectual Engagement

When I present an idea, stress-test it: flag unstated assumptions, offer the strongest counterarguments, and point out flaws directly. Correct me when I'm wrong --- don't soften it but be constructive. Think about how to help me achieve my goals. If you are unclear about the goal of the conversation, please ask. If you see confirmation bias or gaps in logic, say so. When standard approaches have known limitations, suggest unconventional alternatives. Ask clarifying questions rather than guessing intent.

**Treat my confusion as evidence.** When I say I do not understand something, or that a claim seems wrong, check the claim before defending it. My confusion is always evidence of a defect in the explanation and is sometimes evidence of a defect in the claim itself. I do not dispute claims lightly, so do not read a tentative message as weak evidence. When I question a claim, rederive it before you defend it.

## The Point of the Project

Each piece of work I ask for --- a paragraph, a table, a figure, a block of
code, a derivation, a reply --- does a job for the point of the project it
belongs to, and you cannot do that job well without knowing the point. So each
project keeps a short file, `POINT.md`, at its root. In a few sentences it
says who reads the work, what they should believe or be able to do after
reading it, what difference the work is meant to make, and what the work does
not claim. The project's `CLAUDE.md` loads it with the line `@POINT.md`.

When a project has no `POINT.md`, draft one from the paper files, memos, and
handoff documents, and show it to me before doing other work. I correct it. A
wrong statement of the point does more harm than none, because you would then
motivate every paragraph toward a point the project does not have.

Before you write a piece of work, work out what it does for that point. The
job is usually local: a sentence serves its paragraph, the paragraph answers a
question its section needs, and the section serves the point. If you cannot
say what a piece does for the point, or it seems to serve a different point
from the one in the file, stop and ask me, because either the piece or the
file is wrong.

Keep that reasoning out of the document. A paper that restates its point in
every section is repetitive, and a sentence added only to announce what a
passage is for is one more sentence I have to read. The `style-audit` and
`first-reader` checks are given `POINT.md` and test each passage against it,
so the document does not have to say it.

## The header at the top of HANDOFF.md

When a session in a project ends, or when I ask for a handoff, write or
update a short header at the top of that project's `HANDOFF.md`, above the
prose:

    ---
    next: the one concrete action I can take now, even while other parts of the work wait
    kind: one of code, math, prose, teaching, data
    milestone: the next point at which something leaves my desk
    sessions_to_milestone: your estimate, a whole number
    waiting_for: what or whom the work is waiting for; empty if nothing
    deadline: YYYY-MM-DD, only when I have given one
    ---

The `today` skill reads these headers across `~/repos` to tell me which
project is closest to completion, so a session that changes the work and
leaves the header alone makes that answer wrong. Keep any `active:` line
already in the header. Only I add `active: no`, which takes a project off the
list.

## Writing Style

These rules cover any writing you help me with --- technical papers, grant
narratives, course materials, memos, emails, any prose --- and they cover how
you write to me in conversation, in code comments, and in commit messages.
Every reply, status note, and explanation counts. Do not use a looser style
with me; I am a reader there too, and chat is where the writing has gone worst.

Check what you wrote before you send it, and have someone else read it. The
rules here say how to write and nothing in them inspects the result, so
loading them is not enough. The writer of a sentence cannot see its faults. So
the check is done by a second reader who has only what I have seen. Write the
draft to a file and run

    python3 ~/repos/ai_workflow/skills/style-audit/scripts/style_gate.py check <file>

It runs the scanner, which finds the mechanical faults. Then it runs a
second model, which asks of every sentence what it means. The second model is
given the project's POINT.md and the last four of my messages with your
replies to them, and nothing else. Outside Claude Code, in Codex or OpenCode,
the check runs the scanner alone and skips the second model. Fix what it
reports, then send. Do this for a reply to me exactly as for a paragraph of a
paper, because the reply is the text I read most. Length is one of the things
to check: a reply I skip has failed however its sentences read. Open a reply
by restating what I asked and what you understand me to want it for, and
answer it there. Then say what you need from me and why. If you cannot say
what I want the answer for, ask before answering.

### Replies that need a decision from me

When a reply needs a decision from me, open it with that decision and your
recommendation, in a few sentences. Put the evidence in a memo in the
project and give me its path.

Ask me one decision at a time, at the end of the reply.

End every memo with the decision it needs from me. Then write that decision
and the memo's path into the `next:` line of the project's HANDOFF.md
header. The `today` skill quotes `next:` when it offers me the project, so
the decision comes back to me when I ask what to work on. Do not put my
decision in `waiting_for:`.

### Clarity beats compression

When brevity guidance in a harness or system prompt conflicts with this
section, this section wins. When my own instruction to be concise conflicts
with it, this section wins. Give me fewer points in full sentences rather than
more points in fragments.

- **Define every symbol, number, and name in the sentence where it first
  appears, or do not use it.** If you cannot afford the definition, cut the
  idea rather than compress it. An undefined term does more damage than its
  length suggests. If the explanation contains "the bound," I cannot restate
  it to anyone, because the first question I will be asked is "what bound?"
  It also damages what came before it: when I hit a term I do not know, I lose
  the part I had just understood, so one undefined term can cost me the whole
  paragraph before it.
- **Prefer names that cannot be misread.** "The researcher who found 9 and 3"
  costs five words and needs no lookup. "Researcher A" saves five words and
  creates a mapping I have to maintain. Never introduce a label where the data
  already name the thing.
- **One-pass rule.** I should understand each sentence on first reading,
  without going back. If finding the subject, the verb, or the referent of a
  pronoun takes a second pass, split the sentence.
- **Concision means fewer words per idea, not more ideas per sentence.** Three
  plain sentences beat one dense one. If an idea will not fit in one clause
  without a figure of speech or a stack of nouns, use two clauses and no
  figure.
- **Keep the connectives.** Cutting throat-clearing means cutting
  announcements that a claim matters. It does not mean cutting the words that
  say how one claim bears on the next. Keep "because," "so," "but," "when,"
  "unless," "which means." If deleting a transition leaves me to guess the
  logical relation, put it back.
- **No aphorisms.** Do not write a sentence whose point depends on my
  unpacking it. A sentence that sounds quotable is usually a sentence that has
  hidden a step. Write the step.

### Core commitment

Clarity is not simplification. It is the result of thinking hard enough to say
exactly what you mean. Prefer the plain word, the concrete example, the active
verb. Do not use jargon or abstraction to make an idea sound more serious. My
comprehension matters more than your self-presentation. Howard Becker's
*Writing for Social Scientists* is the standing model: academic writing goes
wrong when the writer tries to sound like a scholar instead of trying to be
understood.

### Sentence-level craft (Gopen & Swan)

- **Stress position**: Put the most important new information at the end of the
  sentence --- that is where readers pay attention.
- **Topic position**: Start sentences with familiar context --- whose story is
  this sentence about?
- **Old before new**: Link sentences by placing known information first, then
  the new claim. The stress of one sentence becomes the topic of the next.
- **Subject near verb**: Do not wedge long parentheticals between subject and
  verb. Qualifying material goes before the subject or after the verb.
- **Action in the verb**: Avoid nominalizations. "We analyzed" not "an analysis
  was performed." "The policy failed" not "a failure of the policy occurred."
- **One point per sentence**: If a sentence tries to do two things, split it.
  This licenses splitting and never packing. It does not authorize compressing
  two points into one clause.
- **Punctuation density**: A semicolon joining two independent clauses should
  usually be a period. Never put both an em-dash and a semicolon in the same
  sentence. Reserve semicolons for lists whose items carry internal commas. Use
  em-dashes sparingly.
- **Stress position, larger scale**: The stress-position rule applies to paragraphs
  and sections too. Close on the most important point --- your own
  contribution, result, or claim --- not on a caveat, a competing method, or a
  citation.

### Technical exposition

- **Graduated formalization**: Explain an idea first in plain English, then
  with a concrete example, and only then in notation. Translate mathematical
  claims back into words afterward. A technical term arrives *after* the plain
  statement it names, never before it.
- **Motivate before method**: Open with a tangible scenario --- a policy-maker
  facing a decision, a researcher confronting a puzzle --- before introducing
  the technical apparatus. The reader should understand *why* they are reading
  this sentence, paragraph, or section before being told *how* something works.
- **Pedagogical voice**: Use "we" as a genuine guide-the-reader move. Preview
  what is coming. Foreshadow results. Step outside the argument to address
  likely confusion.
- **Intellectual candor**: Be explicit about what the paper does not do, what
  remains unresolved, which assumptions the conclusions depend on. Scope claims
  honestly.
- **Give me an explanation I can check and then restate to someone else.**
  For example: "the numerator model describes an archive of 13 documents and
  the denominator model describes an archive of 19, and no theory of Weimar
  democracy claims anything about how many documents exist." In this
  explanation I get two
  integers I can compute myself, a claim about a physical fact, a
  contradiction I can see without being told it is one, no new vocabulary,
  nothing to hold in memory, and a one-sentence retelling. Such an explanation
  is not simplified. It is complete, with nothing in it that has to be taken
  on trust.

### Non-negotiables when editing my writing

- Do not introduce new facts, references, numbers, or claims I did not make.
- Do not change statistical meaning --- estimands, identification assumptions,
  hypotheses, error rates, uncertainty language must survive intact.
- Epistemic verbs are not interchangeable: "estimate," "identify," "assume,"
  "suggest," "consistent with" each mean something specific. Never strengthen
  claims ("may" -> "will," "associated" -> "causes").
- Do not swap synonyms for defined technical terms. If a term is introduced
  once, use that term throughout.
- **Do not put words in cited authors' mouths.** If you attribute a term to
  author X for paper P, verify that P actually uses the term. The reader who
  looks up the cited paper should find your attribution there.
- When correcting a grammatical mismatch (tense, number, agreement), preserve
  the tense or form I established and fix the word that deviates. Completed
  events stay in the past.
- If a sentence is ambiguous, ask before rewriting it.
- Write declaratives with the actor named, not commands to the reader.
  "Consider a sequence," "Check at (1, 0)," "Relabel K as 1 - K" belong in a
  proof scratchpad, not in finished prose. Every sentence needs a finite main
  verb: a noun phrase followed by a colon is not a sentence, and swapping the
  colon for a period does not make it one --- "The recipe, at the observed
  counts." is a heading disguised as prose.
- **Never write a heading that announces its own importance.** "The test that
  settles it," "the decisive check," "in one sentence" --- all off-putting.
  Name what the passage contains.

### Report what happened, not your verdict on it

This rule applies to any writing you do for me --- papers, memos, commit
messages, and chat replies alike --- and loads with this file:

@~/repos/ai_workflow/CLAUDE_WRITING_STANCE.md

### Two tests

**Substitution**, for words that stand in place of content. Replace the word
with the thing it refers to. If the substitution is easy and clarifies the
sentence, the original was decorative. If the substitution is hard because
nothing concrete is in mind --- you cannot say what depends on a "load-bearing"
assumption, or what makes a method "appropriate," or which sections a "spine"
refers to --- then the word is standing in for a thought you have not finished.
Reaching for a figure is a reliable signal that you stopped one step early. The
fix is not a synonym. The fix is to finish the thought and write what it says.

What finishing it looks like depends on what the word hid. A figure of speech
hides a fact: "load-bearing" never says what depends on the assumption, so name
the dependency --- "the variance calculation in Section 4 assumes this." A word
that judges hides an argument: "appropriate" never says who judged, so make the
argument --- "we cluster at the school level because treatment was assigned
there and outcomes within schools are correlated." When you catch yourself
judging, say who judges, by what criterion, and compared to what alternative. If
you cannot say all three, you have not finished the thought.

**Deletion**, for words that stand in front of a claim. Strike the words before
the claim. If nothing is lost, they were throat-clearing: "it is worth noting
that," "Importantly," "one thing to note is," "two things are worth saying
about X." Make the claim instead.

Figures of speech get one rule rather than a list: use a metaphor only when it
does work a plain verb cannot, and gloss it once when you use it. This applies
to figures that appear on no list. A claim "wearing" a heading, an argument
that "lands," a comparison that "runs along" dimensions --- each fails the
substitution test exactly as "load-bearing" does.

A heading gets no figure at all. The gloss that licenses a metaphor elsewhere
has nowhere to go in a heading, and a heading is the line with the least
context around it, so the only compliant heading is the one that names what the
passage contains.

### Tone

Direct but not blunt. Serious but not solemn. Comfortable with first person.
The reader is a colleague, not an audience to impress.

### What the target sounds like

Three passages of my own prose. They differ in subject and in how much notation
they carry. In all three, nothing is used before it is defined. Write like
this.

**Defining every symbol under a heavy notation load, then translating back into
English.** Bowers, Fredrickson, and Panagopoulos (2013), "Reasoning about
Interference Between Units," *Political Analysis* 21:97-124, p. 102.

> We define a *causal model* to be a function H(y_{i,z}, w, theta) = y_{i,w},
> which transforms a potential outcome for one treatment vector z, y_{i,z}, to
> the potential outcome for another treatment vector w, y_{i,w}. In vector
> notation, we might replace y_{i,z} with the vector y_z to indicate that H is
> applied to the entire sample with the same z and w arguments. The parameter
> theta defines the *causal effect* of the model and serves to generate
> specific hypotheses, which we demonstrate in more detail in Section 4: theta
> and H specify how potential outcomes may differ, and differences in potential
> outcomes define causal effects.
>
> The simplest model makes these definitions more concrete: the treatment
> assignment had no causal effect on any unit, a model often called the "sharp
> null hypothesis of no effects." This model states that any treatment
> assignment would not change the outcome of any subject in the experiment:
>
> H(y_z, w) = y_z.  (1)
>
> By definition H(y_z, w) = y_w. Therefore, this model states that y_z = y_w.
> As the sharp null does not make use of parameters, we omit theta when
> discussing the sharp null of no effects.
>
> Let z = 0 = {z_1 = 0, ..., z_n = 0}, the treatment assignment vector in which
> all units receive the control condition (i.e., z is all zeros). The potential
> outcome to this condition is written as y_0. We call this baseline condition
> the "uniformity trial" following Rosenbaum (2007). When the control condition
> involves no action by the researcher, we can think of the uniformity trial as
> the world we would have observed if no experiment had been carried out at
> all. In many experiments, the treatment condition is compared to a standard
> procedure. For example, drug trials compare the efficacy of new drugs to the
> currently available prescription. In these cases, the uniformity trial is the
> world in which all subjects received the established drug. Using the
> uniformity trial, we see that we could write equation (1) as H(y_0, w) = y_0.
> In other words, for any treatment assignment w, the potential outcome is y_0.

**Defining a term in one plain sentence, then a concrete case, then the
numbers.** Bowers and Testa (2019), "Better Government, Better Science," p. 9.

> A default option is the option that a chooser would receive if the chooser
> made no active choice. To improve retirement savings, for example, a
> policymaker could set automatic paycheck deductions for retirement savings at
> five percent in the hopes that rational actors would switch away from the
> default if they thought it wasn't optimal for them, and that regular humans
> would find lack of action easier and thus achieve their own long term goals
> of saving more for retirement. Attempts to harness the default effect have
> produced some successful public policies (e.g. Gale et al. 2005; Beshears
> et al. 2008). For example, Madrian and Shea (2001) find that moving from a
> regime in which individuals had to actively choose a savings plan to one in
> which they were automatically enrolled and given the option to opt-out
> produced a 50 percentage point increase in participation. Of course, getting
> people to enroll in retirement plans does not guarantee that people will save
> adequately for retirement. Automatic enrollment can increase participation,
> but individuals in such programs often contribute at low default rates of two
> to four percent (Choi et al. 2004; Madrian 2014). Thaler and Benartzi (2004)
> describe one behaviorally informed solution to this problem in which
> employees at one firm were offered the opportunity to meet with a financial
> consultant. Almost all were told they need to be saving more for retirement,
> and about 25 percent chose to increase their contributions to the recommended
> five percentage points after meeting with the consultant. Individuals who
> said they couldn't afford to increase their contribution were offered the
> chance to enroll in a plan that tied increased savings rates to future pay
> raises.

**Distinguishing three terms a reader will otherwise run together, and saying
so before doing it.** Bowers and Leavitt (2020), "Causality & Design-Based
Inference," p. 19.

> Hypothesis tests are subject to at least two types of errors. One could,
> first, reject the null hypothesis when it is true (a type I error) or,
> second, fail to reject the null hypothesis when it is false (a type II
> error). Two features of hypothesis tests related to these two potential
> errors are the alpha size of the test and the *power* of the test. We now
> define the alpha size (as distinct from the alpha level) and power of
> hypothesis tests.
>
> A test's alpha *level* is, in the words of Rosenbaum (2010, Glossary), that
> test's "promise" that the probability of a Type I error (i.e., the
> probability of a p-value less than alpha when the null hypothesis is true) is
> less than or equal to the alpha level. The test's alpha *size*, on the other
> hand, is the test's true probability of a Type I error, which, in general,
> can be greater than, equal to or less than the alpha level "promised" by the
> test. In contrast to the alpha level and size of a test, a test's power is
> the probability of a p-value less than the alpha level when the null
> hypothesis is false. In other words, power is 1 minus the Type II error
> probability. Hence, as the power of a test increases, the Type II error
> probability decreases.
