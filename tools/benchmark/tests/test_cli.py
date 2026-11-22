from river_benchmark import cli


def test_a_label_must_be_a_file_name(capsys):
    assert cli.main(["run", "--label", "a b", "--skip-real"]) == 2
    assert "--label" in capsys.readouterr().err


def test_the_real_record_needs_a_cache(monkeypatch, capsys):
    monkeypatch.delenv("BENCHMARK_CACHE_DIR", raising=False)
    assert cli.main(["run", "--label", "x"]) == 2
    assert "BENCHMARK_CACHE_DIR" in capsys.readouterr().err


def test_run_passes_the_arguments_to_the_exam(monkeypatch, tmp_path):
    calls = []

    def run(label, cache_dir, exam_path, history_dir, skip_real):
        calls.append((label, cache_dir, exam_path, history_dir, skip_real))
        return {"scorecard": {"optical_iou": 0.9}}, "r.json", "r.md"

    monkeypatch.setattr(cli.exam, "run", run)
    assert cli.main(["run", "--label", "dev", "--cache-dir", str(tmp_path), "--history-dir", "h"]) == 0
    assert calls == [("dev", str(tmp_path), None, "h", False)]
