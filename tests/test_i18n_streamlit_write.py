"""Ensure st.write translates catalogue labels without touching user content."""

from i18n import translate
from i18n_streamlit import install_streamlit_localization


class FakeStreamlit:
    def __init__(self):
        self.written = []

    def write(self, *args, **kwargs):
        self.written.append((args, kwargs))


def test_write_translates_only_curated_interface_labels():
    st = FakeStreamlit()
    install_streamlit_localization(st, translate, lambda: "English")

    st.write("Projets récents", "SOW IA")
    st.write("SOW IA RLS TEST 19d6a023df274f31")

    assert st.written[0][0] == ("Recent projects", "SOW IA")
    assert st.written[1][0] == ("SOW IA RLS TEST 19d6a023df274f31",)
