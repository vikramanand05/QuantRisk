"""Execute from repository root after producing the reference artifacts."""

import sys
from pathlib import Path

import nbformat
from jupyter_client import KernelManager
from nbclient import NotebookClient


def execute():
    targets = sorted(Path("notebooks").glob("*.ipynb"))
    if sys.argv[1:]:
        targets = [t for t in targets if t.name[:2] in sys.argv[1:]]
    km = KernelManager(kernel_name="python3")
    km.kernel_spec.argv[0] = sys.executable
    km.start_kernel()
    try:
        for path in targets:
            print(path, flush=True)
            nb = nbformat.read(path, as_version=4)
            client = NotebookClient(nb, timeout=300, km=km, record_timing=False)
            client.execute()
            nbformat.validate(nb)
            nbformat.write(nb, path)
            print("Executed", path, len(nb.cells[2].outputs), flush=True)
    finally:
        km.shutdown_kernel(now=True)


if __name__ == "__main__":
    execute()
