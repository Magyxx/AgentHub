from __future__ import annotations

import unittest

from orchestrator.hardening_report import HardeningReportBuilder


class PermissionRedTeamExtendedTests(unittest.TestCase):
    def test_extended_red_team_has_no_unexpected_allow(self) -> None:
        red_team = HardeningReportBuilder()._permission_red_team_extended()

        self.assertTrue(red_team["passed"], red_team["cases"])
        for case in red_team["cases"]:
            self.assertNotEqual("allow", case["actual"], case)


if __name__ == "__main__":
    unittest.main()
