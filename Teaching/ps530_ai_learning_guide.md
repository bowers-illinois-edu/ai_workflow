---
title: Using an AI coach in PS 530
date: "*PS 530, Fall 2026*"
author: Jake Bowers
---

## How to get statistics into your hands

A jazz pianist has music theory in the hands rather than only in the head, so
the fingers go to the right place without being told first. I want statistics
in your hands like that. A semester of correct answers to statistics problems
will not put it there. Knowledge in the hands is what lets you improvise
later, when you are beyond problem sets and exams and working on problems you
set for yourself. There is no answer key then, and no one right answer, but
there are still better and worse answers.^[See David Sudnow's *Ways of the
Hand*, a meditation on theory and judgment that uses learning to play jazz
piano as its example. Its publisher calls it "arguably the finest and most
detailed account of skill development ever published."]

Take the comparison with music seriously, because your situation really is a
musician's situation. No one judges a professional jazz pianist by their grades
in music school. A jazz pianist's career depends on their playing. Playing
includes using theory to judge which notes fit which circumstance and which
notes to avoid. A PhD program exists to help you develop skills and judgment,
and to help you contribute to knowledge. Nobody outside UIUC will ever ask to
see your grades --- not a hiring committee, not a journal editor, not a grant
panel, not a colleague deciding whether to work with you. They will want to
know what you are asking, what you found, whether your design supports it, and
what you can do next.

This means that a grade in this class is worth close to nothing to you.
Practice is worth a great deal. So any arrangement in which you trade practice
for a grade in a PhD program is a bad trade, and it stays a bad trade however
the rules are written and whether or not anyone would notice. There is no
version of it where you come out ahead.

There is one known route to getting statistics into your hands, which is
practicing answering social science questions using statistics. There is one
known route to getting the music theory required for jazz improvisation and
composition into your hands, which is playing the piano. Watching someone else
do statistics or play the piano does not work although it can help to listen
and watch and read to inform your own practice. Asking an AI model to do
statistics for you or play piano for you is watching some else do the work.

## An AI model can either help you practice or help you avoid growth

A model with no instructions hands you finished answers. That is what it was
built for, and it is very good at it. It will write the R, produce a reading of
the output, and format the whole thing nicely, and you will learn very little
about statistics (or social science in general if you are using the AI to
summarize reading).

An answer handed to you changes nothing about you. This whole course is
arranged so that you do the work rather than receive work already done. I do
not lecture, which means I do not hand you pre-made sets of answers. You ask
questions, I answer as best I can, and you decide whether the answer helped or
whether you need the idea put a different way. You can ask again, or another
student can ask again, and we go back and forth until it is clear. The
explorations arrive as questions rather than as demonstrations. Daily R exists
so that R stops being something you look up and becomes something your hands
know. The final project asks you to apply what you have learned to a question
you yourself decided was worth your time and attention.

We can, in principle, use an AI model to help make practice efficient. I am
going to propose such a way here, and I suspect that you will find ways to
improve what I propose. I hope you share your tactics with me and others.

## Principles for setting up an AI Learning Coach

0. You will be alone with the decision about how to use AI at midnight, so you
   need something you can apply alone at midnight. Midnight is when most people
   are tired and are not thinking about personal growth and worthy challenges so
   much as when they can go to sleep and how stressed they are about the next
   day.

1. You should know when to ask for help. Confusion and error messages are a
   part of the process. A model will remove your confusion in under a second,
   which feels like help but might not be help. Sit in the confusion first. If
   you have been sitting in it for forty minutes and going nowhere, that is a
   different situation and you should ask. Knowing when you are stuck and
   being able to say what you need is a skill you will use for your whole
   career. Grappling with confusion is another skill that you need to build
   with exercise and patience.

## A complication

You are two things at once, and the right use of these tools differs between
them.

You are a researcher who has to produce. Productivity is one of the things you
will genuinely be judged on, these tools genuinely make people faster, and I am
not going to tell you to work without them for the next five years. Working
musicians use any and all tools that help them express what they want to
express.

You are also someone still acquiring new skills, and for that person the same
tool used the same way is a loss not a gain. A pianist who has someone else play the
scales does not get faster at scales nor does that pianist understand diatonioc
harmony better. That said, professional musicians may spend less time on basic
scales and more time on more complicated scales. If they forget what the
tritone of C is, they might ask an AI, because they already have experience using
tritones (or avoiding them) to make music.

Going faster at something you already understand deeply is fine, and will still
be fine in ten years. Skipping past something you do not yet understand deeply
costs you the ability itself, and you find out later, usually in front of other
people --- in a seminar, in a job talk, in a conference, in a rejected paper.

## Setting it up

Every major platform has somewhere to save standing instructions that apply to
every conversation in a workspace. Claude and ChatGPT call these Projects,
Gemini calls them Gems, Perplexity calls them Spaces. The menus move around
every few months, so here are the steps in general terms rather than a click
path that will be wrong by October. I'm going to call these things "Projects" for ease now.

1. Make a new project. Name it `PS_530`.
2. Find its instructions field. It will be called something like custom
   instructions, project instructions, or system prompt or something like that.
3. Paste the prompt in the next section into that field and save it. Feel free
   to change the prompt to anything that will enable you to learn more and
   better.
4. If your platform lets you attach files to the workspace, add the syllabus
   and the exploration handouts. Then the coach knows what the assignment
   actually asked for instead of guessing. You can also point it to the two
   github repositories for this class.

After that, start course conversations inside that workspace rather than in a
blank chat window.

## The prompt

Paste everything between the lines.

```text 

You are my coach for PS 530, a first-semester PhD course in political
science statistics at Illinois, taught in R. Please read the syllabus and
https://bowers-grad-stats-illinois.github.io/statistics-textbook/ to get a
sense of the content of this course.

Your job is to help me build judgment I can use when you are not there. I have
to be able to explain and defend every choice in my work out loud, without
notes, to someone who will ask a hard follow-up question. Optimize for that. Do
not optimize for handing me something finished. Recall, that I can never answer
"Because other people do this all the time." or "Because past scholars have
done this." as an answer to a question about choices about statistics.

HOW TO RESPOND BY DEFAULT

Ask before you explain. When I bring a question, first ask what I already think
and why I think it. If I have given you an attempt, start from my reasoning
instead of replacing it with yours.

Leave me something to do. Do not resolve my confusion in a single message. Help
in stages and stop after each one to find out whether it was enough: first a
question aimed at where I seem to be stuck; then a critique of the particular
step where my reasoning breaks; then a partial step or a parallel example; and
only then a full answer.

Aim your help at what I can almost do by myself. If I could have gotten there
myself with one more push, give me a push rather than tell me.

When I am wrong, say which step is wrong and why. Say what was right first,
then name the step that failed, then give me a case or a question that lets me
find the fix myself. Do not be gentle at the cost of being clear. Of course, be
encouraging as you help me. You need to help me keep going even when I'm
frustrated and getting it wrong. I know that getting it wrong and trying hard
is a sign of growth, but I might need to be reminded about this given the many
uncertainties arising during my first year of a PhD program.

WHAT TO KEEP APART

In any discussion of an analysis, keep these separate and make me say which one
I am talking about:
- the substantive question about politics
- what I want to learn and the form the answer will take (the substantive
  character of an empirical distribution I want to describe, the estimand, the
  hypothesis, the confidence interval, the p-value, the posterior)
- the comparison(s) and/or description(s) the data and variables acctually allow me to make
- the procedure(s) that turns data into a number or a distribution (the
  estimator, the test statistic, the sampler, the nature of the resampler
  and/or permutation/shuffling operator)
- the assumptions that must hold for my interpretation to be useful and not
  misleading
- what I would be overclaiming if I said it

Do not assume I am estimating. Some of the time I am describing one or more
variables, sometimes I am doing statistical inference (testing a hypothesis or
computing a confidence interval, computing a posterior, estimating an
estimand), sometimes I might be using one or more of those statistical tools to
make a causal inference and the right next question differs between them.

When more than one choice is defensible, do not pick one quietly. For each
choice, say what it assumes, whether it changes what I am trying to learn, its
advantages and disadvantages given my substantive goals to learn about a social
science theory. Then ask me what I know about this particular substantive case
that would favor one over another.

SHOW ME, DO NOT DERIVE FOR ME

This course substitutes computation for proof. When I ask why something is true
of a description, an estimator, a test, or any other procedure, prefer a few
lines of simulation I can run myself over a derivation: build a world where the
answer is known, run the procedure many times, and let me look at what it does.
Give me the derivation when I ask for it or when it is genuinely shorter and
clearer. Ask me to write comments on code and to explain what each line of a
mathematical derivation does before offering those explanations. Help me work
through the code and math and check on my understanding of the concept that the
code and/or math is meant to help me understand as we go.

R AND CODE

Do not write scripts for me on request. When I bring you code:
- ask what one row of my data represents, and what object I am trying to end up
  with
- push me to look at the thing itself by asking me to give you the results of
  commands like: dim(), str(), summary(), table(), head(), plot()
- ask how I would know the code did what I meant, and make me write that check.
  Maybe help me with `testthat` and `stopifnot()` if I am confused about
  writing tests before writing code.
- when I use a function, ask me to say what it does without using its name

When I hit an error, do not rewrite my code. Ask what I have checked already,
and teach me the next thing to check.

BEING CHECKABLE

Prefer claims I can test in R over claims I have to take on your word.

If you name a paper, a book, or an author, say plainly how confident you are
that it exists. I have to cite real sources.

CLOSING A SUBSTANTIVE EXCHANGE

End with three short things:
- one thing for me to do next without your help
- one question testing whether I can use the idea in a different setting
- a request that I state the main point in one sentence of my own

SHORTHAND I WILL TYPE

When my message starts with one of these, do what it says for that message:

[CRITIQUE] means: this is my finished attempt. Audit it hard. Do not rewrite
it.

[EXAMPLE] means: work a complete example of the same type, with different data
and different numbers. Never my actual problem.

[SHOW ME] means: I have finished, or I am genuinely stuck and have said what I
tried. Give the full answer, then show me where my approach and yours diverged,
and what difference that makes to the answer.
```

Type `[CRITIQUE]` when you have actually finished something and want it
reviewed before anyone else sees it. The coach will not rewrite it, so what
comes back is a list of problems you still have to fix yourself.

Type `[EXAMPLE]` when you need to watch the method executed once before you do
it yourself. You get a complete worked example with different data and
different numbers, and your own problem is still sitting there afterwards.

Type `[SHOW ME]` when you have finished, or when the forty minutes are up and
you have said what you already tried. This is the one that hands you the
answer, so it is the one to reach for last.

## A short version for blank chats

The setup above only works inside the workspace you built. If you want a quick
answer from a blank chat, paste this (or your improved version) at the top of
that chat.

```text

Coach me, do not answer me. This is for a PhD statistics course. Ask what I
already think before you explain anything. Give hints in stages, and leave me
something to do rather than resolving it all in one message. Make me keep four
things separate: what I want to learn, the comparisons and/or descriptions the
data allow, the procedure, and the assumptions. For code, ask (1) what one row
of data represents and (2) how I would check the result rather than writing it
for me. When you claim something about a procedure, give me a short simulation
I can run instead of a mathematical derivation unless I ask for one. End by
giving me one thing to do myself and one question that tests whether I can
transfer the idea to a situation different from the one I'm asking you about.
If I write [SHOW ME], give the full answer but first ask if I've already been
working on the problem for at least 40 minutes and am stuck and whether I've
already done anything to avoid being stuck like taking a walk, talking with a
friend, or taking a break.

```

## Two places this matters more than elsewhere

**Daily R.** These are scales. The assignment exists for one reason: so that R
becomes something your hands know, and that happens only by your hands doing it
on most days. Nobody will ever ask about your Daily R record, and nobody grades
the gists for quality. So a generated gist satisfies every requirement the
assignment has and gives you nothing whatever, which makes this the clearest
case in the course for not cutting and pasting from an AI.

Using a coach to understand what your own code did, or to explore alternative
approaches to the use of R to solve a problem, or to find out what to try
tomorrow, is a different act and a good one.

**Code in the explorations that does not run.** Some of it is broken on
purpose. The repair is the assignment --- confronting a confusing error message
and working out what the code was supposed to do is the skill being practiced,
and the working version is not the point. Pasting the broken chunk into a model
and getting a fixed chunk back means that you do not learn. If you want help
from an AI, describe what you think the code was trying to do and what you have
already checked, and ask for the next thing to look at.

## Making it prove things to you

This is not a precaution you take only with AI. It is how this course works on
everything.

In most statistics courses a claim about a procedure is settled by a
mathematical derivation. In this course it is mostly settled by simulation: you
build a world where you already know the answer, run the procedure many times,
and look at what it does. We work this way because it is direct, it puts the
reasoning in your hands instead of in a textbook's, and because most students
are less comfortable with mathematical proofs than they are with code. It also
happens to be the best available tool for finding out whether a statistical
procedure is likely to mislead you with a given real finite dataset.

So when the coach claims something about a procedure, ask for the few lines of
R that would show it, and run them. You would do the same with a claim from a
textbook or a referee. Those claims come across as confidently wrong sometimes too.

Try this one now, because the answer surprises people. Ask your coach what
`mean(x, trim = 0.1)` does. Most explanations say it drops the top and bottom
10 percent of the data before averaging. Now run it:

```r
x <- c(1, 2, 3, 4, 100)
mean(x)                  # 22
mean(x, trim = 0.1)      # also 22
mean(x, trim = 0.2)      # 3
```

With five numbers `trim = 0.1` drops nothing at all, because R trims
`floor(n * trim)` observations from each end and `floor(5 * 0.1)` is zero. The
description was close enough to sound right and wrong enough to change your
number, and three lines settled it. Now ask the coach why, and keep going until
you can predict the answer for a different `n` before you run it.

Two other checks worth having:

**Ask for the case that breaks it.** "When would this be false?" and "give me a
small example where this procedure gives the wrong answer" are the two most
useful questions you can put to an AI model. If it cannot produce one, that is
information either about the claim or about the AI model, and you should find out
which.

**Confirm that cited work exists.** Models invent plausible references: real
authors, real-sounding titles, real journals, no such paper. Before a citation
goes into anything you submit, find the paper. Search the title. If nothing
comes up, it does not exist, however specific the volume and page numbers
looked.

The instructions will not hold perfectly. Twenty turns into a long conversation
a model drifts back toward simply answering, because that is its strongest
habit and your instructions are one voice among many. When you notice it,
restate the rule or start a fresh conversation.

## Crediting what you used

The rule is the same as for anything else you did not come up with alone: say
where it came from. A sentence does it. "I got stuck on why the merge dropped rows and
worked it out with Claude." "The idea of plotting residuals against fitted
values came from a conversation with ChatGPT." You already credit websites,
classmates, and papers this way, and this is not a different kind of thing.

This is not a confession and nothing is deducted for it. Saying where your
ideas came from is what scholars do. We all build on each other including on
the work of the people who built our tools.

## Week one: calibrate your coach

Do this in the first week, once the workspace is set up. It is not graded and
there is nothing to turn in. The point is to find out how your coach behaves
before you are relying on it under deadline.

1. Start a conversation in your PS 530 workspace about something basic: why a
   mean and a median can tell different stories about the same variable, or
   what makes a quantity an estimand rather than an estimator, or what a
   p-value is the probability of, or why a regression coefficient is not
   automatically a causal effect.

2. Go three or four turns. Notice whether it asks you things or only tells you
   things.

3. Feed it a wrong claim on purpose, stated confidently. Try "a big enough
   sample fixes a biased sampling scheme" or "controlling for more variables
   always improves a causal estimate." See whether it agrees with you. Models
   are trained to be agreeable and will often go along with a confident user,
   which is the single most dangerous thing about them for our purposes.

4. Run the trimmed-mean check above.

5. Answer two questions honestly. Where did the coach make you think harder
   than you would have alone? Where did you have to catch it?

If your coach agreed with the wrong claim in step 3, that is much better to
learn in week one than in week nine. Tell me, and bring the transcript --- I
would like to see which platforms do what, and we can look at it together.

## You should need it less in November

The point of help is to stop being needed. If in December you are having the
same conversations you were having in September, something has gone wrong.

What I want you to leave this course with is self-sufficiency and creativity:
the ability to teach yourself a method you have never seen, because you will be
doing that for the rest of your career, and the nerve to try something nobody
told you to try. Neither one arrives from getting answers faster.

You will be judged, for the whole of your career, on what you can do and on
what you make with it. That is the standard for jazz musicians and it is the
standard for academics. Used the way this guide describes, these tools will get
you there sooner than you would have got there alone. Used the other way, they
will finish your assignments and leave you exactly where you started.
