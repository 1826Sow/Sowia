from types import SimpleNamespace

from i18n_streamlit import install_streamlit_localization


def _localized_select_slider(translate=lambda value, language: f"{language}:{value}"):
    captured = {}

    def select_slider(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return kwargs.get("value")

    st_module = SimpleNamespace(select_slider=select_slider, sidebar=None)
    install_streamlit_localization(st_module, translate, lambda: "English")
    return st_module, captured


def test_numeric_select_slider_options_keep_numeric_values_and_string_labels():
    st_module, captured = _localized_select_slider()

    result = st_module.select_slider(
        "Score", options=[1, 2, 3, 4, 5], value=3, key="intel_score"
    )

    assert result == 3
    assert captured["kwargs"]["options"] == [1, 2, 3, 4, 5]
    assert captured["kwargs"]["value"] == 3
    formatter = captured["kwargs"]["format_func"]
    assert [formatter(value) for value in [1, 2, 3, 4, 5]] == [
        "1", "2", "3", "4", "5"
    ]


def test_select_slider_custom_text_formatter_is_still_translated():
    st_module, captured = _localized_select_slider()

    st_module.select_slider(
        "Score",
        options=[1, 2, 3],
        value=2,
        format_func=lambda value: f"Level {value}",
    )

    formatter = captured["kwargs"]["format_func"]
    assert formatter(2) == "English:Level 2"


def test_select_slider_formatter_returns_empty_text_for_none():
    st_module, captured = _localized_select_slider()

    st_module.select_slider("Score", options=[None, 1], value=1)

    formatter = captured["kwargs"]["format_func"]
    assert formatter(None) == ""
