"""Multi-process concurrency tests for slot-reservation throttling (TDD Red)."""

from __future__ import annotations

import multiprocessing
import os
from pathlib import Path

from nim_worker.core import run_ask
from tests.integration.mock_nim_server import MockNimServer


def _worker_call(base_url: str, cfg_dir: str, state_dir: str, repo_dir: str, q: multiprocessing.Queue) -> None:
    os.environ["NVIDIA_API_KEY"] = "nvapi-conc-key"
    os.environ["NIM_BASE_URL"] = base_url
    os.environ["NIM_CONFIG_DIR"] = cfg_dir
    os.environ["NIM_STATE_DIR"] = state_dir
    os.environ["NIM_MODEL"] = "z-ai/glm-5.3-flash"
    os.environ["NIM_MIN_INTERVAL_SECONDS"] = "0.2"
    res = run_ask(prompt="hi", repo_root=repo_dir, interface="core")
    q.put(res["ok"])


def test_multiprocess_calls_respect_slot_interval(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    cfg_dir = tmp_path / "cfg"
    state_dir = tmp_path / "state"

    with MockNimServer() as srv:
        ctx = multiprocessing.get_context("spawn")
        q: multiprocessing.Queue = ctx.Queue()
        procs = [
            ctx.Process(target=_worker_call, args=(srv.base_url, str(cfg_dir), str(state_dir), str(repo), q))
            for _ in range(3)
        ]
        for p in procs:
            p.start()
        for p in procs:
            p.join(timeout=10.0)
            assert p.exitcode == 0

        results = [q.get(timeout=2.0) for _ in range(3)]
        assert all(results)
        times = sorted(srv.state.request_times)
        assert len(times) == 3
        assert (times[1] - times[0]) >= 0.15
        assert (times[2] - times[1]) >= 0.15
