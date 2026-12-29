import unittest

from issue_task import MAX_BODY_CHARS, task_from_payload


def payload(**overrides):
    base = {
        "action": "labeled",
        "label": {"name": "agent"},
        "issue": {"number": 7, "title": "Crash on empty cart", "body": "Steps: open cart.", "state": "open"},
        "repository": {"full_name": "ishanshaurya/issue2pr"},
    }
    base.update(overrides)
    return base


class TaskFromPayload(unittest.TestCase):
    def test_agent_label_on_open_issue_makes_a_task(self):
        task = task_from_payload(payload())
        self.assertEqual(task.number, 7)
        self.assertEqual(task.repo, "ishanshaurya/issue2pr")
        self.assertTrue(task.text.startswith("Fix GitHub issue #7: Crash on empty cart"))

    def test_other_label_is_ignored(self):
        self.assertIsNone(task_from_payload(payload(label={"name": "bug"})))

    def test_closed_issue_is_ignored(self):
        closed = payload()
        closed["issue"] = {**closed["issue"], "state": "closed"}
        self.assertIsNone(task_from_payload(closed))

    def test_pull_request_is_ignored(self):
        pull = payload()
        pull["issue"] = {**pull["issue"], "pull_request": {}}
        self.assertIsNone(task_from_payload(pull))

    def test_long_body_is_truncated(self):
        long = payload()
        long["issue"] = {**long["issue"], "body": "x" * (MAX_BODY_CHARS + 50)}
        self.assertTrue(task_from_payload(long).text.endswith("[truncated]"))


if __name__ == "__main__":
    unittest.main()
