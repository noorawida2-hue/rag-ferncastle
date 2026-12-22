"""Local-only full-conversation tests. Emit only fictional evidence, no credentials."""
import json
import sys
import unittest
from unittest.mock import patch

import ferncastle_db
import test_ferncastle_db as fixtures
from acceptance import evidence, run
from ferncastle_rag import PolicyIndex


class Conversations(unittest.TestCase):
    def test_official_answers(self):
        index = PolicyIndex()
        harness = fixtures.DatabaseTests
        try:
            harness.setUpClass()
            with patch.object(ferncastle_db, "_connect", harness().reader):
                for n, _, _, reply, issues in run(index, live=False):
                    with self.subTest(case=n):
                        record = dict(case=n, mode=reply.mode, answer=reply.answer,
                                      issues=issues, problem=reply.problem)
                        if n == 12:
                            record["evidence"] = evidence(reply)
                        print(json.dumps(record, default=str), flush=True)
                        self.assertEqual(issues, [])
        finally:
            harness.doClassCleanups()


if __name__ == "__main__":
    from run_local import local_only
    sys.addaudithook(local_only)
    unittest.main()
