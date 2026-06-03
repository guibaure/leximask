from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leximask.devtools import benchmark_tool
from tests import _path_setup  # noqa: F401


class BenchmarkToolTests(unittest.TestCase):
    def test_resolve_profile_returns_expected_profile(self) -> None:
        profile = benchmark_tool.resolve_profile("tiny")

        self.assertEqual(profile.name, "tiny")
        self.assertGreater(profile.file_count, 0)
        self.assertGreater(len(profile.rules), 0)

    def test_resolve_profile_rejects_unknown_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported benchmark profile"):
            benchmark_tool.resolve_profile("unknown")

    def test_run_benchmark_returns_expected_shape(self) -> None:
        result = benchmark_tool.run_benchmark("tiny")

        self.assertEqual(result["format"], "leximask/benchmark/v1")
        self.assertEqual(result["profile"], "tiny")
        self.assertIsNone(result["work_directory"])
        self.assertGreater(result["generated_file_count"], 0)
        self.assertGreater(result["generated_bytes"], 0)
        self.assertGreater(result["mapping_rule_count"], 0)
        self.assertGreaterEqual(result["plan_duration_seconds"], 0.0)
        self.assertGreaterEqual(result["apply_duration_seconds"], 0.0)
        self.assertGreaterEqual(result["reverse_duration_seconds"], 0.0)
        self.assertGreaterEqual(result["total_duration_seconds"], 0.0)
        self.assertIsInstance(result["peak_memory_bytes"], int)
        self.assertFalse(Path(result["repository_root"]).exists())

    def test_run_benchmark_keeps_workdir_when_requested(self) -> None:
        result = benchmark_tool.run_benchmark("tiny", keep_workdir=True)
        work_directory = Path(str(result["work_directory"]))

        try:
            self.assertTrue(work_directory.is_dir())
            self.assertTrue((work_directory / "repo").is_dir())
            self.assertTrue((work_directory / "mapping.csv").is_file())
        finally:
            shutil.rmtree(work_directory)

    def test_main_writes_json_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "benchmark.json"

            exit_code = benchmark_tool.main(["--profile", "tiny", "--output", str(output_path)])

            self.assertEqual(exit_code, 0)
            payload = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["profile"], "tiny")

    def test_main_without_output_file_still_succeeds(self) -> None:
        self.assertEqual(benchmark_tool.main(["--profile", "tiny"]), 0)

    def test_run_phase_raises_when_cli_fails(self) -> None:
        with (
            patch("leximask.devtools.benchmark_tool.cli.main", return_value=1),
            self.assertRaisesRegex(RuntimeError, "Benchmark phase failed"),
        ):
            benchmark_tool._run_phase(["plan"])

    def test_validate_apply_state_rejects_missing_targets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repository_root = Path(temporary_directory)
            with self.assertRaisesRegex(RuntimeError, "no transformed files"):
                benchmark_tool._validate_apply_state(repository_root, ())

            with self.assertRaisesRegex(RuntimeError, "missing after apply"):
                benchmark_tool._validate_apply_state(repository_root, (Path("missing.txt"),))

    def test_validate_reverse_state_rejects_missing_and_drifted_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repository_root = Path(temporary_directory)
            with self.assertRaisesRegex(RuntimeError, "missing after reverse"):
                benchmark_tool._validate_reverse_state(
                    repository_root,
                    {Path("alpha.txt"): "alpha\n"},
                )

            file_path = repository_root / "alpha.txt"
            file_path.write_text("omega\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "content drifted"):
                benchmark_tool._validate_reverse_state(
                    repository_root,
                    {Path("alpha.txt"): "alpha\n"},
                )

    def test_detect_git_commit_reads_git_metadata_variants(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repository_root = Path(temporary_directory)

            self.assertIsNone(benchmark_tool._resolve_git_directory(repository_root))
            self.assertIsNone(benchmark_tool._detect_git_commit_from_root(repository_root))

            git_pointer = repository_root / ".git"
            git_pointer.write_text("not-a-git-pointer\n", encoding="utf-8")
            self.assertIsNone(benchmark_tool._resolve_git_directory(repository_root))
            git_pointer.unlink()

            git_directory = repository_root / ".git"
            git_directory.mkdir()
            self.assertIsNone(benchmark_tool._detect_git_commit_from_root(repository_root))

            (git_directory / "HEAD").write_text("\n", encoding="utf-8")
            self.assertIsNone(benchmark_tool._detect_git_commit_from_root(repository_root))

            (git_directory / "HEAD").write_text("0123456789abcdef\n", encoding="utf-8")
            self.assertEqual(
                benchmark_tool._detect_git_commit_from_root(repository_root),
                "0123456",
            )

            refs_directory = git_directory / "refs" / "heads"
            refs_directory.mkdir(parents=True, exist_ok=True)
            (git_directory / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (refs_directory / "main").write_text("fedcba9876543210\n", encoding="utf-8")
            self.assertEqual(
                benchmark_tool._detect_git_commit_from_root(repository_root),
                "fedcba9",
            )
            (refs_directory / "main").unlink()
            self.assertIsNone(benchmark_tool._detect_git_commit_from_root(repository_root))

        with tempfile.TemporaryDirectory() as temporary_directory:
            repository_root = Path(temporary_directory)
            actual_git_directory = repository_root / "actual-git"
            actual_git_directory.mkdir()
            (repository_root / ".git").write_text("gitdir: actual-git\n", encoding="utf-8")
            (actual_git_directory / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (actual_git_directory / "packed-refs").write_text(
                "# pack-refs\nabc1234567890 refs/heads/main\n",
                encoding="utf-8",
            )
            self.assertEqual(
                benchmark_tool._detect_git_commit_from_root(repository_root),
                "abc1234",
            )

            (actual_git_directory / "packed-refs").write_text(
                "# pack-refs\n^ignored\n9999999999999 refs/heads/other\n",
                encoding="utf-8",
            )
            self.assertIsNone(benchmark_tool._detect_git_commit_from_root(repository_root))
