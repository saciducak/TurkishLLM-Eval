import os

from turkishllm_eval.cli import load_env_file


def test_env_file_fills_missing_variables_only(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text(
        "# yorum\nTURKEVAL_A=bir\nexport TURKEVAL_B='iki'\nTURKEVAL_C=\nTURKEVAL_D=dört\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("TURKEVAL_D", "kabuk")
    for name in ("TURKEVAL_A", "TURKEVAL_B", "TURKEVAL_C"):
        monkeypatch.delenv(name, raising=False)

    load_env_file(env)

    assert os.environ["TURKEVAL_A"] == "bir"
    assert os.environ["TURKEVAL_B"] == "iki"
    assert "TURKEVAL_C" not in os.environ
    assert os.environ["TURKEVAL_D"] == "kabuk"
    for name in ("TURKEVAL_A", "TURKEVAL_B"):
        monkeypatch.delenv(name)


def test_missing_env_file_is_ignored(tmp_path):
    load_env_file(tmp_path / ".env")
