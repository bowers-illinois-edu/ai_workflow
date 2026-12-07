#!/usr/bin/env python3
"""Tests that the second reader is shown what Jake said while Claude worked.

Why this exists. `style_gate.py check` sends a draft reply to a second
reader. The reader is given the last four messages Jake typed and what
Claude wrote back, so that it can judge the draft as someone who has seen
only what Jake has seen. The function visible_turns reads those messages
from the session file that Claude Code keeps.

Jake can say something to Claude in three ways, and Claude Code writes each
to the session file in a different shape. He can type at a prompt after
Claude has finished. He can type while Claude is still working. He can
answer a dialog in which Claude asks a question and offers a few options.
Until 2026-12-07 visible_turns read only the first shape. On that day Jake
typed 11 messages at a prompt and 12 while Claude was working, and answered
6 dialogs. The reader then told Claude that Jake had never asked for
something that he had asked for in a message typed while Claude worked.

What the tests require:

  * A message typed while Claude worked is shown as Jake's, at the place in
    the conversation where he typed it.
  * An answer to a dialog is shown with the question it answers, because
    "the second one" means nothing alone.
  * Text that Claude Code writes in the same kinds of record is not shown:
    a notice that a background task ended, a message from another agent,
    the echo of a slash command, a system reminder, a note from a hook, and
    a dialog Jake closed without answering.
  * A message typed while Claude worked counts as one of Jake's last four
    messages. A dialog answer is shown but does not count as one of the
    four, so that four picked options cannot push Jake's request out of
    what the reader sees.

Every message in this file is invented. The tests are offline: the reader
is a stand-in that keeps what it was sent.

Run: python3 test_style_gate_said_during_a_turn.py   (or: make test-style-gate)
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "scripts"))
import style_gate as sg  # noqa: E402


# A message Jake typed at a prompt, in the shape Claude Code writes.
def typed_at_prompt(text):
    return {"type": "user", "origin": {"kind": "human"},
            "message": {"role": "user", "content": text}}


# Something Claude wrote that Jake saw.
def claude_wrote(text):
    return {"type": "assistant",
            "message": {"role": "assistant",
                        "content": [{"type": "text", "text": text}]}}


# A message Jake typed while Claude was still working, in the shape Claude
# Code writes.
def typed_while_working(text):
    return {"type": "attachment",
            "attachment": {"type": "queued_command", "prompt": text,
                           "commandMode": "prompt",
                           "origin": {"kind": "human"}, "humanTurn": True}}


# One question of a dialog, with the options Claude offers.
def question(text, labels):
    return {"question": text, "header": "Choice", "multiSelect": False,
            "options": [{"label": label, "description": ""}
                        for label in labels]}


# The record in which Claude opens a dialog.
def dialog(tool_id, questions):
    return {"type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": tool_id, "name": "AskUserQuestion",
                 "input": {"questions": questions}}]}}


# The record Claude Code writes when Jake answers a dialog. "answers" gives,
# for each question, what he picked or typed. "notes" gives what he added to
# an option, if anything.
def dialog_answered(tool_id, questions, answers, notes=None):
    return {"type": "user",
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_id,
                 "content": "Your questions have been answered."}]},
            "toolUseResult": {
                "questions": questions, "answers": answers,
                "annotations": {q: {"notes": note}
                                for q, note in (notes or {}).items()}}}


# The record Claude Code writes when Jake closes a dialog without answering.
def dialog_closed(tool_id):
    refusal = "The user doesn't want to proceed with this tool use."
    return {"type": "user",
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_id,
                 "is_error": True, "content": refusal}]},
            "toolUseResult": "Error: " + refusal}


class SessionCase(unittest.TestCase):

    # Before each test, make a folder that will be thrown away later.
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    # Write the records to a session file, one on each line, as Claude Code
    # does. Give back the path of the file.
    def session(self, records):
        path = os.path.join(self._tmp.name, "session.jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            for rec in records:
                fh.write(json.dumps(rec) + "\n")
        return path

    # What the reader would be shown of this session: a list of pairs. The
    # first part of a pair says who spoke. The second part is the text.
    def shown(self, records, **kw):
        return sg.visible_turns(self.session(records), **kw)

    # Only the text of each pair, joined, for tests that ask whether some
    # words are shown at all.
    def all_text(self, records):
        return "\n".join(text for (_who, text) in self.shown(records))


# Is a message typed while Claude worked shown to the reader as Jake's?
class TestMessageTypedWhileClaudeWorked(SessionCase):

    # Jake asks for a figure. While Claude draws it, Jake types that he wants
    # a log scale. The reader must see that message as Jake's. It must come
    # after what Claude wrote before it and before what Claude wrote after
    # it, because that is when Jake said it.
    def test_message_is_shown_as_jakes_where_he_typed_it(self):
        shown = self.shown([
            typed_at_prompt("Draw the figure."),
            claude_wrote("I am drawing it on a linear scale."),
            typed_while_working("Use a log scale."),
            claude_wrote("The figure is drawn on a log scale."),
        ])
        self.assertEqual(shown, [
            ("JAKE", "Draw the figure."),
            ("ASSISTANT", "I am drawing it on a linear scale."),
            ("JAKE", "Use a log scale."),
            ("ASSISTANT", "The figure is drawn on a log scale."),
        ])

    # This is the failure of 2026-12-07, with invented words. Jake asks for
    # two tables in a message typed while Claude worked. Then Claude checks a
    # draft that says there are two tables. The reader must be sent Jake's
    # message. Without it the reader would say that Jake never asked for two
    # tables.
    def test_reader_is_sent_the_message(self):
        transcript = self.session([
            typed_at_prompt("Summarize the results."),
            claude_wrote("I am building one table."),
            typed_while_working("Make two tables, one for each outcome."),
        ])
        draft = os.path.join(self._tmp.name, "draft.md")
        with open(draft, "w", encoding="utf-8") as fh:
            fh.write("We made two tables, one for each outcome.\n")
        sent = []

        def reader(prompt):
            sent.append(prompt)
            return "[]"

        log = os.path.join(self._tmp.name, "style_gate.jsonl")
        with contextlib.redirect_stdout(io.StringIO()):
            sg.run_check(draft, log, transcript, reader)
        self.assertIn("JAKE: Make two tables, one for each outcome.", sent[0])

    # When Jake pastes an image with a message, Claude Code stores a list
    # with a text part and an image part. The reader must see the words.
    def test_message_with_a_pasted_image_keeps_its_words(self):
        rec = typed_while_working("")
        rec["attachment"]["prompt"] = [
            {"type": "text", "text": "The legend covers the curve."},
            {"type": "image", "source": {"type": "base64", "data": "AAAA"}}]
        shown = self.shown([typed_at_prompt("Draw the figure."),
                            claude_wrote("Drawing."), rec])
        self.assertEqual(shown[-1], ("JAKE", "The legend covers the curve."))

    # A few records from October 2026 say that the message was a prompt but
    # do not say who sent it. Jake typed the ones we found. So a record like
    # that is shown when nothing else marks it as written by software.
    def test_older_record_that_names_no_sender_is_shown(self):
        rec = typed_while_working("Use the second definition.")
        del rec["attachment"]["origin"]
        del rec["attachment"]["humanTurn"]
        shown = self.shown([typed_at_prompt("Define the estimand."),
                            claude_wrote("Defining."), rec])
        self.assertEqual(shown[-1], ("JAKE", "Use the second definition."))


# Is text that software wrote kept away from the reader?
#
# The reader is meant to have seen only what Jake has seen. Claude Code uses
# the same kinds of record for text that Jake never saw or never wrote. If
# that text were shown as Jake's, the reader would think Jake had said it.
class TestSoftwareIsNotJake(SessionCase):

    # Run a short session with one extra record in it. Give back everything
    # the reader would be shown, as one piece of text.
    def text_with(self, rec):
        return self.all_text([typed_at_prompt("Run the simulation."),
                              claude_wrote("It is running."), rec])

    # Claude Code tells Claude that a background task ended. It uses the
    # same kind of record as for a message Jake typed. Jake did not write it.
    def test_notice_that_a_background_task_ended_is_not_shown(self):
        rec = typed_while_working(
            "<task-notification>job 7 finished</task-notification>")
        rec["attachment"]["commandMode"] = "task-notification"
        rec["attachment"]["origin"] = {"kind": "task-notification"}
        self.assertNotIn("job 7", self.text_with(rec))

    # Many such notices, most of them from before October 2026, do not say
    # who sent them. They still say that they are task notices and not
    # prompts.
    def test_older_task_notice_that_names_no_sender_is_not_shown(self):
        rec = typed_while_working(
            "<task-notification>job 7 finished</task-notification>")
        rec["attachment"]["commandMode"] = "task-notification"
        del rec["attachment"]["origin"]
        self.assertNotIn("job 7", self.text_with(rec))

    # Another agent can send Claude a message while Claude works. Jake did
    # not write it and does not see it.
    def test_message_from_another_agent_is_not_shown(self):
        rec = typed_while_working(
            "<agent-message>The tables are built.</agent-message>")
        rec["attachment"]["origin"] = {"kind": "peer"}
        rec["attachment"]["isMeta"] = True
        self.assertNotIn("tables are built", self.text_with(rec))

    # A slash command tells the software to do something. Claude Code writes
    # an echo of it. The script already hides that echo when Jake types the
    # command at a prompt. It must hide it here too.
    def test_echo_of_a_slash_command_is_not_shown(self):
        rec = typed_while_working("<command-name>/handoff</command-name>")
        self.assertNotIn("handoff", self.text_with(rec))

    # A reminder that the software puts into the conversation is not Jake's.
    def test_system_reminder_is_not_shown(self):
        rec = typed_while_working(
            "<system-reminder>The date has changed.</system-reminder>")
        self.assertNotIn("date has changed", self.text_with(rec))

    # A note from a hook is stored in a record of the same family, with a
    # different type. Only the type "queued_command" holds Jake's messages.
    def test_note_from_a_hook_is_not_shown(self):
        rec = {"type": "attachment",
               "attachment": {"type": "hook_additional_context",
                              "content": ["Run the style check."],
                              "prompt": "Run the style check."}}
        self.assertNotIn("style check", self.text_with(rec))

    # What a tool gives back to Claude is not shown, as before. Only the
    # answer to a dialog is something Jake said.
    def test_result_of_another_tool_is_not_shown(self):
        call = {"type": "assistant",
                "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "sh1", "name": "Bash",
                     "input": {"command": "ls"}}]}}
        result = {"type": "user",
                  "message": {"role": "user", "content": [
                      {"type": "tool_result", "tool_use_id": "sh1",
                       "content": "SECRET TOOL OUTPUT"}]},
                  "toolUseResult": {"stdout": "SECRET TOOL OUTPUT",
                                    "answers": {"hidden": "SECRET ANSWER"}}}
        text = self.all_text([typed_at_prompt("List the files."), call,
                              result])
        self.assertNotIn("SECRET", text)


# Is an answer to a dialog shown with its question?
class TestDialogAnswer(SessionCase):

    Q = "Which scale should the figure use?"

    # What the reader is shown when the session ends with one dialog.
    def shown_after(self, *records):
        return self.shown([typed_at_prompt("Draw the figure."),
                           claude_wrote("I have one question first.")]
                          + list(records))

    # Jake picks "Logarithmic". The reader must see one item that holds both
    # the question and the answer. The item's label must say it is Jake's.
    # The label is not plain "JAKE", because he picked the words and did not
    # type them.
    def test_picked_answer_is_shown_with_its_question(self):
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        shown = self.shown_after(dialog("ask1", qs),
                                 dialog_answered("ask1", qs,
                                                 {self.Q: "Logarithmic"}))
        who, text = shown[-1]
        self.assertEqual(who, sg.DIALOG_ROLE)
        self.assertIn("JAKE", who)
        self.assertNotEqual(who, "JAKE")
        self.assertIn(self.Q, text)
        self.assertIn("Logarithmic", text)
        self.assertLess(text.index(self.Q), text.index("Logarithmic"))

    # The answer comes after what Claude wrote before asking, and before what
    # Claude wrote next.
    def test_answer_is_shown_where_he_gave_it(self):
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        shown = self.shown_after(
            dialog("ask1", qs),
            dialog_answered("ask1", qs, {self.Q: "Logarithmic"}),
            claude_wrote("The figure is drawn on a log scale."))
        self.assertEqual([who for (who, _text) in shown],
                         ["JAKE", "ASSISTANT", sg.DIALOG_ROLE, "ASSISTANT"])

    # Jake types a message while Claude works. Then he answers a dialog. Then
    # he types another message while Claude works. The reader must see the
    # three in the order Jake produced them, so that it reads the request
    # and the answer as he gave them.
    def test_typed_messages_and_answers_keep_the_order_he_gave_them(self):
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        shown = self.shown_after(
            typed_while_working("Put both studies in one figure."),
            dialog("ask1", qs),
            dialog_answered("ask1", qs, {self.Q: "Logarithmic"}),
            typed_while_working("Label the axes in words."))
        self.assertEqual([who for (who, _text) in shown],
                         ["JAKE", "ASSISTANT", "JAKE", sg.DIALOG_ROLE, "JAKE"])
        self.assertEqual(shown[2][1], "Put both studies in one figure.")
        self.assertIn("Logarithmic", shown[3][1])
        self.assertEqual(shown[4][1], "Label the axes in words.")

    # Jake can ignore the options and type his own answer. The reader must
    # see what he typed.
    def test_answer_he_typed_himself_is_shown(self):
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        shown = self.shown_after(
            dialog("ask1", qs),
            dialog_answered("ask1", qs,
                            {self.Q: "Neither. What does scale mean here?"}))
        self.assertIn("Neither. What does scale mean here?", shown[-1][1])

    # Jake can pick an option and add a note to it. The note is his own
    # words, so the reader must see it.
    def test_note_he_added_is_shown(self):
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        shown = self.shown_after(
            dialog("ask1", qs),
            dialog_answered("ask1", qs, {self.Q: "Logarithmic"},
                            notes={self.Q: "Base ten, please."}))
        self.assertIn("Base ten, please.", shown[-1][1])

    # One dialog can ask two questions. The reader must see each answer
    # right after its own question, in the order Claude asked.
    def test_two_questions_keep_their_own_answers(self):
        q2 = "Should the legend sit inside the plot?"
        qs = [question(self.Q, ["Linear", "Logarithmic"]),
              question(q2, ["Inside", "Below"])]
        shown = self.shown_after(
            dialog("ask1", qs),
            dialog_answered("ask1", qs, {q2: "Below", self.Q: "Linear"}))
        text = shown[-1][1]
        places = [text.index(part) for part in (self.Q, "Linear", q2, "Below")]
        self.assertEqual(places, sorted(places))

    # Jake closes the dialog without answering. He said nothing, so nothing
    # is shown for it. The words Claude Code writes about the refusal are
    # not Jake's.
    def test_dialog_he_closed_shows_nothing(self):
        qs = [question(self.Q, ["Linear", "Logarithmic"])]
        shown = self.shown_after(dialog("ask1", qs), dialog_closed("ask1"))
        self.assertEqual([who for (who, _text) in shown],
                         ["JAKE", "ASSISTANT"])


# Which messages are the last four?
#
# The reader is shown the last four messages Jake typed and everything after
# the first of them.
class TestLastFourMessages(SessionCase):

    # Jake types one message at a prompt and then four while Claude works.
    # Those four are his last four messages. So the reader sees them and not
    # the first one.
    def test_message_typed_while_claude_worked_counts_as_one_of_the_four(self):
        records = [typed_at_prompt("Message zero."), claude_wrote("Working.")]
        for k in range(1, 5):
            records += [typed_while_working("Message %d." % k),
                        claude_wrote("Still working.")]
        jakes = [text for (who, text) in self.shown(records) if who == "JAKE"]
        self.assertEqual(jakes, ["Message 1.", "Message 2.", "Message 3.",
                                 "Message 4."])

    # Jake asks for a figure. Then Claude asks him five questions, one dialog
    # after another, and he picks an option each time. A picked option is a
    # word or two. If each one counted as a message, the reader would lose
    # the request and see only "Yes" five times. So the request must still
    # be shown, and so must all five answers.
    def test_dialog_answers_do_not_push_out_what_he_typed(self):
        records = [typed_at_prompt("Draw the figure for the second study.")]
        for k in range(5):
            q = "Question %d: is option %d right?" % (k, k)
            qs = [question(q, ["Yes", "No"])]
            records += [dialog("ask%d" % k, qs),
                        dialog_answered("ask%d" % k, qs, {q: "Yes"})]
        shown = self.shown(records)
        self.assertEqual(shown[0],
                         ("JAKE", "Draw the figure for the second study."))
        self.assertEqual(
            len([who for (who, _t) in shown if who == sg.DIALOG_ROLE]), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
