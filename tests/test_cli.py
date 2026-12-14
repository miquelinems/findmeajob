from findmeajob import cli


def test_cli_before_setup(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("FINDMEAJOB_HOME", str(tmp_path / "empty"))
    assert cli.main(["scan"]) == 2
    err = capsys.readouterr().err
    assert 'Run "findmeajob setup" first.' in err
    assert "Traceback" not in err


def test_version(capsys):
    import pytest
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert "0.1.0" in capsys.readouterr().out
