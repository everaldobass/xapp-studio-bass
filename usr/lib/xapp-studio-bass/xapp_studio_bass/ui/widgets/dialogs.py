"""Diálogos reutilizáveis (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

from pathlib import Path

import gi

try:
    gi.require_version("Gdk", "3.0")
except ValueError:
    pass  # ja carregado
try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import GLib, Gtk


def _janela(parent) -> Gtk.Window | None:
    """Retorna uma Gtk.Window para servir de transient_for do diálogo."""
    if isinstance(parent, Gtk.Window):
        return parent
    try:
        toplevel = parent.get_toplevel() if parent is not None else None
    except Exception:
        toplevel = None
    return toplevel if isinstance(toplevel, Gtk.Window) else None


def _diretorio_inicial() -> str | None:
    """Abre o seletor em Música (ou home), nunca em uma pasta sem acesso."""
    try:
        musica = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC)
    except Exception:
        musica = None
    for candidato in (musica, GLib.get_home_dir()):
        if candidato and Path(candidato).is_dir():
            return candidato
    return None


def _criar_seletor(
    titulo: str,
    acao: Gtk.FileChooserAction,
    parent,
    cancelar: str,
    aceitar: str,
):
    """Usa FileChooserNative; cai para FileChooserDialog se o portal falhar."""
    janela = _janela(parent)
    dialog = None
    nativo = getattr(Gtk, "FileChooserNative", None)
    if nativo is not None:
        try:
            dialog = nativo.new(titulo, janela, acao, cancelar, aceitar)
        except Exception:
            dialog = None
    if dialog is None:
        dialog = Gtk.FileChooserDialog(
            title=titulo,
            parent=janela,
            action=acao,
            buttons=None,
        )
        dialog.add_button(cancelar, Gtk.ResponseType.CANCEL)
        dialog.add_button(aceitar, Gtk.ResponseType.ACCEPT)

    inicial = _diretorio_inicial()
    if inicial:
        try:
            dialog.set_current_folder(inicial)
        except Exception:
            pass
    return dialog


def confirm(parent, titulo: str, mensagem: str) -> bool:
    """Pergunta Sim/Nao. Retorna True se confirmado."""
    dialog = Gtk.MessageDialog(
        transient_for=_janela(parent),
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
        transient_for=_janela(parent),
        flags=0,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.OK,
        text=titulo,
    )
    dialog.format_secondary_text(mensagem + ("\n\nDetalhes: " + detalhe if detalhe else ""))
    dialog.run()
    dialog.destroy()


def info(parent, titulo: str, mensagem: str) -> None:
    """Mostra uma mensagem informativa."""
    dialog = Gtk.MessageDialog(
        transient_for=_janela(parent),
        flags=0,
        message_type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.OK,
        text=titulo,
    )
    dialog.format_secondary_text(mensagem)
    dialog.run()
    dialog.destroy()


def escolher_arquivo(parent, titulo: str, mult: bool = False) -> list[str] | str | None:
    """Seletor de arquivos. Com mult=True devolve lista de caminhos."""
    dialog = _criar_seletor(titulo, Gtk.FileChooserAction.OPEN, parent, "_Cancelar", "_Abrir")
    dialog.set_select_multiple(mult)
    try:
        resposta = dialog.run()
        if resposta != Gtk.ResponseType.ACCEPT:
            return None
        if mult:
            arquivos = dialog.get_files() or []
            caminhos = [f.get_path() for f in arquivos if f is not None and f.get_path()]
            if not caminhos:
                unico = dialog.get_file()
                if unico is not None and unico.get_path():
                    caminhos = [unico.get_path()]
            return caminhos or None
        arquivo = dialog.get_file()
        return arquivo.get_path() if arquivo is not None else None
    finally:
        dialog.destroy()


def escolher_pasta(parent, titulo: str) -> str | None:
    """Seletor de pasta."""
    dialog = _criar_seletor(
        titulo, Gtk.FileChooserAction.SELECT_FOLDER, parent, "_Cancelar", "_Selecionar"
    )
    try:
        resposta = dialog.run()
        if resposta != Gtk.ResponseType.ACCEPT:
            return None
        arquivo = dialog.get_file()
        return arquivo.get_path() if arquivo is not None else None
    finally:
        dialog.destroy()


def salvar_como(parent, titulo: str, nome_sugerido: str) -> str | None:
    """Seletor para salvar arquivo."""
    dialog = _criar_seletor(titulo, Gtk.FileChooserAction.SAVE, parent, "_Cancelar", "_Salvar")
    dialog.set_current_name(nome_sugerido)
    try:
        resposta = dialog.run()
        if resposta != Gtk.ResponseType.ACCEPT:
            return None
        arquivo = dialog.get_file()
        return arquivo.get_path() if arquivo is not None else None
    finally:
        dialog.destroy()
