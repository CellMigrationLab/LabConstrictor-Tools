"""A tool whose library leaves a non-daemon thread running after it returns (as PyTorch Lightning or CUDA can)."""

import threading
import time

from labconstrictor_tools import Scalars, tool


@tool("Leaves a thread running")
def leaves_a_thread(seconds: float = 120.0) -> Scalars:
    threading.Thread(target=time.sleep, args=(seconds,), name="lingering-library-thread").start()
    return {"started": 1.0}
