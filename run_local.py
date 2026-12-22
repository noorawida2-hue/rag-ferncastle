"""Launch the restricted local fixture only. Never use hosted database settings."""
from unittest.mock import patch
import argparse
import sys
import ferncastle_db as db
from ferncastle_rag import PolicyIndex
from test_ferncastle_db import DatabaseTests
from acceptance import record


def local_only(event, args):
    if event == "socket.connect":
        endpoint = args[1]
        if isinstance(endpoint, tuple) and endpoint[0] not in ("localhost", "127.0.0.1", "::1"):
            raise PermissionError("Offline evaluation requires a cached model")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--openai", action="store_true")
    args = parser.parse_args()
    if not args.openai:
        sys.addaudithook(local_only)
    index = PolicyIndex()
    try:
        DatabaseTests.setUpClass()
        with patch.object(db, "_connect", DatabaseTests().reader):
            record(index, args.openai)
    finally:
        DatabaseTests.doClassCleanups()
