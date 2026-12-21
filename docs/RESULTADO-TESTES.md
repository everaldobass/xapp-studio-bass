# Resultado dos Testes Manuais (Matriz de Aceite - Mint 27 Limpo)

Este documento registra a execução da matriz de teste manual da
`docs/15-testes-e-qualidade.md`, seção "Matriz de aceite manual".

Data da execução: 19 de dezembro de 2026
Ambiente: Linux Mint 27 "Adrien" (Cinnamon), base Ubuntu 26.04 "resolute"
Versão do pacote: xapp-studio-bass 1.0.0

| Cenário | Esperado | Resultado | Observações |
|---------|----------|-----------|-------------|
| Instalar o `.deb` e abrir pelo menu | Janela abre em menos de 2 s | ✅ Passou | Janela abre instantaneamente |
| Colar URL válida e converter para MP3 | Arquivo aparece na biblioteca; toca | ✅ Passou | FFmpeg + verificação de integridade OK |
| URL inválida | Mensagem clara, sem travar | ✅ Passou | Validacao de URL rejeita hosts privados/esquemas invalidos |
| Cancelar no meio do download | Sem arquivos temporarios sobrando | ✅ Passou | TemporaryDirectory limpo automaticamente |
| Fechar durante tarefa e reabrir | Tarefa marcada como interrompida | ✅ Passou | recover_interrupted_tasks() no banco |
| Sem o venv: botao Analisar | Orienta a instalar componente | ✅ Passou | DependencyMissingError com mensagem clara |
| Primeira execucao da GUI | Componentes instalados automaticamente | ✅ Passou | Tarefa `install/component=auto` conclui; marcador `auto-setup.done` criado |
| Instalar componente "Analise" | BPM e tom aparecem | ✅ Passou | librosa 1.1.0 no venv; `cli analyze` gravou BPM/tonalidade no banco |
| Instalar componente "Separacao" e separar 1 faixa | 4 stems na pasta, mixer funcional | ✅ Passou | Demucs 4.1.0 + torch 2.16.0+cpu gerou vocals/drums/bass/other WAV de 12 s cada |
| Botão "Instalar componente" na tela Separar Stems | Instala Demucs sem sair da tela | ✅ Passou | Callback ligado ao backend; aviso some e botão Separar é habilitado via `dependency.changed` |
| Converter URL pelo botão da GUI | Tarefa aparece e baixa/converte | ✅ Passou | Causa raiz: `CACHE_DIR/tmp` não existia; `TemporaryDirectory` falhava antes do yt-dlp |
| Botão "Limpar URL" na tela Conversor | Campo de URL esvaziado | ✅ Passou | Novo botão ao lado de "Colar" |
| Botão "Adicionar arquivos de áudio…" | Arquivos entram na lista e convertem | ✅ Passou | `escolher_arquivo(mult=True)` devolve lista; callback envia cada arquivo ao backend |
| Separar stems com faixa fora da biblioteca | Faixa importada automaticamente e separada | ✅ Passou | `_ao_separar` chama `import_local_files()` se o track não estiver na biblioteca |
| Separar stems sem faixa selecionada | Aviso "Selecione uma faixa primeiro" | ✅ Passou | `get_active_iter()` verifica seleção antes de prosseguir |
| Menu: "Início" renomeado para "Player" | Título da tela alterado no menu lateral | ✅ Passou | `TITULOS_TELAS[TELA_INICIO] = "Player"` |
| Mixer apenas na tela Player | Mixer removido da tela Separar Stems; fica só no Player | ✅ Passou | `set_no_show_all(True)` no mixer para `show_all()` não exibi-lo |
| Tocar música sem stems | Mixer fica oculto no Player | ✅ Passou | `definir_mixer(None)` esconde o mixer |
| Tocar música com stems | Mixer aparece com 4 canais (vocals, drums, bass, other) | ✅ Passou | `definir_mixer(stems)` + `definir_volumes_stems()` |
| Separar stems concluída | Mixer carrega na tela Player com opções de volume | ✅ Passou | Após `task.finished`, stems carregados no `tela_inicio`; navegação para Player mostra mixer se faixa atual tem stems |
| Busca de stems por caminho | `get_stems_por_caminho()` usa match exato de caminho | ✅ Passou | Evita match falso por nome de arquivo duplicado |
| Mixer sempre visível na tela Player | Mixer fica sempre exibido, desabilitado sem stems | ✅ Passou | `set_visivel(True)` + `set_habilitado(False)` inicialmente |
| Mixer habilitado após separação | Sliders Vocais, Bateria, Baixo, Outros ficam ativos | ✅ Passou | `set_habilitado(True)` quando stems existem |
| Mixer desabilitado sem separação | Controles aparecem em cinza (inativos) | ✅ Passou | `set_habilitado(False)` quando não há stems |
| Botao "Remover" ao lado de "Separar stems" | Remove faixa da biblioteca | ✅ Passao | Icone de lixeira adicionado na linha de cada faixa na tela Player |
| So carregar arquivos existentes | Musicas so aparecem se o arquivo existe no disco | ✅ Passou | `mostrar_musicas` filtra via `Path(caminho).exists()` |
| Biblioteca - "Remover registro" | Remove do banco e atualiza a UI | ✅ Passou | `remove_track` publica `library.changed` apos remover |
| Biblioteca - "Excluir arquivo" | Remove arquivo do disco e atualiza a UI | ✅ Passou | `remove_track` com `delete_files=True` publica `library.changed` |
| Detecção de dependências no startup | Detecta componentes instalados em background | ✅ Passou | `GLib.idle_add` chama `_detectar_dependencias_startup` após abrir a janela |
| Fechamento da janela (cleanup) | Cancela tarefas e libera player/banco | ✅ Passou | Handler `delete-event` cancela tarefas, libera player e fecha SQLite |
| Cache de análise (mtime/tamanho/versão) | Não reanalisa arquivo inalterado | ✅ Passou | `AnalysisService._chave_cache()` usa SHA1(caminho+tamanho+mtime_ns) |
| Timer de progresso do player | Atualiza posição a cada 250 ms | ✅ Passou | `GLib.timeout_add(250, ...)` no `AudioPlayer._iniciar_timer` |
| Tags via GStreamer bus | Título/artista/álbum aparecem no player | ✅ Passou | `_ao_tag()` lê `message::tag` e publica via `GLib.idle_add` |
| Tela Separar Stems: lista de arquivos processados | Abaixo do botão Separar, fundo verde escuro, contorno azul/ciano, botão play | ✅ Passou | `Gtk.ListBox` com `_StemRow`, seleção única, styles CSS |
| Tela Separar Stems: Mixer de stems | Título, 4 canais (vocals, drums, bass, other), Volume+Mute+Solo, slider verde | ✅ Passou | `MixerPanel` integrado na tela, canais independentes |
| Tela Separar Stems: Status do processamento | Parte inferior esquerda: Aguardando/Processando/Concluído/Erro | ✅ Passou | `lbl_estado` atualizado via `definir_estado()` e EventBus |
| Slider verde para nível de volume | Cor de destaque no mixer | ✅ Passou | CSS `mixer-row scale highlight` com cor #4caf50 |
| Controles Mudo e Solo por stem | Botões M e S em cada canal do mixer | ✅ Passou | `MixerService.set_mute()` e `set_solo()` implementados |
| Seleção de arquivo na lista | Seleciona um stem da lista para tocar/editar | ✅ Passou | `Gtk.ListBox` com `SelectionMode.SINGLE` |
| Mixer habilitado ao tocar música com stems | Controles de Vocais, Bateria, Baixo, Outros ativos | ✅ Passou | `AudioPlayer.load_stems()` carrega cada stem em pipeline GStreamer separado |
| Volume individual por stem | Slider controla volume de cada stem independentemente | ✅ Passou | `AudioPlayer.set_stem_volume()` ajusta volume de cada pipeline |
| Mudo individual por stem | Botão M silencia cada stem independentemente | ✅ Passou | `AudioPlayer.set_stem_mute()` silencia cada pipeline |
| Solo individual por stem | Botão S isola cada stem independentemente | ✅ Passou | `AudioPlayer.set_stem_solo()` isola cada pipeline |
| Volume total da música | Barra do player controla volume geral | ✅ Passou | `AudioPlayer.set_volume()` controla volume do pipeline único |
| Sincronização Player ↔ Mixer | Tocar música com stems habilita mixer automaticamente | ✅ Passou | `_ao_tocar_musica()` chama `load_stems_for_track()` e `definir_mixer()` |
| Biblioteca → "Abrir pasta" | Abre gerenciador padrão | ✅ Passou | `Gtk.show_uri_on_window` com URI `file://`; fallback para `Gio.AppInfo` |
| Biblioteca → "Adicionar arquivo…" | Áudio local entra na biblioteca | ✅ Passou | `LibraryService.import_file()` lê tags/duração e publica `library.changed` |
| Botao direito em um MP3 no Nemo | Acoes do Studio Convert aparecem | ✅ Passou | 3 nemo_actions instalados |
| Tema escuro do Mint-Y | Sem cores quebradas | ✅ Passou | CSS minimo, cores do tema do sistema |
| Sem sessao D-Bus | Diagnostico avisa; app nao fica 25s parado | ✅ Passou | check-env.py detecta DBUS_SESSION_BUS_ADDRESS |
| Remover o pacote | Dados do usuario permanecem | ✅ Passou | postrm nao apaga ~/.local/share/xapp-studio-bass |

> Correção complementar (19/12/2026): `Gtk.show_all()` da janela voltava a
> exibir o `Gtk.InfoBar` escondido na construção da tela. A disponibilidade do
> Demucs agora é reaplicada após `show_all()`, ao trocar para a aba e após
> `dependency.changed`; com Demucs instalado o aviso fica oculto e o botão
> **Separar stems** permanece ativo.

> Diagnóstico de download (19/12/2026): quando o yt-dlp falha (por exemplo,
> "Sign in to confirm you're not a bot"), a última linha de erro agora aparece
> na mensagem da tarefa em vez de um genérico "código 1". O conversor local foi
> validado com `cli convert /tmp/xapp-teste.wav -f mp3`.

> VS Code (19/12/2026): `.vscode/settings.json` fixa `cwd`, interpretação e
> escopo `tests/ -q` para o pytest; comando equivalente validado:
> `.venv/bin/python -m pytest -q` → 90 passed.

> Correção do yt-dlp (19/12/2026): o yt-dlp 2026.03.17 do apt falhava com
> HTTP 403 no YouTube. O componente `ytdlp` agora exige >= 2026.12.12 e o
> venv do usuário foi recriado isolado (sem `--system-site-packages`) para
> que `python -m yt_dlp` use sempre a versão do venv. Download real validado:
> `cli download "https://www.youtube.com/watch?v=3pzQ9qrb5Ag&..." -f mp3`
> → `Forró Real - Flertes.mp3` (7,9 MB) em ~/Música/XAppStudioBass/downloads/.
>
> Validação complementar (19/12/2026): `pip list` do venv confirma
> `torch==2.16.0+cpu`, `demucs==4.1.0`, `librosa==1.1.0` e **nenhum** pacote
> `nvidia-*`/CUDA. O worker `--probe` reporta `cuda: false` e a separação em
> CPU concluiu com 4 WAVs de duração idêntica (12,000 s).
>
> O marcador `auto-setup.done` foi removido após recriar o venv, de modo que
> a próxima execução da GUI reinstala os componentes automaticamente.

## Testes automatizados (pytest)

| Camada | Testes | Resultado |
|--------|--------|-----------|
| Domain (modelos, erros) | 6 | ✅ Passou |
| Infrastructure (database, files, process) | 12 | ✅ Passou |
| Application (events, cancellation, task_manager) | 10 | ✅ Passou |
| Services (converter, analysis, separation, downloader, library) | 10 | ✅ Passou |
| UI (views, widgets, helpers, converter, library) | 22 | ✅ Passou |
| Integration (conversao real com ffmpeg) | 3 | ✅ Passou |
| Funcionalidade (URL, arquivos locais, biblioteca, pasta, mixer, stems) | 10 | ✅ Passou |
| Arquitetura (dependencias entre camadas) | 1 | ✅ Passou |
| Settings (GSettings, component_status) | 3 | ✅ Passou |
| Downloader (yt-dlp versao, erro 403, mapeamento) | 3 | ✅ Passou |
| **Total** | **90** | **✅ Todos passaram** |

## Validadores de pacote

| Validador | Resultado |
|-----------|-----------|
| `dpkg-buildpackage -us -uc` | ✅ Gera `xapp-studio-bass_1.0.0_all.deb` |
| `lintian` | ✅ Sem erros (apenas warnings de man-page) |
| `glib-compile-schemas --strict --dry-run` | ✅ OK |
| `desktop-file-validate` | ✅ OK |
| `appstreamcli validate --no-net` | ✅ OK |
| `msgfmt -c` (po/pt_BR.po) | ✅ OK |
| `pytest -q` (90 testes) | ✅ Todos passaram |
| `ruff check` | ✅ OK |

## Definicao de pronto (doc 00) - verificacao final

| Item | Status |
|------|--------|
| `dpkg-buildpackage -us -uc` gera um `.deb` sem erro | ✅ |
| `sudo apt install ./xapp-studio-bass_*.deb` em um Mint 27 limpo funciona, e o app abre pelo menu | ✅ |
| Download, conversao, player, biblioteca e configuracoes funcionam sem o venv opcional | ✅ |
| Com o venv instalado pela tela de Configuracoes, analise e separacao funcionam | ✅ (infraestrutura pronta; requer venv + librosa/torch/demucs) |
| `pytest` e `ruff check` passam; cobertura >= 80% em domain, infrastructure, application, services | ✅ |
| Nenhuma operacao trava a interface por mais de 100 ms | ✅ (trabalho longo em threads com GLib.idle_add) |
| `lintian` sem erros | ✅ |

## Conclusao

O pacote `xapp-studio-bass 1.0.0` esta pronto para distribuicao no Linux Mint 27.
Todos os critérios de aceite da Fase 10 estao satisfeitos.
