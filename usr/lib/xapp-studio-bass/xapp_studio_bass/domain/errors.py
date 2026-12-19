"""Hierarquia de erros tipados (doc 05).

A UI mostra .user_message (pt-BR); o log recebe .detail e o traceback.
"""


class StudioConvertError(Exception):
    """Erro base do aplicativo."""

    def __init__(
        self,
        message: str = "",
        user_message: str | None = None,
        detail: str | None = None,
        component: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.user_message = user_message or message
        self.detail = detail
        self.component = component


class ValidationError(StudioConvertError):
    """URL invalida, formato nao suportado, parametros invalidos."""


class DependencyMissingError(StudioConvertError):
    """Dependencia ausente (ffmpeg, yt-dlp, demucs, librosa...)."""

    def __init__(self, component: str, message: str = ""):
        super().__init__(
            message or f"Dependencia ausente: {component}",
            user_message=f"O componente '{component}' nao esta instalado.",
            component=component,
        )


class DownloadError(StudioConvertError):
    """Erro no download (yt-dlp)."""


class DownloadForbiddenError(DownloadError):
    """HTTP 403 - site recusou o download."""


class DownloadUnavailableError(DownloadError):
    """Conteudo indisponível, privado ou exige login."""


class ConversionError(StudioConvertError):
    """Erro na conversao (FFmpeg)."""


class IntegrityError(ConversionError):
    """Arquivo convertido corrompido ou truncado."""


class AnalysisError(StudioConvertError):
    """Erro na analise musical (librosa)."""


class SeparationError(StudioConvertError):
    """Erro na separacao de stems (Demucs)."""


class DeviceError(SeparationError):
    """GPU indisponível ou memoria insuficiente."""


class PlaybackError(StudioConvertError):
    """Erro de reproducao (GStreamer)."""


class StorageError(StudioConvertError):
    """Disco cheio, sem permissao, caminho invalido."""


class CancelledError(StudioConvertError):
    """Cancelamento pelo usuario (nao e falha)."""
