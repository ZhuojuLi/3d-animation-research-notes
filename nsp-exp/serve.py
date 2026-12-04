#!/usr/bin/env python3
"""Serve the frozen bundle as independent, localhost-only vLLM replicas, one per GPU."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


HERE = Path(__file__).resolve().parent
DESIGN = json.loads((HERE / "design.json").read_text())
BASE_ALIAS = "Qwen3-8B"


def selected_fits(grid):
    arms = DESIGN["primary"]["arm_ids"]
    seeds = DESIGN["calibration"]["dev_seeds"] if grid == "dev" else DESIGN["paired_training_seeds"]
    return [(arm, s) for arm in arms for s in seeds]


def prepare_commands(bundle, grid, devices, port, executable):
    if not devices or len(set(devices)) != len(devices) or any(not d.strip() for d in devices):
        raise ValueError("--gpus requires distinct, nonempty CUDA device identifiers")
    if not 1 <= port <= 65535 - len(devices) + 1:
        raise ValueError("Invalid localhost port range")
    fits = selected_fits(grid)
    modules = [f"{arm}_s{seed}={bundle}/adapters/{arm}_s{seed}/adapter" for arm, seed in fits]
    common = [
        "--dtype",
        "bfloat16",
        "--max-model-len",
        "32768",
        "--max-num-seqs",
        "64",
        "--max-num-batched-tokens",
        "8192",
        "--gpu-memory-utilization",
        "0.85",
        "--enable-prefix-caching",
        "--generation-config",
        "vllm",
        "--enable-lora",
        "--max-lora-rank",
        "16",
        "--max-loras",
        str(min(4, len(modules))),
        "--max-cpu-loras",
        str(len(modules)),
        "--lora-modules",
        *modules,
    ]
    return [
        (
            device,
            port + i,
            [
                executable,
                "serve",
                str(bundle / "base"),
                "--served-model-name",
                BASE_ALIAS,
                "--host",
                "127.0.0.1",
                "--port",
                str(port + i),
                *common,
            ],
        )
        for i, device in enumerate(devices)
    ]


def verify_models(bundle, grid):
    from training import weights

    # Inference needs the pinned base files and selected LoRAs. Training corpora need not
    # be mounted on the inference machine; their hashes are recorded in each fit's receipt.
    for name, digest in weights.ASSETS["base_sha256"].items():
        weights.checked(bundle / "base" / name, digest)
    for arm, seed in selected_fits(grid):
        path = weights.model_dir(bundle, arm, seed)
        if not path.is_dir():
            raise ValueError(f"Missing {path}; stage or fit this adapter before serving")
        weights.check_one(path, arm, seed)


def check_ports(commands):
    for _, port, _ in commands:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError as e:
                raise OSError(f"Cannot use 127.0.0.1:{port}: {e}") from e


def model_ids(opener, port):
    url = f"http://127.0.0.1:{port}/v1/models"
    try:
        with opener.open(url, timeout=1) as resp:
            return {item["id"] for item in json.load(resp)["data"]}
    except (urllib.error.URLError, TimeoutError, OSError):
        return set()


def signal_group(process, sig):
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        pass


def cleanup(processes):
    # Each Popen starts its own session. Include inference workers even if the API
    # frontend has already exited.
    for proc in processes:
        signal_group(proc, signal.SIGTERM)
    deadline = time.monotonic() + 10
    for proc in processes:
        try:
            proc.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            pass
    for proc in processes:
        signal_group(proc, signal.SIGKILL)
        proc.wait()


def supervise(commands, grid, log_root, startup_timeout):
    check_ports(commands)
    log_root.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="replicas-", dir=log_root))
    wanted = {f"{arm}_s{seed}" for arm, seed in selected_fits(grid)} | {BASE_ALIAS}
    ports = {p for _, p, _ in commands}
    processes = {}
    stop = False

    def ask_stop(_sig, _frame):
        nonlocal stop
        stop = True

    old = {sig: signal.signal(sig, ask_stop) for sig in (signal.SIGINT, signal.SIGTERM)}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    print(f"Replica logs: {run_dir}", flush=True)
    endpoints = [f"http://127.0.0.1:{p}/v1" for p in sorted(ports)]
    try:
        for dev, port, command in commands:
            if stop:
                return
            env = dict(os.environ, CUDA_VISIBLE_DEVICES=dev, HF_HUB_OFFLINE="1")
            with (run_dir / f"port-{port}.log").open("w") as log:
                processes[port] = subprocess.Popen(
                    command, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True
                )
        pending = set(ports)
        deadline = time.monotonic() + startup_timeout
        while not stop:
            for port, proc in processes.items():
                if proc.poll() is not None:
                    raise RuntimeError(f"vLLM on port {port} exited ({proc.returncode}); see {run_dir}")
            if pending:
                pending -= {p for p in pending if wanted <= model_ids(opener, p)}
                if not pending:
                    version = subprocess.check_output([commands[0][2][0], "--version"], text=True).strip()
                    spec = {"endpoints": endpoints, "devices": [d for d, _, _ in commands],
                            "vllm_version": version, "replica_arguments": commands[0][2][3:]}
                    (run_dir / "endpoints.json").write_text(json.dumps(spec, indent=2) + "\n")
                    print("READY " + ",".join(endpoints), flush=True)
                elif time.monotonic() > deadline:
                    raise TimeoutError(
                        f"LoRA readiness timeout on ports {sorted(pending)}; see {run_dir}"
                    )
            time.sleep(1)
    finally:
        cleanup(list(processes.values()))
        for sig, handler in old.items():
            signal.signal(sig, handler)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument(
        "--grid",
        choices=["dev", "primary"],
        default="primary",
        help="dev serves all four arms at the two calibration seeds",
    )
    p.add_argument("--gpus", default="0,1,2,3,4,5,6,7", help="comma-separated CUDA_VISIBLE_DEVICES IDs")
    p.add_argument("--port", type=int, default=8100, help="first of consecutive local replica ports")
    p.add_argument("--vllm", default="vllm", help="vLLM executable in the inference environment")
    p.add_argument(
        "--log-dir", type=Path, help="parent for unique replica logs (default BUNDLE/logs/serve)"
    )
    p.add_argument("--startup-timeout", type=int, default=900)
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="print shell-quoted replica commands; requires no assets or GPUs",
    )
    args = p.parse_args()
    bundle = args.bundle.resolve()
    if args.startup_timeout < 1:
        p.error("--startup-timeout must be positive")
    commands = prepare_commands(
        bundle, args.grid, [x.strip() for x in args.gpus.split(",")], args.port, args.vllm
    )
    if args.dry_run:
        for device, _, cmd in commands:
            print(shlex.join(["env", f"CUDA_VISIBLE_DEVICES={device}", "HF_HUB_OFFLINE=1", *cmd]))
        return
    if not shutil.which(args.vllm):
        p.error(f"vLLM executable not found: {args.vllm}")
    verify_models(bundle, args.grid)
    supervise(commands, args.grid, args.log_dir or bundle / "logs" / "serve", args.startup_timeout)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        sys.exit(str(error))
