"""Run the notebook from the two distributed artifacts on a Linux CPU runtime."""
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat


def main():
    root = Path(__file__).resolve().parent
    notebook = nbformat.read(root / "Ferncastle_Support_Bot.ipynb", as_version=4)
    nbformat.validate(notebook)
    with TemporaryDirectory() as work:
        shutil.copy(root / "Ferncastle_Colab_inputs.zip", work)
        old = Path.cwd()
        os.chdir(work)
        sys.path.insert(0, work)
        try:
            ns = {"__name__": "__main__"}
            for number, cell in enumerate(notebook.cells):
                if cell.cell_type != "code":
                    continue
                exec(compile(cell.source, f"cell-{number}", "exec"), ns)
                assert not ns["hosted_demo"] and not ns["live"]
            assert len(ns["results"]) == 15
            assert not any(issues for reply, issues in ns["results"].values())
            assert ns["trace"]["authorized_rows"] and ns["trace"]["policy"]
            print("15/15 conversations and both T12 evidence sets checked.")
        finally:
            sys.path.pop(0)
            os.chdir(old)


if __name__ == "__main__":
    main()
