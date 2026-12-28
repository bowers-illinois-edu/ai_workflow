#!/usr/bin/env python3
"""Tests that the corpus holds all of the text Jake types and nothing that a
program wrote.

Jake, 2026-12-28: "I want you to use all of the text that I myself type."
That day the corpus broke this rule in both directions.

  * It held 201 prompts marked as sent by a program, and they were 76
    percent of its text. Tuva wrote 126 of them. Most of the others came
    from tests in which Claude started another Claude session.
  * It lacked words Jake had typed: a message typed while Claude was working
    on the slash command that opened a session, words typed after a slash
    command, shell commands typed after "!", and an answer in a dialog he
    closed before answering every question.

Claude Code marks a session started by `claude -p`, which is how programs
start one, with entrypoint "sdk-cli" and gives its prompts no origin. An
editor such as Obsidian also leaves out the origin, but its entrypoint is
"sdk-ts", and Jake types there. So the two marks have to be read together.

Every message in this file is invented except the ones quoted above.

Run: python3 test_mine_all_and_only_his_words.py
"""

import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_mine_said_during_a_turn import (  # noqa: E402
    MineCase, dialog, dialog_answered, mt, question, typed_while_working)
from test_mine_transcripts import assistant, human  # noqa: E402


def at(minute):
    return "2026-08-01T10:%02d:00.000Z" % minute


def no_origin(text, ts, entrypoint):
    """A prompt whose record does not say that a person wrote it."""
    rec = human(text, ts, entrypoint=entrypoint)
    del rec["origin"]
    return rec


class WordsCase(MineCase):

    def humans(self, *records):
        return [row["human"] for row in self.mine(*records)]


class TestPromptsAProgramSent(WordsCase):

    def test_prompt_sent_by_a_program_is_left_out(self):
        self.assertEqual(self.humans(
            no_origin("You are doing one piece of research, unattended.",
                      at(0), "sdk-cli")), [])

    def test_message_typed_in_an_editor_or_the_desktop_app_is_kept(self):
        """These records have no origin either. Leaving out every record
        without one would lose what Jake typed there."""
        self.assertEqual(self.humans(
            no_origin("typed in Obsidian", at(0), "sdk-ts"),
            no_origin("typed in the desktop app", at(1), "claude-desktop")),
            ["typed in Obsidian", "typed in the desktop app"])

    def test_prompt_jake_may_have_typed_is_kept_by_name(self):
        """On 2026-09-07 the word "help" was sent through `claude -p`. Nothing
        in the record tells whether Jake typed it, so the script keeps a list
        of such messages, by session and time, and keeps each one listed."""
        help_ = no_origin("help", at(0), "sdk-cli")
        other = no_origin("Say hello in one sentence.", at(1), "sdk-cli")
        with mock.patch.object(mt, "KEPT_BY_NAME", {("sess", at(0))},
                               create=True):
            self.assertEqual(self.humans(help_, other), ["help"])


class TestWordsTypedBeforeAnyPrompt(WordsCase):
    """A session can open with a slash command. What Jake types while Claude
    works on the command has no earlier row, so it becomes a row."""

    def test_message_typed_while_claude_worked_becomes_a_row(self):
        rows = self.mine(
            human("<command-name>/handoff</command-name>", at(0)),
            assistant("Reading the project.", at(1)),
            typed_while_working("Skip the archive folder.", at(2)),
            typed_while_working("And the figures.", at(3)))
        self.assertEqual([r["human"] for r in rows],
                         ["Skip the archive folder."])
        self.assertEqual(rows[0]["assistant"], "Reading the project.")
        # The second message now has a row to go on, as in any other turn.
        self.assertEqual([m["human"] for m in rows[0]["typed_while_working"]],
                         ["And the figures."])

    def test_typed_answer_becomes_a_row_and_a_picked_one_does_not(self):
        """Claude wrote the words of an option, so a pick is not his text."""
        q = "Which project should the handoff cover?"
        qs = [question(q, ["This one", "All of them"])]
        for answer, expected in (("Only the paper.", ["Only the paper."]),
                                 ("This one", [])):
            with self.subTest(answer=answer):
                self.assertEqual(self.humans(
                    dialog("ask1", qs, at(0)),
                    dialog_answered("ask1", qs, {q: answer}, at(1))),
                    expected)


class TestWordsTypedAfterACommand(WordsCase):

    def command(self, words, ts):
        rec = human("<command-message>handoff</command-message>\n"
                    "<command-name>/handoff</command-name>\n"
                    "<command-args>%s</command-args>" % words, ts,
                    entrypoint="cli")
        # Most such records in the archive have neither mark.
        del rec["origin"], rec["promptSource"]
        return rec

    def test_words_after_a_slash_command_are_a_row(self):
        self.assertEqual(
            self.humans(self.command("and then are we done?", at(0))),
            ["and then are we done?"])

    def test_slash_command_with_no_words_is_not_a_row(self):
        self.assertEqual(self.humans(self.command("", at(0))), [])

    def test_shell_command_typed_after_an_exclamation_mark_is_a_row(self):
        rec = human("<bash-input>brew update</bash-input>", at(0),
                    entrypoint="cli")
        del rec["origin"], rec["promptSource"]
        self.assertEqual(self.humans(rec), ["brew update"])


class TestDialogClosedAfterOneAnswer(WordsCase):

    def test_the_answer_he_typed_is_kept(self):
        """Jake answers one question of two and closes the dialog. Claude Code
        marks the result as an error and puts his answer in its text."""
        first, second = "Which memo?", "Commit it?"
        qs = [question(first, ["The long one", "The short one"]),
              question(second, ["Yes", "No"])]
        text = (
            "The user doesn't want to proceed with this tool use. The tool "
            "use was rejected. To tell you how to proceed, the user said:\n"
            "The user wants to clarify these questions.\n\n"
            "    Questions asked:\n"
            '- "%s"\n  Answer: Please give me its name and path.\n'
            '- "%s"\n  (No answer provided)\n\n'
            "Note: The user's next message may contain a correction."
            % (first, second))
        rows = self.mine(
            human("Show me the memo.", at(0)),
            dialog("ask1", qs, at(1)),
            {"type": "user", "timestamp": at(2),
             "message": {"role": "user", "content": [
                 {"type": "tool_result", "tool_use_id": "ask1",
                  "is_error": True, "content": text}]},
             "toolUseResult": "Error: " + text})
        self.assertEqual(
            [(a["question"], a["answer"], a["typed"])
             for a in rows[0]["dialog_answers"]],
            [(first, "Please give me its name and path.", True)])


if __name__ == "__main__":
    unittest.main()
