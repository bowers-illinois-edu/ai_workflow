---
name: style-audit
description: Audit an existing draft against Jake's writing rules and report per-instance findings with proposed rewrites. Use when asked to check the writing, run a style pass, edit for style, de-AI the prose, or apply the writing rules to a draft; and as a final pass before a paper, memo, grant, or long email leaves the desk. Bundles a scanner script (scripts/style_scan.py) for the mechanical first pass over the named offenders and unicode; the judgment pass applies the substitution test to what no list catches.
---

# Style audit

This skill turns the writing rules in the global `CLAUDE.md` into an audit
procedure for existing text. The global file governs how new prose gets
written; this skill checks prose that already exists --- written by Jake, a
coauthor, an AI, or Jake-two-years-ago. It adds no rules of its own. Where
this file and the global `CLAUDE.md` disagree, the global file wins.

Section 6 below holds the catalog of named offenders that used to be in the
global `CLAUDE.md`. It lives here now because a list of banned words helps an
auditor and hurts a drafter.

This pass is one of two. It checks a draft against offenders someone has
already named, which is what a list is good for: a verbless fragment, a
unicode character, a bold sentence opening a paragraph, a catalogued
metaphor. It does not find an undefined referent or a false claim, because
the offending word differs every time and a false claim is a fact about the
subject matter. Those belong to `first-reader`, which reads the draft as Jake
reads it instead of scanning it. Counted over three months of his reactions,
the categories this scanner reaches come to about one complaint in eight, so
run both passes and expect them to find different things. When both are
wanted on one draft, load `both-passes` before applying anything from this
audit: editing while the `first-reader` agent is still reading makes its
report unusable.

Scope: any prose leaving the desk --- papers, memos, grants, course
materials, referee reports, response memos, slide text, README prose, long
emails, **and every reply an assistant writes to Jake in a session**. Code
style belongs to `CLAUDE_CODING.md`, but the ASCII rule and the banned
patterns apply to prose inside code comments and documentation too.

## 0. Replies are in scope, and the scanner does not cover them

The global `CLAUDE.md` says the writing rules cover conversation, and that
chat is where the writing has gone worst. Measured on Jake's own transcripts
from 2026-08-15 to 2026-09-09: of 1181 replies carrying prose, he stopped on
155. He quotes the offending words often enough that 47 of those stops can be
located exactly, and `style_scan.py` flags 2 of the 47, one of which is a
pattern added hours after he complained about that very phrase, so the
uncontaminated count is 1. The scanner fires on
59 percent of the replies he stopped on and 53 percent of the rest, and
shuffling the labels within deciles of word count leaves 4.4 points with a
randomization p-value of 0.271. Reply length does not separate them either,
at a rank correlation of 0.042 and p = 0.154.

So running the scanner over a reply is not a check on the reply. On
2026-09-09 an assistant ran the scanner on five consecutive replies, sent all
five clean, and Jake stopped on every one. And the writer reading its own
draft against the questions below is not a check either: between 2026-09-14
and 2026-09-20 every reply went out with those questions in front of the
writer, and Jake objected to 55 of them. The writer knows what "registry
count" refers to and cannot see it as a fault.

Since 2026-09-20 the check on a reply is

```
python3 skills/style-audit/scripts/style_gate.py check <draft file>
```

which runs the scanner and then a second model that asks of every sentence
what it means. The second model is handed the project's POINT.md and the last
four of Jake's messages with the assistant's replies to them, and nothing
else. On the 31 replies Jake stopped on
between 2026-09-14 and 2026-09-20 that reader pointed at 13 of the 46
phrases he quoted, at 15 flags per 1000 words; the scanner pointed at 1 and
a reader given no context pointed at the words Jake knew. The questions
below are what the reader is asked, and what a person auditing a document
by hand asks.

The second model is Claude, which runs on Anthropic's servers. Since
2026-10-28 Jake's rule is that an open-weight model must not call a model
that runs in the cloud. Outside Claude Code the second model also could not
find the conversation, because it looks only in Claude Code's transcripts.
So the check calls it only inside Claude Code. In OpenCode or Codex the
check runs the scanner alone and prints that it skipped the second model,
and the writer then reads the draft against the eight questions below.

Read the draft against these eight questions, in this order. The order is how
often each failure accounts for what stopped him, counted twice: on 47 phrases
he quoted back in chat between 2026-08-15 and 2026-09-09, and on 127 notes he
typed while reading one paper straight through on 2026-09-09.

1. **Is every technical term spelled out where it first appears?** 36 of the
   127. The largest family, and no earlier version of this skill looked for
   it. He stopped on "sharp null", "weak null", "noncentrality", "limit law",
   "local alternatives", "Bonferroni level", "order one", "Cauchy tail", and
   above all on "alternative" and "null" written without the word
   "hypothesis", which he marked so often that he wrote partway through that
   he would stop marking it. Unlike the words in question 3, these are terms
   of art and a field has a finite supply of them, so this question can be
   answered by going through the draft and listing them.
2. **Does the passage say what question it answers, before it answers it,
   and can you name what the answer does for the point of the project?**
   On 2026-09-14 Jake named what is at stake: he goes on reading because he is
   working out whether he agrees with the writer, or because he expects the
   next part to teach him something. That stake is what makes him do the work
   that following complex prose requires. Five of the 28 items he listed while
   reading the class note on 2026-08-30 were passages whose job he could not
   name. Name, in one sentence, the question each paragraph answers, then find
   where the draft asks it. A pointer is not a question: "the section called
   'Where to go next' says what fixes that" tells him where to look and never
   why to read on. He stopped on two of the three pointers a review round
   wrote for that purpose. When the draft never asks the question, the finding
   is the missing question and the rewrite supplies it. When the draft asks it
   only after answering it, the finding is the order.
   The second half asks what answering the question does for the project.
   Since 2026-10-15 each project keeps a `POINT.md` at its root: a few
   sentences, confirmed by Jake, on who reads the work, what they should
   believe or be able to do afterward, what difference it is meant to make,
   and what it does not claim. Read it before the draft. A paragraph can ask
   its question clearly and still answer a question the project does not
   need answered. For each paragraph, name in one sentence what its answer
   does for that point, through its section when not directly. When you
   cannot, the finding is a passage with no job in this project, and the
   rewrite cuts it, moves it, or asks Jake whether `POINT.md` is wrong. Never
   propose a sentence announcing the passage's job. The document should not
   restate its point, and such a sentence is one more pointer. When the
   project has no `POINT.md`, say so in the report and ask only the first
   half of the question.
3. **Is every other term one he can resolve?** 23 of the 47. Not exotic words:
   he stopped on "collection," "boundary," "holder," "the count," "residuals,"
   "registry," "robust." Each is ordinary English doing technical duty the
   text never assigned it. The same fault wearing a definite article accounts
   for about 10 of the 127: "the problem", "The insight", "the power
   argument", "the sequence of experiments", where nothing above fixes which
   one. Testing a draft against his own vocabulary finds none of these,
   because he knows every word.
4. **Does every sentence give its action to a person?** 9 of the 47 and about
   21 of the 127, which together make it second. "The first step collects the
   pairs", "two of the 112 residuals follow from the other 110", a test that
   "sees", a proposition that "says", a score that "carries", a statistic that
   "shifts its mean", degrees of freedom that "take power", a combination that
   "gains" something. Section 6 names this and no pattern implements it: a
   list of the offending verbs was measured and separates nothing, because the
   fault is which noun is doing the verb.
5. **Does every pronoun have exactly one antecedent?** 6 of the 47. "do both,"
   "which of these," "either," "says what each one depends on." Say the thing
   instead of pointing at it.
6. **Does any sentence end in a clause that adds nothing?** 14 of the 127. ",
   which is what...", ", whatever the direction", ", and leads...", ", and
   Section 6 gives...". The scanner flags these under `trailing-clause`, and
   the flag does not say a fault is there. It says to stop at that sentence and
   answer two questions. Can it be split in two? If it can, write the second
   sentence out and ask whether it says anything. If it does not, cut it; if it
   does, let it stand as its own sentence. The flag reaches about one line in
   fourteen, which is why it directs a second look rather than reporting a
   finding, and why `style_gate.py` keeps it out of the note it injects.
7. **Does every "therefore" have its premise in the sentence before it?**
   About 5 of the 127. He stopped on "saying therefore with no real preceding
   argument" and on "so, I do not understand how the second phrase follows
   from the first". The scanner raises these under `unsupported-connective`,
   and the judgment is whether the reader can make the inference from what he
   has just read.
8. **Is any word one he did not give you?** This goes wrong two ways. The
   first is a name you chose for something he already names. He says skill, an
   assistant wrote file. He says judgment, an assistant wrote reading. Use his
   word, and when a distinction needs a new word, state the distinction. The
   second is a name carried across from a file he has not read. On 2026-09-14
   an assistant read a memo that numbered the parts of an explanation and then
   wrote to Jake about "beats" and "instance," and he answered that he had no
   idea what they meant. Before sending, take each noun that names a thing in
   the draft and say whether he used it or a file did.

Then length, which no question above reaches. A reply he skips has failed
however its sentences read. Fewer points in full sentences, not more points in
fragments.

Two faults neither the scanner nor the eight questions name. A verbless
fragment: "Full suite green." No pattern finds a missing main verb, so read
every short sentence and find its verb. And internal shorthand: a status line
naming a tool or a check he has never seen. Read each one as someone who was
not in the session.

Say a check ran only when it failed, or when its result changes what Jake
should do next. A passing check that changes nothing is not news.

## 1. Two passes, in order

**Pass 1 is mechanical.** Run the bundled scanner:

```
python3 scripts/style_scan.py Paper/paper.tex Memos/*.md
```

It flags non-ASCII characters (with codepoint and name), the named offenders
catalogued in section 6 below (structural and industrial metaphors, vague
evaluatives, locative figures, commercial metaphors, colloquial idioms,
throat-clearing, ornamental transitions, empty hedges, bold run-in paragraph
openers), and lines that carry both an em-dash and a semicolon. The scanner
carries its own copy of these patterns in `RAW_PATTERNS`, so it does not
read section 6 at runtime; if you add an offender to the catalog, add the
pattern to the script too, unless it is one no pattern can find, in which
case the catalog entry says so and the offender belongs to Pass 2 alone. It
skips fenced code blocks and inline code spans in markdown, and comment lines
in LaTeX. Inline code is what lets you name an offending word in a report
without the scanner counting the report as a use of it.

Every hit is a candidate, not a verdict. Literal uses pass ("an actual
load-bearing wall"); a quotation from someone else's text passes (but note
it); a technical term of art that the document defines and glosses passes.
The scanner exists to make the first pass cheap and complete, not to decide.

**Pass 2 is judgment, and it is the audit.** The catalog in section 6 is
illustrative, not a closed checklist --- read for the pattern, not for the
words. Reread the "Writing Style" section of the global `CLAUDE.md` and then
section 6 below before this pass, then work through the document paragraph by
paragraph:

- **The question each paragraph answers, asked before it is answered**: name
  in one sentence the question the paragraph answers, then find where the draft
  asks it. A question the draft never asks is a finding whose rewrite supplies
  it. A question asked after its answer is a finding about order. This is
  question 2 of section 0 applied paragraph by paragraph.
- **Words the reader was never given**: list the names in the draft that came
  from a source rather than from Jake or from the draft itself. Define each one
  where it first appears, or replace it with his word. Question 8 of section 0
  gives the two ways this goes wrong.
- **The substitution test, on everything evaluative, structural,
  impressive, or idiomatic** --- including words on no list. Try to replace
  the word with its concrete content. Easy substitution: the word was
  decorative; the substitute is the sentence. Hard substitution: the word
  was hiding a missing thought; the finding is the missing thought, not the
  word.
- **Sentence mechanics**, following Gopen and Swan. The global `CLAUDE.md`
  gives these eight to the writer as well. They were taken out of it on
  2026-09-20 because a writer given "one point per sentence" and "stress
  position" was judged to write fragments. Nobody measured that. Jake put
  them back on 2026-10-15 because he wants to write this way. In an audit,
  check each sentence against them.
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
    two points into one clause to make the count come out right.
  - **Punctuation density**: A semicolon joining two independent clauses should
    usually be a period. Never put both an em-dash and a semicolon in the same
    sentence. Reserve semicolons for lists whose items carry internal commas. Use
    em-dashes sparingly.
  - **Stress position, larger scale**: The end-weight rule applies to paragraphs
    and sections too. Close on the most important point --- your own
    contribution, result, or claim --- not on a caveat, a competing method, or a
    citation.
- **End-weight at paragraph and section scale**: no paragraph or section
  ends on a caveat, a competitor's method, or a bare citation when its point
  is Jake's own claim.
- **Epistemic verbs against the evidence**: "estimate," "identify,"
  "assume," "suggest," "consistent with," "show," "prove" each checked
  against what the design or proof actually supports. Strengthened claims
  are must-fix findings.
- **Defined-term consistency**: a term introduced once is used throughout;
  synonyms swapped in for defined technical terms are findings.
- **Attribution**: any term or position attributed to a cited author is one
  the cited work actually uses --- the `verify-citations` bar, applied to
  words instead of metadata.
- **Conclusions**: a concluding paragraph that restates the introduction is
  a finding; the fix names the implication, tension, or next question the
  conclusion should carry.
- **Terms checked against the addressee, not against Jake**: before this pass,
  name the person who receives the text, and say so in the report. Then check
  every technical term against that person rather than against Jake. A term
  fails when the surrounding prose already states its content plainly and the
  reader has no further use for the name --- "cleft construction" in an email to
  a student whose abstract contains one cleft. Pass 1 cannot find these, because
  whether a word is jargon depends on who is reading and no pattern sees the
  reader.

## 2. What a finding looks like

Report each finding with:

1. **Location** --- file and line (from the scanner) or section and
   paragraph (from the read).
2. **The text**, quoted exactly.
3. **The category** (structural-metaphor, vague-evaluative, locative,
   idiom, throat-clearing, hedge, transition, nominalization, stress
   position, end-weight, verb-drift, term-drift, reader-unknown-term,
   unasked-question, imported-term, attribution, unicode).
4. **Why it fails, concretely** --- one sentence naming what the word hides
   or misplaces. Not "this is on the banned list" but "appropriate hides
   the criterion: clustered at the school level because assignment was."
5. **A proposed rewrite**, or --- when the substitution is hard because the
   underlying thought is missing --- a question that names the missing
   thought. An ambiguous sentence gets a question, never a silent rewrite.

Order findings by severity: meaning-changing problems first (verb-drift,
attribution, term-drift), then clarity (stress position, end-weight,
throat-clearing), then surface (unicode, transitions, idioms). Close with a
count by category and a list of what was scanned and what was read.

## 3. Non-negotiables

These repeat the global file because an audit is where they are easiest to
violate:

- Propose rewrites; do not apply them unless Jake asks for an applied pass.
  When he does ask, apply only the findings he approves or the whole set if
  he says so, and never batch a meaning change in with surface fixes. The
  exception is an audit of your own writing that he did not ask for: apply
  the fixes, as section 4 says.
- Statistical meaning survives every rewrite: estimands, identification
  assumptions, hypotheses, error rates, uncertainty language.
- Preserve the tense and form Jake established; fix the word that deviates.
- Do not introduce facts, numbers, references, or claims the draft did not
  make.

## 4. Reporting rule

Do not say "style checked." Say what was scanned, what was read, what was
found, and what was not checked. Good: "Scanner covered paper.tex and both
memos: 3 unicode characters, 2 vague evaluatives, 1 dash-semicolon line.
Judgment pass covered sections 1-4; sections 5-6 (the proofs) I read only
for verb calibration. Two paragraph endings bury their point; details
below." Bad: "The draft largely follows the style rules."

This rule covers an audit Jake asked for. When you audit your own writing
without his asking, apply the fixes and say nothing about the audit. That
holds whether the end-of-turn hook in `scripts/audit_guard.py` asked
for the audit or you audited a document before reporting it. (Jake, 2026-10-20: "I don't need to know how it improved
its message to me or the writing it is working on.")

When the hook asked for an audit after your reply, send that reply again, in full,
as your last message. Change it only where the audit changed something the
reply quotes or describes. Jake reads in Claude Code's focus view, which
shows only the last message of a turn, so a reply followed by anything else
is a reply he does not see (2026-10-26). Audit a document before you reply,
and the hook has nothing to ask for.

## 5. Final checklist

1. Scanner run on every file in scope, hits triaged (candidate -> finding
   or pass, with reasons for the passes when nontrivial)?
2. Judgment pass done paragraph by paragraph, not by skimming for listed
   words?
3. Intended reader named before the judgment pass, and every technical term
   checked against that reader rather than against Jake?
4. For each paragraph, the question it answers named, and the draft checked
   for where it asks that question?
5. Every name in the draft traced to Jake, to the draft itself, or to a source
   he has not read?
6. Every finding located, quoted, categorized, explained concretely, and
   paired with a rewrite or a question?
7. Meaning-changing findings separated from surface findings?
8. Nothing in a draft Jake asked you to audit rewritten silently?
9. The report says what was and was not covered, or, for an audit of
   your own writing that he did not ask for, there is no report?

## 6. The catalog of named offenders

This catalog used to live in the global `CLAUDE.md`. It moved here on
2026-08-15 for a reason that matters to how you use it: a long list of banned
words in context while *drafting* turns attention toward avoidance, and the
banned habit then reappears in words the list does not contain. The failures
that prompted the move --- a claim "wearing" a heading, an argument that
"lands," a comparison that "runs along" dimensions --- were all absent from
this list.

So: read this catalog during an audit, which is exactly the job a list is good
for. Do not load it while drafting. The generative rule is the one in the
global `CLAUDE.md`: use a metaphor only when it does work a plain verb cannot,
and gloss it once when you use it.

Every entry below is illustrative, not a closed checklist. A figure on no list
that fails the substitution test is still a finding.

- Nominalizations and passive constructions that hide the actor.
- Jargon used for its own sake. Technical terms are fine when they do real work; they are not fine when a plain word would serve.
- **Architectural, anatomical, and industrial metaphors used decoratively.** Avoid metaphorical "load-bearing," "spine," "backbone," "scaffolding," "skeleton," "pillar," "cornerstone," "foundational," "the connective tissue," "seam," "seamless," and similar structural-engineering or body-part figures. The same caution applies to industrial figures used for methodology: "the machinery of X," "the apparatus of Y," "the engine of Z," "the gears of W." These sound substantive while committing to nothing the reader can check, and they are a tell of AI prose --- not Bowers, not Didion, not Rosenbaum. Literal use is fine (an actual load-bearing wall, an actual vertebrate spine, an actual machine). Metaphorical use is almost never fine: if an assumption matters, name what depends on it; if a section organizes the rest, name which sections refer back to it; if a result anchors the paper, say which downstream claims fail without it; if "the machinery" is doing work, name the specific construction or formula; if two parts join "seamlessly," say what joined what and what a reader would otherwise have noticed at the join. The same caution covers software, security, and infrastructure figures used metaphorically: "firewall," "sandbox," "guardrail," "pipeline," "plumbing," "the stack." These read as precise but name nothing the reader can check; say what the rule actually is --- for "firewall," what is kept out of what, and by what mechanism (e.g., "the model proposes a coding; the count method, which the model never alters, produces the number"). Replace the figure with the thing.
- **Vague evaluative judgments that hide the agent and the criterion.** Avoid "is appropriate," "are appropriate," "is suitable," "is reasonable," "is warranted," "is justified," "is well-suited," "makes sense," "is the right choice," "is comfortable," "comfortably above / below," "a comfortable margin." Each invites: who says? on what grounds? compared to what alternative? Name the decider, the criterion, and the alternative being rejected. "Clustered standard errors are appropriate" tells the reader nothing; "we cluster standard errors at the school level because treatment was assigned at that level and outcomes within schools are correlated --- ignoring the clustering would understate uncertainty" tells the reader the design and the reason. "The conclusion is comfortably above threshold" tells the reader nothing; "the conclusion is above threshold and the largest perturbation in the sensitivity table leaves it above 50" tells the reader the magnitude. The same caution applies to "valid," "robust," "principled," "natural" when used without saying valid/robust/principled/natural with respect to what.
- **Locative figures that hide a plain verb.** Avoid "the framework reads onto X," "the analysis maps onto Y," "the model reads cleanly off Z," "the theory lives in P," "the argument sits across Q." These figures replace a plain verb ("applies to," "fits," "handles," "covers," "extends to") with a spatial gesture that adds nothing. If the framework applies to a range of designs, say "applies to"; if a method handles a class of problems, say "handles." The spatial figure is the tell that the writer has not chosen the verb.
- **Commercial metaphors for intellectual gain and loss.** Avoid pricing an argument, a method, or a reader's effort: "both of them cost me an hour," "what the line bought you," "how many people did `na.omit()` cost us," "we cannot afford the assumption," "the longer derivation pays for itself," "this notation pays dividends," "the check is cheap," "an expensive detour," "worth it." Each one turns a gain or a loss into a transaction and then declines to say what was gained or lost, which is the same defect as "load-bearing" in a different vocabulary. The rule: when you catch yourself pricing intellectual work, name what was gained or lost instead. Doing so usually makes the sentence more precise as well as plainer --- "tells you what the line bought you" never says what the line did, while "tells you how much of that spread the line removed" names the quantity the surrounding code computes, and "how many people did `na.omit()` cost me" becomes "how many people did `na.omit()` remove." Two notes on the scanner. Literal money is flagged and then exonerated in pass 2, as everywhere else: a paper about program costs, or a quoted respondent who could not afford to save more, will light it up and should. And the scanner carries no bare `worth`, because "it is worth noting" is already a throat-clearing hit and a second pattern would double-flag every one of them; judge a bare "worth" by hand. (Named after Jake caught "cost me an hour" and "what the line bought you" in a teaching document, 2026-08-26. The scanner had reported that file clean twice.)
- **Colloquial idioms and figurative cliches.** Avoid stock idioms that a plain verb would replace: "earn their keep," "shore up," "hold at bay," "fold in," "wave away," "keep faith with," "put on a slide," "with eyes open," "hand-waving," "walk the list." These are not pretentious, and they pass the structural, evaluative, and locative checks above, which is exactly why they slip through --- yet each hides a plain verb (shore up = strengthen, wave away = dismiss, fold in = add, walk the list = go through one at a time), so they fail the substitution test. Replace the idiom with the plain verb; keep the figure only when it does real work the plain verb cannot, and gloss it once when you keep it. Some idioms are also structural-engineering metaphors --- "shore up," "load-bearing" --- and are already covered above; this rule adds the folksy idioms that are not.
- **Reader-directed imperatives in finished prose.** The proof register writes derivations as commands to the reader --- "Consider a sequence," "Run both researchers through the model," "Relabel K as 1 - K," "Check at (1, 0)," "Start with the second row," "Let K be a fair coin." In a paper, memo, or email these read as assigned work, and each hides its actor: who runs, who checks? Write the declarative with the actor named: "Each researcher feeds the model their own coded record"; "The relabeling K -> 1 - K permutes the nodal types"; "When C = 0, K is a fair coin." The same failure produces leftover outline items: a planning sentence addressed to the writer ("Spell his example out in our notation") that the paragraph below it then executes. Once the paragraph exists, the instruction must be deleted, not published.
- **Verbless fragments posing as sentences --- with a colon or without.** "His example, written in our notation: the raw datum is a fact F" has no main verb; a topic label with a colon is not a sentence. Write the sentence: "In our notation, the raw datum of his example is a fact F." A period changes nothing: "The recipe, at the paper's counts of nine and three." is the same defect, a heading disguised as prose (caught by Jake, 2026-08-26, after an audit that had fixed the colon form in the same file). Check every sentence for a finite main verb, and check text newly added to an already-audited document at full depth --- the defects cluster in the newest prose. Headings and list labels may be fragments; prose may not. No pattern can find a missing verb, so these belong to Pass 2 alone.
- **A technical term arriving before its content.** Naming a phenomenon in a heading or topic sentence ("the example is an identification failure at the coding map") and defining the term paragraphs later reverses graduated formalization: the reader meets the label while the thought is still owed. State the plain content first --- "a flipped coding with share 1 - t produces the same distribution of coded records as the original coding with share t, so no data can tell the two apart" --- and then ask whether the term still earns a mention. Often the plain statement is complete and the term adds only a name; keep the name only for an audience that needs it, introduced after the statement it names.
- **A technical term the addressee has no use for.** The entry above is about order: the label arrives before the content it names. This one is about the reader: the plain content is present and adjacent, and the term is still wrong, because the person reading will never meet it again. An email to a graduate student about one abstract carried "cleft construction," "mass noun," "the impersonal register," and "a relative clause." All four are correct, all four sit next to a plain statement of the same thing, and each one was then used again as a referring noun --- "the cleft buys emphasis" --- so the reader had to hold a definition she was never given in order to follow the next sentence. Two arguments usually offered for keeping the name: it is searchable, and it lets the reader spot the pattern elsewhere. Neither survives when the pattern occurs once and the construction announces itself in its own words ("it is X that Y"). Test: delete the name and ask what the reader loses that she could act on. Nothing lost means cut it. If something is lost --- a distinction, a condition, or a number --- the finding is that the term needs a definition, not that it needs deleting.. Keep the name for an audience that will meet the term again, and then define it where it first appears. No pattern can find these, so they belong to Pass 2 alone.
- **Internal shorthand reporting a check the reader has never been shown.** "Guard passes." "Scanner clean." "Numbers match." "Freeze current." "Full suite green." Each names a tool, a script, or a comparison that the writer runs and the reader has never met, so the status line needs a glossary before it can be read. This is not a figure of speech and it fails none of the metaphor tests, which is why it survived every earlier pass: the words are literal, and they are literally about something the reader cannot see. Two questions expose it: what was checked, and what does the result mean for the person reading? "Guard passes" becomes "the note is still marked a draft, so no page from it was published." "Numbers match" becomes "every number in the prose is the number R printed." Better still, when a check passed and nothing follows from it for the reader, say nothing. A reader does not need to hear that a thing you were supposed to do got done. The scanner flags the common forms under `internal-shorthand`; the ones it cannot know are the shorthand particular to a project, so read every status line against someone who has not been in the session. (Named after Jake read "guard passes, freeze current, ASCII clean" and asked what any of it meant to him, 2026-08-29.)
- **A clause hung on the end of a finished sentence.** ", which is what the
  randomization gives us", ", whatever the direction", ", and leads to a
  smaller variance", ", and Section 6 gives the design". Each arrives after the
  sentence has said what it came to say. Jake marked 20 of these while reading
  one paper on 2026-09-09. The scanner flags them under `trailing-clause`, and
  the flag reports no fault: on that paper it fired on 113 lines and only 9 of
  his 20 were among them, so read as a finding it is hopeless. Narrowing it to
  clauses reaching the end of a sentence gave 15 lines and 2 of his 20, and
  capping the clause at eight words gave 8 and 1, so no narrowing helps either.
  Jake proposed the use that works: treat the flag as an instruction to look at
  that sentence twice and answer two questions. Can it be split in two? If it
  can, write the second sentence out and ask whether it says anything. Precision
  stops mattering under that use, because the reader is reading every line
  anyway and 113 lines out of 1555 is one in fourteen. `style_gate.py` keeps
  this category out of the note it injects for the same reason: one line in
  fourteen would fill his terminal.
- **A connective asserting an inference the reader cannot make.** "Therefore
  the reference distribution is chi-squared with six degrees of freedom",
  where nothing above it establishes that. Jake stopped on "saying therefore
  with no real preceding argument" and on "so, I do not understand how the
  second phrase follows from the first". The word is innocent, so the finding
  is the missing premise rather than the word: go back one sentence and ask
  whether the reader can make the step. The scanner flags sentence-initial
  "therefore", "thus", and "hence", plus "it follows that", under
  `unsupported-connective`. On the paper above that raised 2 candidates and
  one of them was a line he marked, so the family is worth the two glances
  even though the pattern reaches only a seventh of it.
- **A term of art used without being spelled out.** "sharp null", "weak null",
  "noncentrality", "limit law", "local alternatives", "Bonferroni level",
  "order one", "Cauchy tail", and "alternative" and "null" written without the
  word "hypothesis". 36 of the 127 notes Jake typed while reading one paper on
  2026-09-09 are this, which makes it the largest single family anyone has
  counted. It differs from the entry above about a term the addressee has no
  use for: there the plain content sits next to the name, here the name
  arrives with no content anywhere. A field has a finite supply of these, so
  a reader can go through a draft and list them, which is question 1 of
  section 0. No pattern implements it, because the list is different in every
  field.
- Hedging that adds no information ("it is perhaps the case that arguably..."). Qualify where the qualification matters; otherwise, commit.
- Ornamental transitions ("Moreover," "Furthermore," "It is important to note that"). If the logic is clear, the transition is unnecessary.
- **Throat-clearing that announces a claim instead of making it.** The governing test is deletion: strike the words standing in front of the claim, and if nothing is lost --- not information, not emphasis --- they were throat-clearing, and what remains is the sentence you wanted. This pattern changes grammatical form freely, so a search for any one form misses the rest. The families: expletive "it" ("it is important to," "it is worth (noting / saying / mentioning / emphasizing) that," "it should be noted that," "it is interesting / crucial / essential / useful that," "note that," "one should observe that"); modifiers hung on a noun ("a reason worth stating," "a point worth making," "a case worth noting," "which is worth emphasizing," "an observation worth flagging," "the failure mode worth naming") --- the scanner reaches this family through `worth` followed by a gerund, which it did not before 2026-08-29; existential "there" ("there is an important point here," "there are several things worth noting"); first-person announcements ("I want to emphasize that," "let me note that," "we should observe that," "this bears mentioning," "this cannot be overstated"); sentence adverbs asserting importance ("Importantly," "Notably," "Crucially," "Significantly," "Tellingly"); nominal setups ("one thing to note is that," "a key point is that," "the important thing here is that," "what is worth emphasizing is that"); and forward-pointing counts ("two things are worth saying about X," "three points deserve emphasis"). Each defers the sentence's real subject and hides who cares and why. Make the claim directly --- "it is worth saying what the weights are" becomes "the weights are X"; "it is important to control the FWER" becomes "controlling the FWER matters because ..." with the reason supplied, or name what fails if you do not; "no for the hypergeometric, for a reason worth stating" becomes "no for the hypergeometric," with the reason in the sentence after. Emphasis comes from a short declarative sentence, never from an announcement that emphasis is coming. Two constructions resemble this one and survive the deletion test. A forecast that tells the reader where to look carries information the announcement lacks --- "we prove this in Section 4," "the derivation is in the supplement" --- and the pedagogical voice described above depends on it. An adverb that reports how a claim stands against an expectation the reader already holds also does real work: "unexpectedly," "contrary to Fairfield and Charman's prediction," and "against our own prior" state a relation rather than the writer's enthusiasm, provided the expectation was stated. Delete the word and ask whether a claim disappeared with it. (This generalizes the "It is important to note that" example under Ornamental transitions above.)
- Concluding paragraphs that merely restate the introduction. A conclusion should say something new --- an implication, a tension, a next question.
- **Personified statistics, documents, and theories.** A comparison that "chooses," a paper that "judges" reported values against a threshold, a report that "gives up," a count that "needs a word," a theory that "allows" compositions. Each hides the human actor. Theories imply; researchers draw, find, and decide; we compute and ask. Thresholds belong to people: a researcher treats a Bayes factor of 20 as the value at which they set a rival aside, at least provisionally. Write the person or "we" as the subject. No pattern catches this reliably; it is a judgment-pass finding.
- **Bold run-in topic sentences opening paragraphs in teaching prose.** "**What it gives up.** Three things." draws the eye and confuses; plain subsection headings do the organizing. The scanner flags lines that begin with a bold sentence (bold-run-in-opener). Bold-led items inside a bulleted list are house style in the instruction files and are not findings; the offender is the bold sentence that opens a prose paragraph.
- **Narration of the document, or of the meeting it records, in place of the content.** Three forms of one habit. The document describes its own compliance: "Everything this section needs is restated here so it can be read on its own" describes the writing instead of doing the work. The document describes its own layout: "There's a fix for that, and it's the last thing in these notes" and "the next two sections" say where something is and not what it is. And a document that records an event narrates the event where the content belongs: "one of you asked what happens then" instead of the question, "Then I said 'breakdown point' and 'influence curve' and we ran out of time. The rest of this is what I'd have said" instead of the answer, "In the room we took the largest of the ten" where "the next chunk replaces the largest of the ten" says what a reader can see. Jake stopped on all three forms in one class note on 2026-08-30 and named the family himself: "more self referential language that doesn't help the students." Test by deletion: strike the narration and ask whether a claim went with it. What survives the test is a marked forecast, which carries a claim the reader can hold --- "we will show below that the mean minimizes this score" --- and an unmarked one is its own finding, because a claim the document proves later, stated early as bare fact, reads as an unexplained assertion. What fails the test is a sentence that says only where you are in the file, or what happened in the room. Needs judgment, not a pattern; the scanner cannot tell a settled fact from a claim whose proof arrives later, and it cannot see a pointer at all.


## 7. A short check against a named reader: `coauthor_check.py`

```
python3 skills/style-audit/scripts/coauthor_check.py DRAFT --pages 2 \
    --job "He reads it once and chooses between option 6 and option 4."
```

This is one model call with no tools. On 2026-12-13 it took 13 to 16 seconds
on a two-page memo. It exists because the two other checks made that memo
worse. The `first-reader` agent took 15 minutes on the six-page version, and
9 of its 10 findings asked for more text. The second reader of
`style_gate.py`, which sees only the last four messages, reported ordinary
terms such as "score" as undefined. Each fix added a definition, and the
summary grew from two pages to three in two runs. Jake then stopped on what
the fixes had produced: a p-value explained as "a count," an analogy with
cents, and details that he could not use for the decision.

In Claude Code, Claude reads the draft. In Codex an OpenAI model reads it,
through `codex exec`, because Jake does not want Codex to call Claude. The
model receives the draft, `POINT.md`, and the private description of the
reader. On 2026-12-28 Jake agreed, for now, that OpenAI may receive that
description each time Codex checks a memo of his. Codex blocks the network for the commands it runs, so the script needs
approval there. If the approval is refused, do not work around the refusal. In
OpenCode or any other shell no model reads the draft, and the script prints
that.

The check differs from the gate's reader in three ways.

- It reads a description of the reader: what he knows, what he does not
  know, and the questions he has asked in his own words. The description is
  `~/.claude/coauthor_reader.md`, kept out of this public repository, like
  the first-reader persona. `--reader FILE` names another one.
- It asks five questions in order: which sentences the reader could not use
  for what he does with the draft, which give a person's verb to a thing,
  which words he does not know or knows under another name, which choices
  and numbers come with no reason, and which sentences run two points
  together.
- It may propose only a deletion or a replacement at most 12 words longer
  than what it replaces. `keep_findings()` drops any other finding, and any
  finding whose quote is not in the draft.

Its findings are candidates, as scanner hits are. In the runs of
2026-12-13 it asked to delete every sentence about an option that was not
one of the two in the decision, and the writer kept some of those. It also
listed a few passages only to say that they were acceptable, until the
prompt forbade that. Nobody has compared its findings with a list of Jake's
own stops, as `first-reader` was validated.
