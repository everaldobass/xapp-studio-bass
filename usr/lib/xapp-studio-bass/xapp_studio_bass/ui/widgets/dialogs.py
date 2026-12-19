"""Diálogos reutilizáveis (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk  # noqa: E402

from ..helpers import format_tempo  # noqa: E402


def confirm(parent, titulo: str, mensagem: str) -> bool:
    """Pergunta Sim/Nao. Retorna True se confirmado."""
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


def error(parent, titulo: str, mensagem: str, detalhe: str | None = None) -> None:
    """Mostra um erro ao usuário."""
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.OK,
        text=titulo,
    )
    dialog.format_secondary_text(mensagem)
    if detalhe:
        dialog.format_secondary_text(mensagem + "\n\nDetalhes: " + detalhe)
    dialog.run()
    dialog.destroy()


def info(parent, titulo: str, mensagem: str) -> None:
    """Mostra uma mensagem informativa."""
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.OK,
        text=titulo,
    )
    dialog.format_secondary_text(mensagem)
    dialog.run()
    dialog.destroy()


def escolher_arquivo(parent, titulo: str, mult: bool = False) -> str | None:
    """Seletor de arquivo para abrir."""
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
    """Seletor de pasta."""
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


def salvar_como(parent, titulo: str, nome_sugerido: str) -> str | None:
    """Seletor para salvar arquivo."""
    dialog = Gtk.FileChooserNative.new(
        titulo,
        parent,
        Gtk.FileChooserAction.SAVE,
        "_Cancelar",
        "_Salvar",
    )
    dialog.set_current_name(nome_sugerido)
    resposta = dialog.run()
    caminho = None
    if resposta == Gtk.ResponseType.ACCEPT:
        arquivo = dialog.get_file()
        if arquivo is not None:
            caminho = arquivo.get_path()
    dialog.destroy()
    return caminho
