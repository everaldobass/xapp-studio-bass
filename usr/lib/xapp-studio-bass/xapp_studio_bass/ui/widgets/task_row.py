"""Linha de tarefa com progresso e cancelamento (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk, Pango

PangoEllipsize = Pango.EllipsizeMode


class TaskRow(Gtk.Box):
    """Uma linha na lista de tarefas ativas.

    Mostra: ícone, título, barra de progresso, mensagem, botão cancelar.
    """

    def __init__(self, tarefa_id: int, titulo: str, ao_cancelar=None) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.set_hexpand(True)
        self.set_border_width(4)
        self.tarefa_id = tarefa_id

        # Ícone
        self.icone = Gtk.Image()
        self.icone.set_from_icon_name("emblem-synchronizing-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
        self.pack_start(self.icone, False, False, 0)

        # Título
        self.lbl_titulo = Gtk.Label(label=titulo)
        self.lbl_titulo.set_hexpand(True)
        self.lbl_titulo.set_halign(Gtk.Align.START)
        self.lbl_titulo.set_ellipsize(PangoEllipsize.END)
        self.pack_start(self.lbl_titulo, True, True, 0)

        # Barra de progresso
        self.progresso = Gtk.ProgressBar()
        self.progresso.set_hexpand(True)
        self.progresso.set_show_text(True)
        self.progresso.set_fraction(0.0)
        self.pack_start(self.progresso, True, True, 0)

        # Mensagem
        self.lbl_msg = Gtk.Label(label="")
        self.lbl_msg.set_hexpand(True)
        self.lbl_msg.set_halign(Gtk.Align.START)
        self.lbl_msg.set_ellipsize(PangoEllipsize.END)
        self.lbl_msg.get_style_context().add_class("dim-label")
        self.pack_start(self.lbl_msg, True, True, 0)

        # Botão cancelar
        self.btn_cancelar = Gtk.Button.new_from_icon_name(
            "window-close-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_cancelar.set_tooltip_text("Cancelar tarefa")
        self.btn_cancelar.connect("clicked", self._clicar_cancelar)
        self.pack_start(self.btn_cancelar, False, False, 0)
        self.ao_cancelar = ao_cancelar

    def _clicar_cancelar(self, _btn) -> None:
        if self.ao_cancelar:
            self.ao_cancelar(self.tarefa_id)

    def atualizar(self, progresso: float | None, mensagem: str) -> None:
        """Atualiza a barra de progresso e a mensagem."""
        if progresso is not None:
            self.progresso.set_fraction(max(0.0, min(1.0, progresso / 100.0)))
            self.progresso.set_text(f"{progresso:.0f}%")
        self.lbl_msg.set_text(mensagem)

    def definir_estado(self, estado: str) -> None:
        """Muda o ícone e cor conforme o estado."""
        if estado == "succeeded":
            self.icone.set_from_icon_name("emblem-ok-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
            self.btn_cancelar.set_sensitive(False)
        elif estado == "failed":
            self.icone.set_from_icon_name("emblem-attention-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
            self.btn_cancelar.set_sensitive(False)
        elif estado == "cancelled":
            self.icone.set_from_icon_name("process-stop-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
            self.btn_cancelar.set_sensitive(False)
        else:
            self.icone.set_from_icon_name(
                "emblem-synchronizing-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
