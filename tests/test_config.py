from pathlib import Path

from codesage import config


def test_summary_returns_expected_keys() -> None:
    s = config.summary()
    expected = {
        "project_root",
        "openai_key_set",
        "model_generate",
        "model_grade",
        "embedding_model",
        "tavily_key_set",
        "data_dir",
        "chroma_dir",
        "enable_code_exec",
        "log_level",
    }
    assert expected.issubset(s.keys()), f"Missing keys: {expected - s.keys()}"


def test_summary_never_leaks_api_key() -> None:
    s = config.summary()
    assert "openai_api_key" not in s
    assert isinstance(s["openai_key_set"], bool)


def test_paths_are_absolute() -> None:
    assert Path(config.DATA_DIR).is_absolute()
    assert Path(config.CHROMA_DIR).is_absolute()


def test_enable_code_exec_is_bool_not_string() -> None:
    assert isinstance(config.ENABLE_CODE_EXEC, bool)
