"""Private Linux PostgreSQL fixture for Colab. No hosted credentials or Python server wheel."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import psycopg
import ferncastle_db as db

ROOT = Path(__file__).resolve().parent


def server_bin():
    base = Path("/usr/lib/postgresql")
    choices = [p.parent for p in base.glob("*/bin/initdb")
               if p.parents[1].name.isdigit() and (p.parent / "pg_ctl").exists()]
    if not choices:
        raise RuntimeError("PostgreSQL server binaries missing. Run the Colab setup cell.")
    return max(choices, key=lambda p: int(p.parent.name))


def provision(connect, directory):
    """Only seed a newly initialized local cluster, never an ambient database."""
    with connect("postgres", autocommit=True) as admin:
        location, local = admin.execute(
            "SELECT current_setting('data_directory'), inet_server_addr() IS NULL"
        ).fetchone()
        if not local or Path(location).resolve() != directory.resolve():
            raise RuntimeError("Refusing to provision an unexpected server")
        seed = (ROOT / "data/ferncastle_seed.sql").read_text(encoding="utf-8-sig")
        # Omit the destructive reset preamble. A fresh cluster has no such schema.
        admin.execute(seed[seed.index("create schema ferncastle;"):])
        admin.execute((ROOT / "sql/review_reader.sql").read_text(encoding="utf-8-sig"))


@contextmanager
def isolated_orders():
    """A Unix socket in a private directory is the only path into this cluster."""
    if any(os.environ.get(k) for k in ("PGHOSTADDR", "PGSERVICE", "PGOPTIONS")):
        raise RuntimeError("Start a clean runtime without libpq connection overrides")
    binaries = server_bin()
    root = os.geteuid() == 0
    prefix = ["runuser", "-u", "postgres", "--"] if root else []
    with TemporaryDirectory(prefix="fc-", dir="/tmp") as temp:
        base = Path(temp)
        if root:
            shutil.chown(base, user="postgres", group="postgres")
        directory = base / "cluster"

        def pg(tool, *args):
            subprocess.run([*prefix, str(binaries / tool), "-D", str(directory), *args],
                           cwd=base, check=True, env={"PATH": os.defpath + ":/usr/sbin",
                                                      "LC_ALL": "C", "HOME": temp})

        def connect(role, **options):
            return psycopg.connect(host=temp, port=5432, dbname="postgres", user=role,
                                   connect_timeout=5, prepare_threshold=None, **options)

        def reader(customer_id):
            if not re.fullmatch(r"C-[0-9]{3}", customer_id):
                raise ValueError("Invalid application principal")
            return connect("ferncastle_c" + customer_id[2:])

        pg("initdb", "-U", "postgres", "--encoding=UTF8", "--no-locale",
           "--auth-local=trust", "--auth-host=reject")
        # The parent directory is private (0700). The server never listens on TCP.
        pg("pg_ctl", "-l", str(base / "postgres.log"), "-o",
           f"-c listen_addresses='' -k {temp} -c unix_socket_permissions=0700",
           "-w", "start")
        try:
            provision(connect, directory)
            with patch.object(db, "_connect", reader):
                yield
        finally:
            pg("pg_ctl", "-m", "fast", "-w", "stop")
