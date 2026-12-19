"""Testes das views da interface (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[3] / "usr" / "lib" / "xapp-studio-bass" / "xapp_studio_bass"
UI_DIR = Path(__file__).resolve().parents[3] / "usr" / "share" / "xapp-studio-bass" / "views"


@pytest.mark.skipif(
    os.environ.get("DISPLAY") == "" and "GDK_BACKEND" not in os.environ,
    reason="Sem display GTK disponível",
)
def test_carregar_views_sem_erro():
    """As views devem ser instanciadas sem falhar."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.views.converter_view import ConverterView
    from xapp_studio_bass.ui.views.home_view import HomeView
    from xapp_studio_bass.ui.views.library_view import LibraryView
    from xapp_studio_bass.ui.views.settings_view import SettingsView
    from xapp_studio_bass.ui.views.stems_view import StemsView

    # Instancia todas as views (sem exibir)
    HomeView()
    ConverterView()
    StemsView()
    LibraryView()
    SettingsView()


def test_stems_botao_instalar_chama_backend():
    """O aviso de Demucs ausente deve oferecer instalacao real, nao um TODO."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.views.stems_view import StemsView

    chamadas: list[str] = []
    view = StemsView(ao_instalar_componente=chamadas.append)

    view.btn_instalar.clicked()

    assert chamadas == ["separation"]
    assert not view.btn_instalar.get_sensitive()
    assert "Instalando" in view.btn_instalar.get_label()


def test_stems_aviso_reflete_componente():
    """show_all() da janela nao pode deixar o aviso visivel com Demucs instalado."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.views.stems_view import StemsView

    view = StemsView()

    view.set_componentes_disponiveis(True)
    assert not view.infobar.get_visible()
    assert view.btn_separar.get_sensitive()

    view.set_componentes_disponiveis(False)
    assert view.infobar.get_visible()
    assert not view.btn_separar.get_sensitive()
    assert view.btn_instalar.get_sensitive()


def test_player_bar_criacao():
    """PlayerBar deve ser criada sem falhar (mesmo sem display, apenas widget tree)."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.widgets.player_bar import PlayerBar

    pb = PlayerBar(
        ao_tocar=lambda: None,
        ao_anterior=lambda: None,
        ao_proximo=lambda: None,
        ao_buscar=lambda s: None,
        ao_mudar_volume=lambda v: None,
        ao_mudar_mudo=lambda m: None,
        ao_favoritar=lambda f: None,
        ao_salvar_copia=lambda: None,
        ao_abrir_fila=lambda: None,
    )
    assert pb is not None
    pb.definir_faixa("Música de teste")
    pb.definir_tempo(30.0, 180.0)
    pb.definir_estado("playing")
    pb.definir_volume(0.5)
    pb.definir_analise(None)
    pb.definir_analise(type("A", (), {"bpm": 124.0, "key": "Am"})())


def test_task_row_criacao():
    """TaskRow deve ser criada e atualizar progresso."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.widgets.task_row import TaskRow

    row = TaskRow(1, "Teste de tarefa", ao_cancelar=lambda tid: None)
    assert row is not None
    row.atualizar(50.0, "Processando…")
    row.definir_estado("succeeded")


def test_mixer_panel_criacao():
    """MixerPanel deve ser criada com 4 canais."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.widgets.mixer_panel import MixerPanel

    mixer = MixerPanel()
    assert mixer is not None
    assert len(mixer.canais) == 4
    for kind in ("vocals", "drums", "bass", "other"):
        assert kind in mixer.canais


def test_helpers_format_tempo():
    """format_tempo deve formatar corretamente."""
    import sys

    sys.path.insert(0, str(SRC))

    from xapp_studio_bass.ui.helpers import format_tempo

    assert format_tempo(None) == "--:--"
    assert format_tempo(0) == "00:00"
    assert format_tempo(30) == "00:30"
    assert format_tempo(90) == "01:30"
    assert format_tempo(3661) == "01:01:01"
