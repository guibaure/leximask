"""Repeatable LexiMask benchmark harness."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import platform
import shutil
import tempfile
import time
import tracemalloc
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leximask import cli
from leximask.infrastructure.sidecar import plan_path


@dataclass(frozen=True)
class BenchmarkProfile:
    name: str
    file_count: int
    nested_directory_count: int
    directory_depth: int
    rules: tuple[tuple[str, str], ...]
    repeated_token_count: int
    line_count: int


def build_profiles() -> dict[str, BenchmarkProfile]:
    return {
        "tiny": BenchmarkProfile(
            name="tiny",
            file_count=4,
            nested_directory_count=2,
            directory_depth=2,
            rules=_build_rules(3),
            repeated_token_count=8,
            line_count=6,
        ),
        "small": BenchmarkProfile(
            name="small",
            file_count=18,
            nested_directory_count=4,
            directory_depth=3,
            rules=_build_rules(5),
            repeated_token_count=16,
            line_count=10,
        ),
        "scale": BenchmarkProfile(
            name="scale",
            file_count=100,
            nested_directory_count=8,
            directory_depth=5,
            rules=_build_rules(8),
            repeated_token_count=32,
            line_count=16,
        ),
        "wide": BenchmarkProfile(
            name="wide",
            file_count=90,
            nested_directory_count=18,
            directory_depth=2,
            rules=_build_rules(6),
            repeated_token_count=12,
            line_count=8,
        ),
        "deep": BenchmarkProfile(
            name="deep",
            file_count=24,
            nested_directory_count=3,
            directory_depth=10,
            rules=_build_rules(5),
            repeated_token_count=20,
            line_count=10,
        ),
        "large-text": BenchmarkProfile(
            name="large-text",
            file_count=6,
            nested_directory_count=3,
            directory_depth=3,
            rules=_build_rules(5),
            repeated_token_count=400,
            line_count=48,
        ),
        "many-rules": BenchmarkProfile(
            name="many-rules",
            file_count=30,
            nested_directory_count=5,
            directory_depth=3,
            rules=_build_rules(64),
            repeated_token_count=32,
            line_count=12,
        ),
    }


def resolve_profile(profile_name: str) -> BenchmarkProfile:
    try:
        return build_profiles()[profile_name]
    except KeyError as error:
        available = ", ".join(sorted(build_profiles()))
        raise ValueError(
            f"Unsupported benchmark profile: {profile_name}. Expected one of: {available}"
        ) from error


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a repeatable LexiMask benchmark profile.")
    parser.add_argument(
        "--profile",
        default="tiny",
        choices=tuple(sorted(build_profiles())),
        help="Benchmark profile to execute.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional JSON output file for benchmark results.",
    )
    parser.add_argument(
        "--keep-workdir",
        action="store_true",
        help="Keep the generated benchmark workspace instead of deleting it.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_argument_parser().parse_args(argv)
    result = run_benchmark(arguments.profile, keep_workdir=arguments.keep_workdir)
    payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if arguments.output is not None:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(payload, encoding="utf-8", newline="\n")
    print(payload, end="")
    return 0


def run_benchmark(profile_name: str, *, keep_workdir: bool = False) -> dict[str, Any]:
    profile = resolve_profile(profile_name)
    work_root = Path(tempfile.mkdtemp(prefix=f"leximask-benchmark-{profile.name}-"))
    repository_root = work_root / "repo"
    repository_root.mkdir()
    mapping_path = work_root / "mapping.csv"

    generated_files = _generate_repository(repository_root, profile)
    mapping_path.write_text(_build_mapping_csv(profile.rules), encoding="utf-8", newline="\n")
    generated_bytes = sum(len(content.encode("utf-8")) for content in generated_files.values())

    tracemalloc.start()
    started_at = time.perf_counter()
    plan_duration = _run_phase(
        [
            "--log-level",
            "ERROR",
            "plan",
            "--input",
            str(repository_root),
            "--mapping",
            str(mapping_path),
        ]
    )
    plan_payload = json.loads(plan_path(repository_root).read_text(encoding="utf-8"))
    transformed_targets = tuple(
        Path(str(entry["target_relative_path"])) for entry in plan_payload["files"]
    )
    apply_duration = _run_phase(["--log-level", "ERROR", "apply", "--input", str(repository_root)])
    _validate_apply_state(repository_root, transformed_targets)
    reverse_duration = _run_phase(
        ["--log-level", "ERROR", "reverse", "--input", str(repository_root)]
    )
    _validate_reverse_state(repository_root, generated_files)
    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    total_duration = time.perf_counter() - started_at

    result: dict[str, Any] = {
        "format": "leximask/benchmark/v1",
        "profile": profile.name,
        "work_directory": str(work_root) if keep_workdir else None,
        "repository_root": str(repository_root),
        "mapping_path": str(mapping_path),
        "generated_file_count": len(generated_files),
        "generated_bytes": generated_bytes,
        "mapping_rule_count": len(profile.rules),
        "plan_duration_seconds": round(plan_duration, 6),
        "apply_duration_seconds": round(apply_duration, 6),
        "reverse_duration_seconds": round(reverse_duration, 6),
        "total_duration_seconds": round(total_duration, 6),
        "peak_memory_bytes": peak_memory,
        "current_memory_bytes": current_memory,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "git_commit": _detect_git_commit(),
    }

    if not keep_workdir:
        shutil.rmtree(work_root)

    return result


def _build_rules(count: int) -> tuple[tuple[str, str], ...]:
    return tuple((f"token_{index:03d}", f"mask_{index:03d}_x") for index in range(count))


def _build_mapping_csv(rules: tuple[tuple[str, str], ...]) -> str:
    lines = ["source,replacement"]
    lines.extend(f"{source},{replacement}" for source, replacement in rules)
    return "\n".join(lines) + "\n"


def _generate_repository(repository_root: Path, profile: BenchmarkProfile) -> dict[Path, str]:
    generated_files: dict[Path, str] = {}
    directory_count = max(1, profile.nested_directory_count)
    rules = profile.rules
    for file_index in range(profile.file_count):
        nested_parts = [
            f"token_{level % len(rules):03d}_dir_{(file_index + level) % directory_count:02d}"
            for level in range(profile.directory_depth)
        ]
        file_directory = repository_root.joinpath(*nested_parts)
        file_directory.mkdir(parents=True, exist_ok=True)
        source_token, _ = rules[file_index % len(rules)]
        file_path = file_directory / f"{source_token}_file_{file_index:04d}.txt"
        file_content = _build_file_content(profile, file_index)
        file_path.write_text(file_content, encoding="utf-8", newline="\n")
        generated_files[file_path.relative_to(repository_root)] = file_content
    return generated_files


def _build_file_content(profile: BenchmarkProfile, file_index: int) -> str:
    rules = profile.rules
    lines: list[str] = []
    for line_index in range(profile.line_count):
        tokens = [
            rules[(file_index + token_index + line_index) % len(rules)][0]
            for token_index in range(profile.repeated_token_count)
        ]
        lines.append(" ".join(tokens))
    return "\n".join(lines) + "\n"


def _run_phase(arguments: list[str]) -> float:
    started_at = time.perf_counter()
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
        exit_code = cli.main(arguments)
    if exit_code != 0:
        raise RuntimeError(
            f"Benchmark phase failed for arguments {arguments!r}: "
            f"{stderr_buffer.getvalue() or stdout_buffer.getvalue()}"
        )
    return time.perf_counter() - started_at


def _validate_apply_state(repository_root: Path, transformed_targets: tuple[Path, ...]) -> None:
    if not transformed_targets:
        raise RuntimeError("Benchmark plan produced no transformed files")
    for relative_path in transformed_targets:
        if not (repository_root / relative_path).is_file():
            raise RuntimeError(f"Transformed file is missing after apply: {relative_path}")


def _validate_reverse_state(repository_root: Path, generated_files: dict[Path, str]) -> None:
    for relative_path, expected_content in generated_files.items():
        restored_path = repository_root / relative_path
        if not restored_path.is_file():
            raise RuntimeError(f"Original file is missing after reverse: {relative_path}")
        restored_content = restored_path.read_text(encoding="utf-8")
        if restored_content != expected_content:
            raise RuntimeError(f"Original file content drifted after reverse: {relative_path}")


def _detect_git_commit() -> str | None:
    return _detect_git_commit_from_root(Path(__file__).resolve().parents[3])


def _detect_git_commit_from_root(repository_root: Path) -> str | None:
    git_directory = _resolve_git_directory(repository_root)
    if git_directory is None:
        return None
    head_path = git_directory / "HEAD"
    if not head_path.is_file():
        return None
    head_value = head_path.read_text(encoding="utf-8").strip()
    if not head_value:
        return None
    if not head_value.startswith("ref: "):
        return head_value[:7] or None
    reference_name = head_value.removeprefix("ref: ").strip()
    reference_path = git_directory / Path(reference_name)
    if reference_path.is_file():
        reference_value = reference_path.read_text(encoding="utf-8").strip()
        return reference_value[:7] or None
    packed_refs_path = git_directory / "packed-refs"
    if not packed_refs_path.is_file():
        return None
    for packed_ref in packed_refs_path.read_text(encoding="utf-8").splitlines():
        if not packed_ref or packed_ref.startswith(("#", "^")):
            continue
        commit_hash, _, packed_reference_name = packed_ref.partition(" ")
        if packed_reference_name == reference_name:
            return commit_hash[:7] or None
    return None


def _resolve_git_directory(repository_root: Path) -> Path | None:
    git_entry = repository_root / ".git"
    if git_entry.is_dir():
        return git_entry
    if not git_entry.is_file():
        return None
    git_pointer = git_entry.read_text(encoding="utf-8").strip()
    if not git_pointer.startswith("gitdir: "):
        return None
    return (repository_root / git_pointer.removeprefix("gitdir: ").strip()).resolve()
