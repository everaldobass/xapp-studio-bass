# Decisoes tomadas (XApp Studio Bass)

Este arquivo registra decisoes tomadas durante o desenvolvimento, conforme
exigido por `docs/00-LEIA-PRIMEIRO-IA.md`.

| # | Decisao | Motivo |
|---|---------|--------|
| D1 | Nome do pacote: `xapp-studio-bass` (modulo `xapp_studio_bass`) | Nome solicitado pelo usuário; diferenciado do `studio-convert` da documentacao |
| D2 | Schema GSettings: `com.github.everaldobass.xapp_studio_bass` | GSettings nao aceita hifeno; dominio proprio (nao `com.linuxmint.*`) |
| D3 | ID da aplicacao: `com.github.everaldobass.XAppStudioBass` | Consistente com `StartupWMClass` e `.desktop` |
| D4 | Nome exibido: `XApp Studio Bass` | Reflete o foco em XApp (Cinnamon/Mint) |
| D5 | Pacote Debian nativo (`3.0 (native)`), arquitetura `all` | Padrao P1-P3 do mint-dev-tools |
| D6 | GTK 3 + XApp 1.0 (nao GTK4/Libadwaita) | Padrao do Cinnamon e do tema Mint (doc 00, regra 2) |
| D7 | Python 3 puro + PyGObject, lançadores finos em `usr/bin/` | Padrao P4, P9, P13 do mint-dev-tools |
| D8 | Componentes pesados (torch, demucs, librosa) em venv do usuario | Doc 03, Nivel 2; nao quebra o Python do sistema |
| D9 | E-mail do mantenedor: `SEU-EMAIL@exemplo.com` | Ajustar antes de publicar |
| D10 | `Task` e `AnalysisResult` são dataclasses `frozen=True` | Imutabilidade garante consistência entre camadas; o `id` é definido apos gravacao via `object.__setattr__` |
| D11 | `EventBus` despacha diretamente sem aplicacao GTK ativa | Permite testes de unidade sem main loop; usa `GLib.idle_add` apenas quando `Gtk.Application.get_default()` existe |
| D12 | `run_streaming` aguarda `proc.wait()` apos leitura | Garante que `returncode` esteja disponível antes de retornar |
| D13 | `unique_path` nao cria arquivos, apenas retorna caminho | A criacao de arquivos e responsabilidade do chamador |
| D14 | UI construída em código com XApp.GtkWindow + HeaderBar (sem .ui complexo) | Simplicidade e consistência com mint-show-gvfs-metadata; .ui placeholder existe para validacao |
| D15 | Botões com ícone usam Gtk.Button.new_from_icon_name + set_image | GTK 3 nao tem Button.set_icon_name; contorno padronizado via metodo _set_icon |
| D16 | Cinco views como Gtk.Box independentes, adicionadas ao Gtk.Stack | Navegação simples via stack.set_visible_child_name() |
| D17 | `run_streaming` usado no conversor FFmpeg (não `subprocess.run`) | `-progress pipe:1` exige leitura linha a linha para não travar o pipe |
| D18 | `unique_path` chamado antes de criar o arquivo temporário | Evita que `tmp_saida` e `destino_final` tenham nomes diferentes |
| D19 | Caminhos XDG expandidos com `os.path.expanduser()` | `~` não é expandido automaticamente pelo `Path()` |
| D20 | Diretório padrão vazio usa `MUSIC_DIR/convertidos` ou `MUSIC_DIR/downloads` | `Path("")` resolve para diretório atual, não para padrão |
| D21 | Player baseado em GStreamer `playbin` (não pipeline manual) | `playbin` descobre demuxer/decodificador automaticamente; não precisa converter MP3 para WAV antes de tocar |
| D22 | Timer de posição a cada 250 ms via `GLib.timeout_add` | Atualiza a barra de progresso apenas enquanto tocando |
| D23 | Estado do player publicado no EventBus (`player.state`, `player.position`, `player.eos`, `player.error`, `player.metadata`) | Desacopla player da UI; permite múltiplos ouvintes |
| D24 | `seek` usa `Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT` | Busca rápida em unidades-chave; busca precisa configurável nas preferências |
| D25 | Biblioteca usa SQLite com WAL e foreign_keys=ON | Banco relacional para faixas, stems e tarefas (doc 11) |
| D26 | Tabela `tracks` com upsert por caminho | Evita duplicatas quando o mesmo arquivo é reimportado |
| D27 | Tabela `tasks` com estados queued/running/succeeded/failed/cancelled | Rastreamento completo do ciclo de vida das tarefas |
| D28 | Tabela `stems` com cascade delete em tracks | Stem removido automaticamente quando a faixa origem é removida |
| D29 | Busca da biblioteca usa LIKE parametrizado | Evita injeção SQL; suporta caracteres especiais (%) |
| D30 | `remove_track(delete_files=True)` envia para lixeira via `Gio.File.trash()` | Segurança: não apaga definitivamente sem confirmação |
| D31 | Analise roda em subprocesso (venv) via worker JSON linha a linha | Processo da interface nunca importa librosa; protege a UI de travar |
| D32 | Cache de analise: SHA1(caminho_absoluto + tamanho + mtime_ns) | Invalida automaticamente quando o arquivo muda; escrita atomica |
| D33 | Worker imprime linhas JSON: progress e result | Comunicacao simples entre processo da interface e worker do venv |
| D34 | BPM ajustado de oitavas (70-180) configuravel | Evita BPMs duplicados (ex: 60 vs 120 vs 240) |
| D35 | Separacao roda em subprocesso (venv) via worker Demucs | Processo da interface nunca importa torch/demucs |
| D36 | Worker --probe diagnostica hardware (torch, cuda, vram) | Ajuda o usuario a escolher dispositivo ideal |
| D37 | Validacao de 4 stems com duracao similar (+/-20ms) | Garante saida consistente do Demucs |
| D38 | Stems salvos em MUSIC_DIR/stems/<faixa>/<modelo>/ | Organizacao clara de saida por faixa e modelo |
| D39 | DeviceError se GPU solicitada mas indisponivel | Nao cai em CPU silenciosamente (doc 10) |
| D40 | Fallback CPU opcional via configuracao | Usuario pode optar por tentar CPU em caso de falha GPU |
| D41 | Instalacao de componentes via TaskManager sínseca no CLI | CLI usa `run_inline` para executar instalacao sem GLib main loop |
| D42 | EventBus `dependency.changed` notifica UI apos instalacao | Atualiza tabela de componentes automaticamente |
| D43 | Area de texto com saida do pip recolhível via Expander | Nao polui a interface quando nao esta instalando |
| D44 | Barra de progresso durante instalacao de componente | Feedback visual ao usuario durante download do PyTorch/Demucs |
| D45 | Notificacoes via Gio.Notification quando tarefas concluem/falham | So mostra se janela nao tem foco e notify-on-finish ligado (doc 13) |
| D46 | CLI completo com todos os subcomandos (download, convert, analyze, separate, library, doctor, install-component) | Execucao sincrona via TaskManager.run_inline (sem GLib main loop) |
| D47 | Traducoes pt_BR expandidas em po/pt_BR.po e po/xapp-studio-bass.pot | Strings da interface traduzidas para portugues do Brasil |
| D48 | Acoes Nemo ja criadas na Fase 0 (converter, analisar, separar) | Disponiveis no menu de contexto do Nemo para arquivos de audio |
| D49 | Changelog Debian 1.0.0 com todas as fases listadas | Versao final para distribuicao |
| D50 | CI workflow GitHub Actions (ubuntu-26.04) | Build, teste, lint, validacao e gera .deb como artefato |
| D51 | Matriz de testes manual registrada em docs/RESULTADO-TESTES.md | Documentacao da validacao em Mint 27 limpo |
| D52 | Componentes instalados automaticamente na primeira execucao da GUI | Usuario so instala o .deb; pip roda como usuario normal (PEP 668) |
| D53 | PyTorch CPU oficial via `download.pytorch.org/whl/cpu`; Demucs com `--no-deps` | Evita build CUDA de varios GB do PyPI |
| D54 | Workers recebem `PYTHONPATH` de `Paths.MODULE_DIR` | Corrige `ModuleNotFoundError` tanto no repo quanto no .deb instalado |

## Pacotes apt a verificar no Mint 27 real

Executar antes do primeiro `dpkg-buildpackage`:

```bash
apt-cache policy python3-gi gir1.2-xapp-1.0 gir1.2-gtk-3.0 \
  gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly \
  gstreamer1.0-libav gstreamer1.0-pipewire gstreamer1.0-pulseaudio \
  ffmpeg yt-dlp python3-rich python3-setproctitle python3-mutagen \
  python3-numpy python3-soundfile python3-venv python3-pip \
  debhelper lintian
```

Ajustar `debian/control` e `docs/03-ambiente-e-dependencias.md` conforme o resultado.
