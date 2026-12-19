"""Utilitarios de UI (doc 06 - Interface GTK3 + XApp).

Carregamento de .ui, ícones, formatacao de tempo.
"""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk, GdkPixbuf  # noqa: E402


def load_ui(caminho_ui: str) -> Gtk.Builder:
    """Carrega um arquivo .ui com Gtk.Builder."""
    builder = Gtk.Builder()
    builder.add_from_path(caminho_ui)
    return builder


def icon_name_simbolico(nome_base: str) -> str:
    """Retorna o nome do icone simbolico a partir do nome base."""
    return f"{nome_base}-symbolic"


def format_tempo(segundos: float | None) -> str:
    """Formata segundos como MM:SS ou HH:MM:SS."""
    if segundos is None or segundos < 0:
        return "--:--"
    segundos = int(segundos)
    h, resto = divmod(segundos, 3600)
    m, s = divmod(resto, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def dialog_confirm(parent, titulo: str, mensagem: str) -> bool:
    """Dialog de confirmacao Sim/Nao. Retorna True se o usuario confirmou."""
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.QUESTION,
        buttons=Gtk.ButtonsType.YES_NO,
        text=titulo,
    )
    dialog.format_secondary_text(mensagem)
    resposta = dialog.run()
    dialog.destroy()
    return resposta == Gtk.ResponseType.YES


def dialog_error(parent, titulo: str, mensagem: str, detalhe: str | None = None) -> None:
    """Dialog de erro com opcao de ver detalhes."""
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.OK,
        text=titulo,
    )
    dialog.format_secondary_text(mensagem)
    if detalhe:
        dialog.format_secondary_text(mensagem + "\n\n" + detalhe)
    dialog.run()
    dialog.destroy()


def escolher_arquivo(parent, titulo: str, mult: bool = False) -> str | None:
    """Seletor de arquivo para abrir. Retorna o caminho ou None."""
    dialog = Gtk.FileChooserNative.new(
        titulo,
        parent,
        Gtk.FileChooserAction.OPEN,
        "_Cancelar",
        "_Abrir",
    )
    dialog.set_select_multiple(mult)
    resposta = dialog.run()
    caminho = None
    if resposta == Gtk.ResponseType.ACCEPT:
        arquivo = dialog.get_file()
        if arquivo is not None:
            caminho = arquivo.get_path()
    dialog.destroy()
    return caminho


def escolher_pasta(parent, titulo: str) -> str | None:
    """Seletor de pasta. Retorna o caminho ou None."""
    dialog = Gtk.FileChooserNative.new(
        titulo,
        parent,
        Gtk.FileChooserAction.SELECT_FOLDER,
        "_Cancelar",
        "_Selecionar",
    )
    resposta = dialog.run()
    caminho = None
    if resposta == Gtk.ResponseType.ACCEPT:
        arquivo = dialog.get_file()
        if arquivo is not None:
            caminho = arquivo.get_path()
    dialog.destroy()
    return caminho
