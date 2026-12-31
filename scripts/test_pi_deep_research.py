"""Offline checks for native research report acceptance."""
import unittest
from pi_deep_research import extract


class ResearchTest(unittest.TestCase):
    def test_requires_native_execution(self):
        events = [
            dict(type="system", subtype="init", slash_commands=["deep-research"]),
            dict(type="assistant", message=dict(content=[dict(type="tool_use", name="Workflow")])),
            dict(type="system", subtype="task_started"),
            dict(type="system", subtype="task_notification", status="completed"),
            dict(type="result", subtype="success", result="report"),
        ]
        self.assertEqual(extract(events), "report")
        self.assertEqual(extract(events + [dict(events[-1], result="final")]), "final")
        with self.assertRaises(SystemExit):
            extract(events[:3]+[dict(events[3], status="failed"), events[-1]])
        for i in range(len(events)):
            with self.assertRaises(SystemExit):
                extract(events[:i]+events[i+1:])
        for change in [dict(is_error=True), dict(permission_denials=["Workflow"]),
                       dict(result=" "), dict(subtype="error")]:
            with self.assertRaises(SystemExit):
                extract(events[:-1]+[{**events[-1], **change}])


if __name__ == "__main__":
    unittest.main()
