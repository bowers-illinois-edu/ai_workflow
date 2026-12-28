#!/usr/bin/env python3
"""Tests that the corpus keeps what the person said while Claude was working.

A person can say something to Claude Code in three ways, and Claude Code
writes each to the session file in a different shape.

  * He types a message at a prompt, after Claude has finished. That is a
    record of type "user". mine_transcripts.py has always read these, and
    each one is a row of the corpus.
  * He types a message while Claude is still working. That is a record of
    type "attachment" whose attachment has the type "queued_command".
  * Claude puts a question to him in a dialog with a few options, and he
    picks one or types his own answer. The question is a tool call named
    AskUserQuestion, and the answer comes back as the result of that call.

Until 2026-12-07 the script read only the first shape. In the session files
of the two weeks before that day, 423 of the 2,303 messages the person typed
were typed while Claude was working, and none of a sample of 40 was in the
corpus. A correction typed in the middle of a turn is evidence about how he
reads, the same as one typed at a prompt.

The tests require three things.

  * What he said during a turn is kept, in the order he said it, on the row
    of the turn he was in. A message typed while Claude worked goes in the
    row's "typed_while_working" list. A dialog answer goes in its
    "dialog_answers" list, with the question it answers.
  * Records that look alike but that he did not write are left out: a
    notice that a background task ended, a message from another agent, the
    echo of a slash command, a system reminder, a note from a hook, and a
    dialog he closed without answering.
  * Nothing that was in the corpus before changes. An experiment that began
    on 2026-11-25 counts rows and reads their "human" field, and nobody has
    decided whether its counts should include these messages. So the number
    of rows and the seven old fields of every row must be what they were.

Every message in this file is invented.

Run: python3 test_mine_said_during_a_turn.py   (or: make test-first-reader)
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, HERE)
import mine_transcripts as mt  # noqa: E402
# The three helpers that build a typed turn, a reply, and a session file.
from test_mine_transcripts import assistant, human, write_session  # noqa: E402

OLD_FIELDS = {"n", "ts", "project", "session", "model", "assistant", "human"}
NEW_FIELDS = {"typed_while_working", "dialog_answers"}


def typed_while_working(text, ts):
    """A record of the shape Claude Code writes when a person types a message
    while Claude is still working."""
    return {"type": "attachment", "timestamp": ts,
            "attachment": {"type": "queued_command", "prompt": text,
                           "commandMode": "prompt",
                           "origin": {"kind": "human"}, "humanTurn": True,
                           "timestamp": ts}}


def question(text, labels, multi=False):
    """One question of a dialog, with the options Claude offers."""
    return {"question": text, "header": "Choice", "multiSelect": multi,
            "options": [{"label": label, "description": ""}
                        for label in labels]}


def dialog(tool_id, questions, ts, model="claude-opus-5"):
    """The record in which Claude opens a dialog. It carries no prose."""
    return {"type": "assistant", "timestamp": ts,
            "message": {"role": "assistant", "model": model, "content": [
                {"type": "tool_use", "id": tool_id, "name": "AskUserQuestion",
                 "input": {"questions": questions}}]}}


def dialog_answered(tool_id, questions, answers, ts, notes=None):
    """The record Claude Code writes when the person answers a dialog.
    `answers` maps each question's text to what he picked or typed."""
    return {"type": "user", "timestamp": ts,
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_id,
                 "content": "Your questions have been answered."}]},
            "toolUseResult": {
                "questions": questions, "answers": answers,
                "annotations": {q: {"notes": note}
                                for q, note in (notes or {}).items()}}}


def dialog_closed(tool_id, ts):
    """The record Claude Code writes when the person closes a dialog without
    answering it."""
    refusal = "The user doesn't want to proceed with this tool use."
    return {"type": "user", "timestamp": ts,
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_id,
                 "is_error": True, "content": refusal}]},
            "toolUseResult": "Error: " + refusal}


class MineCase(unittest.TestCase):
    """Each test writes session files into a folder that is thrown away."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)

    def mine(self, *records, **kw):
        write_session(self.d, "proj", "sess", list(records))
        return mt.mine(self.d, **kw)


class TestMessagesTypedWhileClaudeWorked(MineCase):
    """A message typed in the middle of a turn is something the person said."""

    def test_message_is_kept_on_the_row_of_the_turn_he_was_in(self):
        """He asks for something at a prompt. While Claude works he types a
        correction. The correction must be in the corpus, on the row of the
        request, because that is the turn it interrupted."""
        rows = self.mine(
            human("Please shorten the abstract.", "2026-08-01T10:00:00.000Z"),
            assistant("I am cutting the second sentence.",
                      "2026-08-01T10:00:30.000Z"),
            typed_while_working("No, keep the second sentence.",
                                "2026-08-01T10:00:40.000Z"),
            assistant("Done. The abstract has 120 words.",
                      "2026-08-01T10:01:00.000Z"))
        self.assertEqual(len(rows), 1)
        said = rows[0]["typed_while_working"]
        self.assertEqual([m["human"] for m in said],
                         ["No, keep the second sentence."])
        self.assertEqual(said[0]["ts"], "2026-08-01T10:00:40.000Z")

    def test_message_is_paired_with_the_prose_written_just_before_it(self):
        """The pair of prose and reaction is the unit of evidence. For a
        message typed during a turn, the prose is what Claude had written
        when he typed it, not the reply that ended the turn before, and not
        what Claude wrote afterward."""
        rows = self.mine(
            assistant("Which file?", "2026-08-01T09:59:00.000Z",
                      model="claude-opus-5"),
            human("The abstract.", "2026-08-01T10:00:00.000Z"),
            assistant("I am cutting the second sentence.",
                      "2026-08-01T10:00:30.000Z", model="claude-opus-5-5"),
            typed_while_working("No, keep the second sentence.",
                                "2026-08-01T10:00:40.000Z"),
            assistant("Done.", "2026-08-01T10:01:00.000Z"))
        said = rows[0]["typed_while_working"][0]
        self.assertEqual(said["assistant"],
                         "I am cutting the second sentence.")
        self.assertEqual(said["model"], "claude-opus-5-5")

    def test_messages_keep_the_order_he_typed_them(self):
        """Two messages in one turn stay in order. Each belongs to the turn
        he was in, so a message typed in a later turn goes on the later
        row."""
        rows = self.mine(
            human("Draw the figure.", "2026-08-01T10:00:00.000Z"),
            assistant("Drawing.", "2026-08-01T10:00:10.000Z"),
            typed_while_working("Use a log scale.",
                                "2026-08-01T10:00:20.000Z"),
            assistant("Rescaling.", "2026-08-01T10:00:30.000Z"),
            typed_while_working("And label the axes.",
                                "2026-08-01T10:00:40.000Z"),
            assistant("The figure is drawn.", "2026-08-01T10:01:00.000Z"),
            human("Now the table.", "2026-08-01T10:02:00.000Z"),
            assistant("Building it.", "2026-08-01T10:02:10.000Z"),
            typed_while_working("Three columns only.",
                                "2026-08-01T10:02:20.000Z"))
        self.assertEqual([m["human"] for m in rows[0]["typed_while_working"]],
                         ["Use a log scale.", "And label the axes."])
        self.assertEqual([m["human"] for m in rows[1]["typed_while_working"]],
                         ["Three columns only."])

    def test_long_prose_before_the_message_is_cut_like_a_row(self):
        """A row keeps the end of a long reply, the part nearest the
        reaction. The prose kept with a message typed during a turn is cut
        the same way."""
        rows = self.mine(
            human("Go on.", "2026-08-01T10:00:00.000Z"),
            assistant("HEAD" + "x" * 5000 + "TAIL",
                      "2026-08-01T10:00:30.000Z"),
            typed_while_working("What is x?", "2026-08-01T10:00:40.000Z"),
            tail=4)
        self.assertEqual(rows[0]["typed_while_working"][0]["assistant"],
                         "TAIL")

    def test_message_with_a_pasted_image_keeps_its_words(self):
        """When he pastes an image with a message, Claude Code stores a list
        of blocks, not a string. The words he typed are in the text block."""
        rec = typed_while_working("", "2026-08-01T10:00:40.000Z")
        rec["attachment"]["prompt"] = [
            {"type": "text", "text": "The legend covers the curve."},
            {"type": "image", "source": {"type": "base64", "data": "AAAA"}}]
        rows = self.mine(
            human("Draw the figure.", "2026-08-01T10:00:00.000Z"),
            assistant("Drawing.", "2026-08-01T10:00:10.000Z"), rec)
        self.assertEqual([m["human"] for m in rows[0]["typed_while_working"]],
                         ["The legend covers the curve."])

    def test_older_record_with_no_origin_is_kept(self):
        """Some records from October 2026 say the message was a prompt but
        do not say who sent it. He typed the ones we found, so a record
        with no origin is kept when nothing marks it as machinery."""
        rec = typed_while_working("Use the second definition.",
                                  "2026-08-01T10:00:40.000Z")
        del rec["attachment"]["origin"]
        del rec["attachment"]["humanTurn"]
        rows = self.mine(
            human("Define the estimand.", "2026-08-01T10:00:00.000Z"),
            assistant("Defining.", "2026-08-01T10:00:10.000Z"), rec)
        self.assertEqual([m["human"] for m in rows[0]["typed_while_working"]],
                         ["Use the second definition."])

    def test_rewritten_session_keeps_each_message_once(self):
        """The archive can hold two copies of one session: a dated copy made
        before Claude Code rewrote the file, and the current one. A message
        in both copies is one message. A message that only the current copy
        holds still goes on its row, although the row was first read from
        the dated copy."""
        start = [
            human("Draw the figure.", "2026-08-01T10:00:00.000Z"),
            assistant("Drawing.", "2026-08-01T10:00:10.000Z"),
            typed_while_working("Use a log scale.",
                                "2026-08-01T10:00:20.000Z")]
        later = [
            assistant("Rescaling.", "2026-08-01T10:00:30.000Z"),
            typed_while_working("And label the axes.",
                                "2026-08-01T10:00:40.000Z")]
        write_session(self.d, "proj", "sess.2026-08-02", start)
        write_session(self.d, "proj", "sess", start + later)
        rows = mt.mine(self.d)
        self.assertEqual(len(rows), 1)
        self.assertEqual([m["human"] for m in rows[0]["typed_while_working"]],
                         ["Use a log scale.", "And label the axes."])


class TestMachineryIsNotSomethingHeSaid(MineCase):
    """Claude Code uses the same kind of record for text nobody typed. The
    corpus must hold only what the person wrote, or the reader built from it
    would be a model of the software."""

    def said_during(self, rec):
        rows = self.mine(
            human("Run the simulation.", "2026-08-01T10:00:00.000Z"),
            assistant("It is running.", "2026-08-01T10:00:10.000Z"), rec)
        self.assertEqual(len(rows), 1)
        return rows[0]["typed_while_working"] + rows[0]["dialog_answers"]

    def test_notice_that_a_background_task_ended_is_left_out(self):
        """Claude Code tells Claude that a background task ended with the
        same kind of record. The software wrote it."""
        rec = typed_while_working(
            "<task-notification>job 7 finished</task-notification>",
            "2026-08-01T10:00:40.000Z")
        rec["attachment"]["commandMode"] = "task-notification"
        rec["attachment"]["origin"] = {"kind": "task-notification"}
        del rec["attachment"]["humanTurn"]
        self.assertEqual(self.said_during(rec), [])

    def test_older_task_notice_with_no_origin_is_left_out(self):
        """Many task notices, most of them from before October 2026, carry
        no origin. The mode still says what the record is."""
        rec = typed_while_working(
            "<task-notification>job 7 finished</task-notification>",
            "2026-08-01T10:00:40.000Z")
        rec["attachment"]["commandMode"] = "task-notification"
        del rec["attachment"]["origin"]
        del rec["attachment"]["humanTurn"]
        self.assertEqual(self.said_during(rec), [])

    def test_message_from_another_agent_is_left_out(self):
        """Another agent can send Claude a message in the middle of a turn.
        It arrives as a prompt, but its origin is not the person."""
        rec = typed_while_working(
            "<agent-message>The tables are built.</agent-message>",
            "2026-08-01T10:00:40.000Z")
        rec["attachment"]["origin"] = {"kind": "peer"}
        rec["attachment"]["isMeta"] = True
        del rec["attachment"]["humanTurn"]
        self.assertEqual(self.said_during(rec), [])

    def test_echo_of_a_slash_command_is_left_out(self):
        """A slash command is an instruction to the software, not prose. The
        script already drops its echo from the turns typed at a prompt, and
        the same rule holds here."""
        rec = typed_while_working(
            "<command-name>/handoff</command-name>",
            "2026-08-01T10:00:40.000Z")
        self.assertEqual(self.said_during(rec), [])

    def test_system_reminder_is_left_out(self):
        """A reminder that the software injects is not his, whatever the
        record says about its origin."""
        rec = typed_while_working(
            "<system-reminder>The date has changed.</system-reminder>",
            "2026-08-01T10:00:40.000Z")
        self.assertEqual(self.said_during(rec), [])

    def test_note_from_a_hook_is_left_out(self):
        """A hook's note is an attachment too, of another type. Only the
        type "queued_command" holds messages he typed."""
        rec = {"type": "attachment", "timestamp": "2026-08-01T10:00:40.000Z",
               "attachment": {"type": "hook_additional_context",
                              "content": ["Run the style check."],
                              "prompt": "Run the style check."}}
        self.assertEqual(self.said_during(rec), [])

    def test_empty_message_is_left_out(self):
        """A message with no words is evidence of nothing."""
        rec = typed_while_working("   ", "2026-08-01T10:00:40.000Z")
        self.assertEqual(self.said_during(rec), [])


class TestDialogAnswers(MineCase):
    """An answer he gives in a dialog is something the person said, and it
    means nothing without the question."""

    Q = "Which scale should the figure use?"

    def answers_to(self, *records):
        rows = self.mine(
            human("Draw the figure.", "2026-08-01T10:00:00.000Z"),
            assistant("I have one question first.",
                      "2026-08-01T10:00:10.000Z", model="claude-opus-5-5"),
            *records)
        self.assertEqual(len(rows), 1)
        return rows[0]["dialog_answers"]

    def test_picked_answer_is_kept_with_its_question(self):
        """He picks one of the options. The corpus keeps the question, the
        answer, the time, and the last prose Claude wrote before asking.
        "typed" is false, because Claude wrote the words of the option."""
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs, {self.Q: "Logarithmic"},
                            "2026-08-01T10:00:50.000Z"))
        self.assertEqual(got, [{
            "ts": "2026-08-01T10:00:50.000Z", "model": "claude-opus-5-5",
            "assistant": "I have one question first.", "question": self.Q,
            "answer": "Logarithmic", "typed": False, "notes": ""}])

    def test_answer_he_typed_himself_is_marked_typed(self):
        """He can ignore the options and type an answer. Those are his own
        words, so "typed" is true. A later count of his complaints can then
        read typed answers and skip picked ones."""
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs,
                            {self.Q: "Neither. What does scale mean here?"},
                            "2026-08-01T10:00:50.000Z"))
        self.assertEqual(got[0]["answer"],
                         "Neither. What does scale mean here?")
        self.assertTrue(got[0]["typed"])

    def test_several_picked_options_are_not_marked_typed(self):
        """When a question allows several options, Claude Code joins the
        ones he picked with a comma and a space. He typed none of it."""
        q = "Which sections need a figure?"
        qs = [question(q, ["Design", "Results", "Appendix"], multi=True)]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs, {q: "Design, Results"},
                            "2026-08-01T10:00:50.000Z"))
        self.assertEqual(got[0]["answer"], "Design, Results")
        self.assertFalse(got[0]["typed"])

    def test_picked_options_with_commas_in_them_are_not_marked_typed(self):
        """An option's own words can hold a comma, so the picked options
        cannot be told apart by splitting the answer at commas. He still
        typed none of it. If he adds words of his own, he typed part of
        it, and the answer is marked typed."""
        q = "Which sections need a figure?"
        labels = ["Design, with the strata", "Results", "Appendix"]
        qs = [question(q, labels, multi=True)]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs,
                            {q: "Design, with the strata, Results"},
                            "2026-08-01T10:00:50.000Z"))
        self.assertFalse(got[0]["typed"])
        got = self.answers_to(
            dialog("ask2", qs, "2026-08-01T10:01:20.000Z"),
            dialog_answered("ask2", qs,
                            {q: "Results, and one in the abstract"},
                            "2026-08-01T10:01:50.000Z"))
        self.assertTrue(got[-1]["typed"])

    def test_note_he_added_to_an_option_is_kept(self):
        """He can pick an option and add a note. The note is his own
        words."""
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs, {self.Q: "Logarithmic"},
                            "2026-08-01T10:00:50.000Z",
                            notes={self.Q: "Base ten, please."}))
        self.assertEqual(got[0]["notes"], "Base ten, please.")
        self.assertFalse(got[0]["typed"])

    def test_each_question_of_one_dialog_is_kept_in_order(self):
        """One dialog can hold several questions. Each answer is kept with
        its own question, in the order Claude asked them."""
        q2 = "Should the legend sit inside the plot?"
        qs = [question(self.Q, ["Linear", "Logarithmic"]),
              question(q2, ["Inside", "Below"])]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs, {q2: "Below", self.Q: "Linear"},
                            "2026-08-01T10:00:50.000Z"))
        self.assertEqual([(a["question"], a["answer"]) for a in got],
                         [(self.Q, "Linear"), (q2, "Below")])

    def test_dialog_he_closed_without_answering_gives_nothing(self):
        """Closing a dialog is not an answer. What he types next, at the
        prompt, is already a row."""
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        got = self.answers_to(
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_closed("ask1", "2026-08-01T10:00:50.000Z"))
        self.assertEqual(got, [])

    def test_result_of_another_tool_gives_nothing(self):
        """Every tool's result comes back as the same kind of record. Only
        the result of a dialog holds something he said."""
        shell = {"type": "assistant", "timestamp": "2026-08-01T10:00:20.000Z",
                 "message": {"role": "assistant", "content": [
                     {"type": "tool_use", "id": "sh1", "name": "Bash",
                      "input": {"command": "ls"}}]}}
        listing = {"type": "user", "timestamp": "2026-08-01T10:00:21.000Z",
                   "message": {"role": "user", "content": [
                       {"type": "tool_result", "tool_use_id": "sh1",
                        "content": "abstract.tex"}]},
                   "toolUseResult": {"stdout": "abstract.tex",
                                     "answers": {"x": "y"}}}
        self.assertEqual(self.answers_to(shell, listing), [])

    def test_rewritten_session_keeps_each_answer_once(self):
        """As with typed messages: an answer found in the dated copy of a
        session and in the current copy is one answer."""
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        records = [
            human("Draw the figure.", "2026-08-01T10:00:00.000Z"),
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs, {self.Q: "Linear"},
                            "2026-08-01T10:00:50.000Z")]
        write_session(self.d, "proj", "sess.2026-08-02", records)
        write_session(self.d, "proj", "sess", records)
        rows = mt.mine(self.d)
        self.assertEqual(len(rows[0]["dialog_answers"]), 1)


class TestSaidBeforeAnyTypedTurn(MineCase):
    """A session can begin with a slash command, which is not a row. Until
    2026-12-28 what he said during that first turn was left out. That day Jake
    asked for all of the text he types, so a message he typed there is a row.
    An option he picked there is Claude's text and is still left out unless a
    row came before it."""

    def records(self):
        q = "Which project should the handoff cover?"
        qs = [question(q, ["This one", "All of them"])]
        return [
            human("<command-name>/handoff</command-name>",
                  "2026-08-01T10:00:00.000Z"),
            assistant("Reading the project.", "2026-08-01T10:00:10.000Z"),
            dialog("ask1", qs, "2026-08-01T10:00:20.000Z"),
            dialog_answered("ask1", qs, {q: "This one"},
                            "2026-08-01T10:00:30.000Z"),
            typed_while_working("Skip the archive folder.",
                                "2026-08-01T10:00:40.000Z"),
            assistant("The handoff is written.", "2026-08-01T10:01:00.000Z"),
            human("Thank you.", "2026-08-01T10:02:00.000Z")]

    def test_what_he_typed_is_a_row_and_what_he_picked_is_not(self):
        rows = self.mine(*self.records())
        self.assertEqual([r["human"] for r in rows],
                         ["Skip the archive folder.", "Thank you."])
        for row in rows:
            self.assertEqual(row["typed_while_working"], [])
            self.assertEqual(row["dialog_answers"], [])

    def test_caller_can_learn_what_was_left_out(self):
        """Leaving something out without saying so is how the corpus lost
        these messages in the first place. mine() hands back what found no
        row when the caller passes a list for it."""
        left_out = []
        self.mine(*self.records(), left_out=left_out)
        self.assertEqual([x["answer"] for x in left_out], ["This one"])

    def test_command_line_reports_how_many_were_left_out(self):
        """The nightly job's log must show the count, before the summary
        line that it has always ended with."""
        write_session(self.d, "proj", "sess", self.records())
        out = os.path.join(self.d, "corpus.jsonl")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(mt.main(["--root", self.d, "--out", out]), 0)
        lines = err.getvalue().strip().splitlines()
        self.assertIn("1 options picked before", lines[0])
        self.assertTrue(lines[-1].startswith("2 turns, "), lines[-1])


class TestWhatWasInTheCorpusDoesNotChange(MineCase):
    """An experiment counts the rows of the corpus and reads their old
    fields. Reading more of the session must not move any of them."""

    Q = "Which scale should the figure use?"

    def session(self, with_new_records):
        """One session, with or without the records the script used to
        skip. The typed turns and the replies are the same in both."""
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        records = [
            (False, assistant("Which file?", "2026-08-01T09:59:00.000Z")),
            (False, human("The abstract.", "2026-08-01T10:00:00.000Z")),
            (False, assistant("I am cutting the second sentence.",
                              "2026-08-01T10:00:30.000Z",
                              model="claude-opus-5-5")),
            (True, typed_while_working("No, keep the second sentence.",
                                       "2026-08-01T10:00:40.000Z")),
            (True, dialog("ask1", qs, "2026-08-01T10:00:45.000Z")),
            (True, dialog_answered("ask1", qs, {self.Q: "What is a scale?"},
                                   "2026-08-01T10:00:50.000Z")),
            (False, human("What does 'cut' mean here?",
                          "2026-08-01T10:02:00.000Z")),
            (True, typed_while_working("Never mind, I see it.",
                                       "2026-08-01T10:02:05.000Z")),
            (False, assistant("Done.", "2026-08-01T10:03:00.000Z")),
            (False, human("Thank you.", "2026-08-01T10:04:00.000Z"))]
        return [rec for (new, rec) in records if with_new_records or not new]

    def rows(self, with_new_records):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        write_session(d, "proj", "sess", self.session(with_new_records))
        return mt.mine(d)

    def test_old_fields_are_what_they_were(self):
        """Mine the session twice, once with the messages typed during a
        turn and the dialog and once without them. The rows must be the
        same in number and order, and each of the seven old fields must
        hold the same value. In particular a message typed during a turn
        does not become a row, and the dialog does not change which prose
        the next typed turn is paired with."""
        with_them = self.rows(True)
        without = self.rows(False)
        self.assertEqual(len(with_them), 3)
        self.assertEqual(
            [{k: r[k] for k in OLD_FIELDS} for r in with_them],
            [{k: r[k] for k in OLD_FIELDS} for r in without])
        self.assertEqual(with_them[1]["assistant"],
                         "I am cutting the second sentence.")

    def test_every_row_has_the_old_fields_and_the_two_new_lists(self):
        """A reader of the corpus can count on both lists being there,
        empty when he said nothing during the turn."""
        for row in self.rows(True) + self.rows(False):
            self.assertEqual(set(row), OLD_FIELDS | NEW_FIELDS)
            self.assertIsInstance(row["typed_while_working"], list)
            self.assertIsInstance(row["dialog_answers"], list)
        self.assertEqual(self.rows(False)[0]["typed_while_working"], [])

    def test_written_file_has_one_line_per_typed_turn(self):
        """The file on disk is what the experiment's scripts open. It must
        have one line for each turn typed at a prompt and no others, and
        the summary must count only those turns' characters, as before."""
        write_session(self.d, "proj", "sess", self.session(True))
        out = os.path.join(self.d, "corpus.jsonl")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(mt.main(["--root", self.d, "--out", out]), 0)
        with open(out) as fh:
            rows = [json.loads(line) for line in fh]
        self.assertEqual([r["human"] for r in rows],
                         ["The abstract.", "What does 'cut' mean here?",
                          "Thank you."])
        typed = len("The abstract.What does 'cut' mean here?Thank you.")
        self.assertIn("3 turns, ", err.getvalue())
        self.assertIn("%d characters" % typed, err.getvalue())

    def test_monthly_count_of_turns_does_not_change(self):
        """The nightly check compares the corpus with the archive by
        counting turns per month. The count must stay a count of turns
        typed at a prompt, or the check would report a difference that is
        not a loss."""
        self.assertEqual(mt.turns_by_month(self.rows(True)),
                         mt.turns_by_month(self.rows(False)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
