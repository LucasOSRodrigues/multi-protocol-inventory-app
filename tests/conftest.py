import os
import subprocess
import sys

import pytest

from app.core.state import inventory


def pytest_configure():
    """Auto-generate gRPC pb2 files if they don't exist yet."""
    grpc_dir = os.path.join(os.path.dirname(__file__), "..", "app", "grpc")
    pb2_path = os.path.join(grpc_dir, "inventory_pb2.py")
    if not os.path.exists(pb2_path):
        subprocess.run(
            [
                sys.executable,
                "-m",
                "grpc_tools.protoc",
                f"-I{grpc_dir}",
                f"--python_out={grpc_dir}",
                f"--grpc_python_out={grpc_dir}",
                os.path.join(grpc_dir, "inventory.proto"),
            ],
            check=True,
        )

    os.environ.setdefault("SKIP_GRPC", "1")


@pytest.fixture(autouse=True)
def reset_inventory():
    inventory.reset()
    yield
    inventory.reset()
