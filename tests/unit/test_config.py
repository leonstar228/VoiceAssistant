from unittest.mock import patch

from main import create_agent


def test_environment_key_wins(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "environment-test")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    settings = {"GEMINI_API_KEY": "file-test", "GEMINI_MODEL": "test-model"}
    with patch("main.dotenv_values", return_value=settings), patch("main.Agent") as agent:
        create_agent()
        agent.assert_called_once_with("environment-test", "test-model")


def test_key_from_file_stays_out_of_environment(monkeypatch):
    import os

    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with patch("main.dotenv_values", return_value={"GOOGLE_API_KEY": "file-test"}), \
            patch("main.Agent") as agent:
        create_agent()
        assert agent.call_args.args[0] == "file-test"
        assert "GOOGLE_API_KEY" not in os.environ
