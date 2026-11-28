"""Read Linux cgroup v2 counters for one Docker container from the benchmark host."""

import subprocess
import threading
import time
from pathlib import Path


def container_group(container):
    pid = subprocess.check_output(["docker", "inspect", "-f", "{{.State.Pid}}", container], text=True).strip()
    for line in Path(f"/proc/{pid}/cgroup").read_text().splitlines():
        if line.startswith("0::/"):
            directory = Path("/sys/fs/cgroup") / line.removeprefix("0::/")
            if directory != Path("/sys/fs/cgroup") and (directory / "memory.current").is_file():
                return directory
    raise RuntimeError(f"Cannot locate the host cgroup v2 counters for {container}")


class Sample:
    def __init__(self, directory, *additional):
        self.cpu = [entry / "cpu.stat" for entry in (directory, *additional)]
        self.memory = [entry / "memory.current" for entry in (directory, *additional)]
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._poll)
        self.error = None

    def _cpu_us(self):
        return sum(int(dict(line.split() for line in path.read_text().splitlines())["usage_usec"]) for path in self.cpu)

    def _memory_bytes(self):
        return sum(int(path.read_text()) for path in self.memory)

    def _poll(self):
        try:
            while not self.stop.wait(0.005):
                self.peak = max(self.peak, self._memory_bytes())
        except OSError as error:
            self.error = error

    def __enter__(self):
        self.baseline = self.peak = self._memory_bytes()
        self.thread.start()
        self.start_cpu = self._cpu_us()
        self.start_ns = time.perf_counter_ns()
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            self.elapsed_ms = (time.perf_counter_ns() - self.start_ns) / 1e6
            self.cpu_ms = (self._cpu_us() - self.start_cpu) / 1000
            end_memory = self._memory_bytes()
        finally:
            self.stop.set()
            self.thread.join()
        if self.error:
            raise self.error
        self.peak = max(self.peak, end_memory)

    def metrics(self):
        return {
            "cpu_ms": self.cpu_ms,
            "cpu_pct_one_core": round(100 * self.cpu_ms / self.elapsed_ms, 2),
            "ram_before_mib": round(self.baseline / 2**20, 3),
            "ram_peak_sampled_mib": round(self.peak / 2**20, 3),
        }
