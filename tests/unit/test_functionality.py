"""Testes de regressão das ações da UI que estavam sem implementação."""

from __future__ import annotations

import os
import wave
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[3] / "usr" / "lib" / "xapp-studio-bass" / "xapp_studio_bass"
SEM_DISPLAY = os.environ.get("DISPLAY") == "" and "GDK_BACKEND" not in os.environ


def _criar_wav(caminho: Path) -> None:
    with wave.open(str(caminho), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(8000)
        arquivo.writeframes(b"\x00\x00" * 8000)


def test_diretorio_temporario_do_download_e_criado(tmp_path: Path) -> None:
    """TemporaryDirectory do download exige CACHE_DIR/tmp existente."""
    from xapp_studio_bass.paths import Paths

    paths = Paths(
        data_home=tmp_path / "data",
        config_dir=tmp_path / "config",
        cache_dir=tmp_path / "cache",
    )
    paths.ensure_directories()

    assert (tmp_path / "cache" / "tmp").is_dir()


def test_importar_arquivo_local_para_biblioteca(tmp_path: Path) -> None:
    """Adicionar arquivo na biblioteca nao pode depender de conversao."""
    from xapp_studio_bass.infrastructure.database import Database
    from xapp_studio_bass.services.library import LibraryService

    arquivo = tmp_path / "minha faixa.wav"
    _criar_wav(arquivo)

    servico = LibraryService(Database(tmp_path / "test.db"))
    track_id = servico.import_file(str(arquivo))
    faixas = servico.list_tracks()

    assert track_id > 0
    assert len(faixas) == 1
    assert faixas[0]["path"] == str(arquivo)
    assert faixas[0]["title"] == "minha faixa"
    assert faixas[0]["duration_s"] == pytest.approx(1.0, abs=0.1)


def test_erro_do_yt_dlp_aparece_para_o_usuario(monkeypatch) -> None:
    """Falha de download nao pode virar apenas 'codigo 1' sem contexto."""
    from xapp_studio_bass.domain.errors import DownloadError
    from xapp_studio_bass.services import downloader as modulo

    class Token:
        cancelled = False

    def falso_run(cmd, on_line=None, token=None, **_kwargs):
        if on_line:
            on_line("ERROR: [youtube]_video: Sign in to confirm you're not a bot")
        return 1

    monkeypatch.setattr(modulo, "run_streaming", falso_run)
    servico = modulo.DownloaderService()

    with pytest.raises(DownloadError) as exc:
        servico.download("https://www.youtube.com/watch?v=3pzQ9qrb5Ag", "/tmp", Token())

    assert "Sign in to confirm" in exc.value.user_message


def test_escolher_arquivo_multiplo_devolve_lista(monkeypatch) -> None:
    """mult=True usava get_file() e retornava apenas um arquivo."""
    from gi.repository import Gtk
    from xapp_studio_bass.ui.widgets import dialogs

    class Arquivo:
        def __init__(self, caminho: str) -> None:
            self.caminho = caminho

        def get_path(self) -> str:
            return self.caminho

    class DialogFalso:
        def set_select_multiple(self, _valor: bool) -> None:
            pass

        def run(self) -> int:
            return Gtk.ResponseType.ACCEPT

        def get_files(self):
            return [Arquivo("/tmp/a.wav"), Arquivo("/tmp/b.wav")]

        def get_file(self):
            return None

        def destroy(self) -> None:
            pass

    monkeypatch.setattr(dialogs, "_criar_seletor", lambda *a, **k: DialogFalso())

    assert dialogs.escolher_arquivo(None, "teste", mult=True) == ["/tmp/a.wav", "/tmp/b.wav"]


def test_conversor_adiciona_arquivos_e_envia_ao_backend(monkeypatch, tmp_path: Path) -> None:
    """O botão 'Adicionar arquivos' e o botão Converter devem funcionar."""
    from xapp_studio_bass.ui.views import converter_view
    from xapp_studio_bass.ui.widgets import dialogs

    a = tmp_path / "a.wav"
    b = tmp_path / "b.wav"
    _criar_wav(a)
    _criar_wav(b)

    monkeypatch.setattr(dialogs, "escolher_arquivo", lambda *args, **kwargs: [str(a), str(b)])
    chamadas: list[tuple[list[str], str]] = []
    view = converter_view.ConverterView(
        ao_converter_arquivos=lambda caminhos, fmt: chamadas.append((caminhos, fmt))
    )

    view._clicar_adicionar_arquivos(None)
    assert view.arquivos_selecionados == [str(a), str(b)]
    assert len(view.lista_arquivos.get_children()) == 2

    view.stack.set_visible_child_name("arquivo")
    view._clicar_converter(None)
    assert chamadas == [([str(a), str(b)], "mp3")]


def test_botao_colar_le_area_de_transferencia(monkeypatch) -> None:
    from xapp_studio_bass.ui.views import converter_view

    class ClipboardFalso:
        def wait_for_text(self) -> str:
            return "  https://www.youtube.com/watch?v=3pzQ9qrb5Ag  "

    monkeypatch.setattr(converter_view.Gtk.Clipboard, "get", lambda _selection: ClipboardFalso())
    view = converter_view.ConverterView()

    view._clicar_colar(None)

    assert view.entry_url.get_text() == "https://www.youtube.com/watch?v=3pzQ9qrb5Ag"


@pytest.mark.skipif(SEM_DISPLAY, reason="Sem display GTK disponível")
def test_biblioteca_abrir_pasta_usa_uri_do_desktop(monkeypatch, tmp_path: Path) -> None:
    """'Abrir pasta' nao pode depender de nemo instalado."""
    from xapp_studio_bass import window as janela_mod

    capturado: list[str] = []
    monkeypatch.setattr(
        janela_mod.Gtk,
        "show_uri_on_window",
        lambda _win, uri, _tempo: capturado.append(uri),
        raising=False,
    )

    diretorio = tmp_path / "musicas"
    diretorio.mkdir()
    win = janela_mod.XAppStudioBassWindow(application=None, backend_service=None)
    try:
        win._ao_abrir_pasta(str(diretorio / "faixa.wav"))
    finally:
        win.destroy()

    assert capturado and capturado[0].startswith("file://")
    assert capturado[0].endswith("musicas")
