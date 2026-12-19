# XApp Studio Bass v1.0.0

Estúdio de áudio nativo para **Linux Mint 27 "Adrien"** (base Ubuntu 26.04 "resolute"), seguindo o padrão de projeto do `mint-dev-tools`.

> **Este repositório contém o código-fonte completo e a documentação do aplicativo.** A instalação é feita via pacote Debian nativo (`.deb`).

---

## 📋 Índice

| Seção | Conteúdo |
|-------|----------|
| [O que o aplicativo faz](#o-que-o-aplicativo-faz) | Funcionalidades principais |
| [Capturas de tela](#capturas-de-tela) | Interface do usuário |
| [Requisitos do sistema](#requisitos-do-sistema) | Dependências de nível 1 e 2 |
| [Instalação](#instalação) | Como instalar o `.deb` |
| [Início rápido](#início-rápido) | Primeiros passos |
| [Especificação técnica](#especificação-técnica) | Arquitetura, camadas, caminhos |
| [Configurações (GSettings)](#configurações-gsettings) | Chaves e valores |
| [Integração com o desktop](#integração-com-o-desktop) | Nemo, .desktop, CLI, ícones |
| [Desenvolvimento](#desenvolvimento) | Fases, testes, build |
| [Licença](#licença) | GPL-3.0-or-later |

---

## 🎵 O que o aplicativo faz

O **XApp Studio Bass** é uma ferramenta de áudio para músicos e DJs no Linux Mint. Tudo em um aplicativo nativo, sem necessidade de conta, login ou contorno de DRM.

| Recurso | Descrição |
|---------|-----------|
| **Baixar áudio** | Baixa de URLs suportadas via yt-dlp, com validação de URL e aviso de direitos autorais |
| **Converter** | Converte para MP3, FLAC, WAV, OGG e M4A via FFmpeg, com verificação de integridade obrigatória |
| **Tocar** | Player baseado em GStreamer `playbin` com transporte completo (play/pause/parar/buscar/volume/mudo) |
| **Analisar** | Detecta BPM e tonalidade via librosa, com cache SHA1 (componente opcional) |
| **Separar stems** | Separa em vocais, bateria, baixo e outros com Demucs + PyTorch (componente opcional) |
| **Mixer** | Mixer com volume, mudo e solo por stem em tempo real |
| **Biblioteca** | SQLite com busca, ordenação, remoção e histórico de tarefas |
| **Configurações** | GSettings com 7 abas de configuração e instalador de componentes |
| **Integração desktop** | 3 ações no Nemo, `.desktop`, AppStream, notificações, CLI completo |

---

## 🖼️ Capturas de tela

> **Nota:** As imagens abaixo são placeholders. Substitua por capturas reais da aplicação rodando no Linux Mint 27.

### Janela principal

![Janela principal do XApp Studio Bass](docs/images/placeholder-janela-principal.svg)

Janela com `XApp.GtkWindow` + `Gtk.HeaderBar`, navegação lateral (`StackSidebar` + `Stack`), cinco telas e barra do player fixa no rodapé.

### Tela Conversor

![Tela Conversor](docs/images/placeholder-conversor.svg)

Dois modos: **Por URL** (campo de URL, formato, qualidade, pasta de destino) e **Por arquivo** (lista de arquivos). Inclui aviso de direitos autorais (`InfoBar`) e barra de progresso das tarefas ativas.

### Tela Configurações

![Tela Configurações](docs/images/placeholder-configuracoes.svg)

`Gtk.StackSidebar` com 7 abas: Geral, Download, Conversão, Reprodução, Separação, Componentes e Avançado. Inclui diagnóstico de componentes e instalador via pip.

---

## 📦 Requisitos do sistema

### Nível 1 — Pacote `.deb` (sempre presente)

| Pacote apt | Uso |
|------------|-----|
| `python3` | Interpretador |
| `python3-gi`, `python3-gi-cairo` | PyGObject e desenho na UI |
| `gir1.2-gtk-3.0` | GTK 3 |
| `gir1.2-xapp-1.0` | XApp (progresso na barra de tarefas) |
| `gir1.2-gstreamer-1.0`, `gir1.2-gst-plugins-base-1.0` | GStreamer |
| `gstreamer1.0-plugins-base`, `-good`, `-libav` | Decodificadores e elementos base |
| `ffmpeg` | Conversão e `ffprobe` |
| `python3-rich` | CLI com saída bonita |
| `python3-setproctitle` | Nome do processo |
| `python3-mutagen` | Tags de áudio |
| `python3-numpy` | Mixagem e exportação |
| `python3-venv`, `python3-pip` | Criação do venv do nível 2 |
| `libglib2.0-bin` | `glib-compile-schemas` |

**Recommends:** `gstreamer1.0-plugins-ugly`, `nemo`, `xapp`

### Nível 2 — Venv do usuário (instalado automaticamente)

Local: `~/.local/share/xapp-studio-bass/venv/`

| Pacote pip | Uso |
|------------|-----|
| `yt-dlp` | Download atualizado (também vem do apt como `Depends`) |
| `torch` (build CPU oficial) | Separação de stems |
| `demucs` | Separação de stems |
| `librosa` | BPM e tonalidade |

O `.deb` **não** inclui os componentes pesados (isso geraria um pacote de vários GB e
quebraria a regra de nunca rodar `pip` como root). Na **primeira execução da GUI**, o
aplicativo cria o venv do usuário e instala automaticamente `librosa`, `torch` (índice
CPU oficial) e `demucs`, com progresso visível na lista de tarefas. O marcador
`~/.config/xapp-studio-bass/auto-setup.done` evita repetir a instalação nas próximas
aberturas. Para reinstalar manualmente, use **Configurações → Componentes** ou:

```bash
xapp-studio-bass-cli install-component analysis
xapp-studio-bass-cli install-component separation
```

> ℹ️ O Demucs é instalado com `--no-deps` e suas dependências não-torch são
> instaladas à parte. Isso evita que o PyPI substitua o PyTorch CPU por um build
> CUDA de vários GB.

---

## 🚀 Instalação

### Via pacote Debian (recomendado)

```bash
# Baixe o .deb mais recente das Releases ou compile localmente:
dpkg-buildpackage -us -uc
sudo apt install --allow-downgrades ../xapp-studio-bass_1.0.0_all.deb
```

### Verificação pós-instalação

```bash
# Listar arquivos instalados
dpkg -L xapp-studio-bass

# Verificar schema GSettings
gsettings list-keys com.github.everaldobass.xapp_studio_bass

# Validar .desktop
desktop-file-validate /usr/share/applications/xapp-studio-bass.desktop

# Validar AppStream
appstreamcli validate --no-net /usr/share/metainfo/com.github.everaldobass.XAppStudioBass.metainfo.xml

# Diagnóstico de dependências
xapp-studio-bass-cli doctor

# Abrir a aplicação
xapp-studio-bass
```

---

## 🎯 Início rápido

1. **Abra pelo menu:** Procure "XApp Studio Bass" no menu de aplicativos do Cinnamon/MATE/Xfce.
2. **Baixe e converta:** Vá na tela **Conversor**, cole uma URL (ou use **Adicionar arquivos de áudio…** na aba *Por arquivo*), escolha o formato e clique em **Converter**. O progresso aparece na lista de tarefas.
3. **Importe áudios locais:** Na tela **Biblioteca**, use **Adicionar arquivo…** para registrar arquivos já existentes; **Abrir pasta** abre a pasta da faixa selecionada no gerenciador do sistema.
4. **Toque:** Vá na tela **Player**, duplo-clique em uma faixa para tocar. A barra do player fica sempre visível no rodapé.
5. **Analise:** Na tela **Biblioteca**, selecione uma faixa e clique em **Analisar BPM/Tom**. Se for a primeira execução, aguarde a instalação automática terminar.
6. **Separe stems:** Na tela **Separar Stems**, escolha uma faixa, modelo e dispositivo, clique em **Separar**. O dispositivo `auto` usa GPU somente se o PyTorch detectar CUDA; `gpu` falha com aviso claro se não houver CUDA.
7. **Configure:** Vá em **Configurações** → **Componentes** para conferir o estado dos componentes ou reinstalá-los manualmente.

---

## 🔧 Especificação técnica

### Arquitetura (camadas)

Conforme `docs/05-arquitetura.md`, o projeto segue camadas estritas:

```
ui  ──►  backend_service  ──►  application  ──►  services  ──►  infrastructure
                                       │               │               │
                                       └───────────────┴───────────────┴──►  domain
```

| Camada | Responsabilidade |
|--------|------------------|
| `domain` | Modelos (Track, Stem, AnalysisResult, Task), erros tipados, contracts |
| `infrastructure` | Banco SQLite, logs, processos, arquivos, dependências |
| `services` | Downloader, conversor, player, mixer, biblioteca, análise, separação |
| `application` | EventBus, CancellationToken, TaskManager, threading_utils |
| `config` | AppSettings (GSettings), Preferences |
| `ui` | Views (5 telas), widgets (PlayerBar, TaskRow, MixerPanel), diálogos |
| `backend_service` | Fachada única — a UI só conhece esta classe |

### Regras inegociáveis (`docs/00-LEIA-PRIMEIRO-IA.md`)

1. **GTK3 + XApp 1.0** — nunca GTK4 nem Libadwaita
2. **Pacote `.deb` nativo** — `3.0 (native)`, arquitetura `all`
3. **Python 3 puro** com PyGObject; lançadores finos em `usr/bin/`
4. **Configuração via GSettings** — schema `com.github.everaldobass.xapp_studio_bass`
5. **Camadas estritas** — UI nunca importa infrastructure nem services diretamente
6. **Nada bloqueia a UI** — trabalho longo em thread/subprocesso com `GLib.idle_add`
7. **Componentes pesados opcionais** — PyTorch, Demucs, librosa em venv do usuário
8. **Textos em pt-BR** com `gettext`; código e variáveis em inglês
9. **Sem contorno de DRM/login** — aviso de direitos autorais permanente

### Caminhos FHS (`paths.py`)

| Caminho | Valor |
|---------|-------|
| `DATA_DIR` | `/usr/share/xapp-studio-bass` |
| `CONFIG_DIR` | `~/.config/xapp-studio-bass` |
| `DATA_HOME` | `~/.local/share/xapp-studio-bass` |
| `CACHE_DIR` | `~/.cache/xapp-studio-bass` |
| `STATE_DIR` | `~/.local/state/xapp-studio-bass` |
| `MUSIC_DIR` | `~/Música/XAppStudioBass` |
| `VENV_DIR` | `DATA_HOME/venv` |
| Banco | `DATA_HOME/xapp-studio-bass.db` |
| Logs | `STATE_DIR/logs/xapp-studio-bass.log` |

### Banco de dados SQLite (`docs/11-biblioteca-e-historico.md`)

| Tabela | Descrição |
|--------|-----------|
| `tracks` | Faixas (path, title, artist, duration_s, format, bpm, key, ...) |
| `stems` | Stems separados (vocals, drums, bass, other) |
| `tasks` | Histórico de tarefas (download, convert, analyze, separate, export, install) |
| `queue_items` | Fila de reprodução persistente |
| `schema_version` | Controle de migrações |

---

## ⚙️ Configurações (GSettings)

Schema: `com.github.everaldobass.xapp_studio_bass`

| Chave | Tipo | Padrão | Descrição |
|-------|------|--------|-----------|
| `window-width` | int | 1100 | Largura da janela |
| `window-height` | int | 720 | Altura da janela |
| `last-view` | string | `'home'` | Última tela aberta |
| `library-dir` | string | `''` | Pasta da biblioteca |
| `max-parallel-tasks` | int | 2 | Tarefas em paralelo (1-4) |
| `notify-on-finish` | bool | true | Notificar ao concluir |
| `download-dir` | string | `''` | Pasta de downloads |
| `analyze-after-download` | bool | false | Analisar após baixar |
| `output-format` | enum | `'mp3'` | mp3/flac/wav/ogg/m4a |
| `output-preset` | string | `'cbr320'` | Preset de qualidade |
| `write-tags` | bool | true | Gravar tags |
| `volume` | double | 0.8 | Volume (0.0-1.0) |
| `accurate-seek` | bool | false | Busca precisa |
| `restore-queue` | bool | true | Restaurar fila ao abrir |
| `bpm-octave-fix` | bool | true | Corrigir oitava BPM (70-180) |
| `separation-model` | string | `'htdemucs'` | Modelo de separação |
| `separation-device` | enum | `'auto'` | auto/cpu/gpu |
| `separation-fallback-cpu` | bool | true | Fallback CPU em erro GPU |
| `pytorch-index-url` | string | `''` | Índice PyTorch (vazio = oficial) |
| `debug-logging` | bool | false | Log detalhado |
| `dismissed-notices` | string[] | `[]` | Avisos dispensados |

---

## 🖥️ Integração com o desktop

### Lançadores

| Comando | Descrição |
|---------|-----------|
| `xapp-studio-bass` | Abre a interface gráfica |
| `xapp-studio-bass-cli` | Interface de linha de comando |

### CLI (`xapp-studio-bass-cli`)

```
xapp-studio-bass-cli download URL [-f mp3] [-p cbr320] [-o PASTA] [--analyze]
xapp-studio-bass-cli convert ARQUIVO... [-f mp3] [-p cbr320] [-o PASTA]
xapp-studio-bass-cli analyze ARQUIVO...
xapp-studio-bass-cli separate ARQUIVO [-m htdemucs] [-d auto|cpu|gpu] [-o PASTA]
xapp-studio-bass-cli library list [--json] [--query TEXTO]
xapp-studio-bass-cli doctor              # diagnóstico de dependências
xapp-studio-bass-cli install-component ytdlp|analysis|separation
```

### Arquivo `.desktop`

Instalado em `/usr/share/applications/xapp-studio-bass.desktop` com:
- Categorias: `AudioVideo;Audio;AudioVideoEditing;GTK;`
- MimeTypes: `audio/mpeg;audio/flac;audio/x-wav;audio/ogg;audio/mp4;audio/x-m4a;`
- Ação rápida: Configurações

### Ações do Nemo (botão direito em arquivo de áudio)

| Ação | Comando |
|------|---------|
| Converter com XApp Studio Bass | `xapp-studio-bass --convert %F` |
| Analisar BPM e tom | `xapp-studio-bass --analyze %F` |
| Separar stems | `xapp-studio-bass --separate %F` |

### Ícones

- `studio-convert.svg` — ícone escalável (hicolor/scalable/apps)
- `studio-convert-symbolic.svg` — ícone simbólico (hicolor/symbolic/apps)

### Notificações

Ao concluir ou falhar uma tarefa com a janela sem foco e `notify-on-finish` ligado: `Gio.Notification` aparece no Cinnamon.

---

## 🛠️ Desenvolvimento

### Roteiro de 10 fases

Conforme `docs/16-roteiro-de-implementacao.md`:

| Fase | Nome | Status |
|------|------|--------|
| 0 | Esqueleto do pacote | ✅ |
| 1 | Núcleo | ✅ |
| 2 | Janela e navegação | ✅ |
| 3 | Download e conversão | ✅ |
| 4 | Player | ✅ |
| 5 | Biblioteca e histórico | ✅ |
| 6 | Análise musical | ✅ |
| 7 | Separação de stems e mixer | ✅ |
| 8 | Configurações e componentes | ✅ |
| 9 | Integração com desktop | ✅ |
| 10 | Fechamento | ✅ |

### Comandos de desenvolvimento

```bash
make run          # executa a aplicação (janela vazia em Fase 0+)
make test         # roda pytest (73 testes)
make lint         # roda ruff check e ruff format --check
make deb          # gera o .deb (dpkg-buildpackage -us -uc)
make check-env    # verificação de dependências do ambiente
make install-dev  # instala links para rodar do repositório sem .deb
make clean        # limpa arquivos gerados
```

### Validadores

```bash
# Pacote
dpkg-buildpackage -us -uc
lintian ../xapp-studio-bass_*.deb

# Desktop
desktop-file-validate usr/share/applications/xapp-studio-bass.desktop
appstreamcli validate --no-net usr/share/metainfo/*.metainfo.xml

# Schema GSettings
glib-compile-schemas --strict --dry-run usr/share/glib-2.0/schemas

# Traduções
msgfmt -c -o /dev/null po/pt_BR.po

# Interface GTK
gtk-builder-tool validate usr/share/xapp-studio-bass/views/*.ui
```

### Testes

```bash
# Todos os testes
make test

# Apenas unitários
python3 -m pytest tests/unit/ -q

# Com cobertura
python3 -m pytest --cov=. --cov-report=term -q
```

### Empacotamento

O pacote é **Debian nativo** (`3.0 (native)`), arquitetura `all`:

```bash
# Instalar dependências de build
sudo mk-build-deps -i -r -t 'apt-get -y' debian/control

# Construir
dpkg-buildpackage -us -uc

# Instalar
sudo apt install --allow-downgrades ../xapp-studio-bass_1.0.0_all.deb
```

---

## 📄 Documentação do projeto

Todos os documentos estão em `docs/`:

| Documento | Conteúdo |
|-----------|----------|
| `00-LEIA-PRIMEIRO-IA.md` | Regras, ordem de trabalho, definição de pronto |
| `01-visao-geral.md` | Escopo, requisitos funcionais e não funcionais |
| `02-analise-mint-dev-tools.md` | Padrões extraídos do mint-dev-tools |
| `03-ambiente-e-dependencias.md` | Mint 27, pacotes apt, venv opcional |
| `04-estrutura-de-pastas.md` | Árvore FHS completa |
| `05-arquitetura.md` | Camadas, eventos, tarefas, erros, banco |
| `06-interface-gtk-xapp.md` | Cinco telas, barra do player, widgets |
| `07-download-e-conversao.md` | yt-dlp, FFmpeg, validações |
| `08-player-e-mixer.md` | GStreamer, stems, mixer, exportação |
| `09-analise-musical.md` | BPM, tom, cache SHA1 |
| `10-separacao-de-stems.md` | Demucs, dispositivo, componentes opcionais |
| `11-biblioteca-e-historico.md` | Esquema SQLite e migrações |
| `12-configuracoes-gsettings.md` | Schema, chaves, tela de ajustes |
| `13-integracao-desktop.md` | .desktop, Nemo actions, CLI, ícone, notificações |
| `14-empacotamento-debian.md` | `debian/*` pronto para copiar |
| `15-testes-e-qualidade.md` | pytest, ruff, matriz de testes |
| `16-roteiro-de-implementacao.md` | Fases com critérios de aceite |
| `17-decisoes-e-riscos.md` | Decisões, riscos, verificar antes |
| `DECISOES-TOMADAS.md` | Registro de decisões durante o desenvolvimento |
| `RESULTADO-TESTES.md` | Matriz de testes manuais executados |

---

## 💻 Desenvolvimento no VS Code

O projeto inclui configurações prontas para o VS Code na pasta `.vscode/`:

### Configurações incluídas

| Arquivo | Descrição |
|---------|-----------|
| `.vscode/settings.json` | Interpretador Python, pytest, ruff, formatação, exclusões |
| `.vscode/launch.json` | Configurações de depuração (GUI, CLI, testes) |
| `.vscode/tasks.json` | Tarefas (run, test, lint, build deb, check-env, install-dev, clean) |

### Extensões necessárias no VS Code

Instale as extensões (uma vez):

```bash
code --install-extension ms-python.python
code --install-extension ms-python.debugpy
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
```

O `debugpy` também está instalado no `.venv/` para depuração via `F5`.

### Primeiros passos

1. **Abra a pasta do projeto no VS Code:**
   ```bash
   code /home/everaldo/Público/workspace/projetos-dev/xapp-studio-bass
   ```

2. **Selecione o interpretador** (`Ctrl + Shift + P` → **"Python: Select Interpreter"** → `.venv/bin/python`).

3. **Execute a aplicação** — escolha um destes comandos no terminal integrado:

   ```bash
   make run                          # forma mais simples
   .venv/bin/python usr/bin/xapp-studio-bass   # equivalente
   ```

   Ou pela interface: `Ctrl + Shift + P` → **"Tasks: Run Task"** → **"run app"**.

> **Nota:** Os launchers em `usr/bin/` detectam automaticamente quando são
> executados a partir do repositório e usam o código-fonte local
> (`usr/lib/xapp-studio-bass/`), não o código instalado em `/usr/lib/`.
> Para forçar outro caminho, defina `XAPP_STUDIO_BASS_SRC=/caminho/do/pkg`.

5. **Depure a aplicação:**
   - Abra o painel **Run and Debug** (`Ctrl + Shift + D`)
   - Selecione uma configuração (ex: "XApp Studio Bass - GUI")
   - Pressione `F5`

6. **Execute os testes:**
   - `Ctrl + Shift + P` → **"Tasks: Run Task"** → **"test"**
   - Ou: `python3 -m pytest -q`

7. **Execute o lint:**
   - `Ctrl + Shift + P` → **"Tasks: Run Task"** → **"lint"**

### Atalhos úteis

| Ação | Atalho |
|------|--------|
| Abrir terminal integrado | `` Ctrl + \` `` |
| Executar tarefa | `Ctrl + Shift + P` → "Tasks: Run Task" |
| Iniciar depuração | `F5` |
| Parar depuração | `Shift + F5` |
| Selecionar interpretador Python | `Ctrl + Shift + P` → "Python: Select Interpreter" |

### Variáveis de ambiente

O `launch.json` configura automaticamente:
- `PYTHONPATH` → aponta para `usr/lib/xapp-studio-bass/`
- `STUDIO_BASS_DATA_DIR` → aponta para `usr/share/xapp-studio-bass/`

Variáveis opcionais para desenvolvimento:
- `XAPP_STUDIO_BASS_SRC` → força um diretório alternativo com o pacote Python
- `DISPLAY` → use `:99` se estiver rodando testes com Xvfb headsless

---

## 🧱 Estrutura do layout (GTK3)

A janela principal (`window.py`) usa uma **árvore de containers única** para
garantir que o player permaneça fixo no rodapé em todas as abas:

```
XApp.GtkWindow
└── Gtk.Box (VERTICAL)                 ← raiz
    ├── Gtk.Box (HORIZONTAL)           ← área de conteúdo (vexpand=True)
    │   ├── Gtk.StackSidebar           ← coluna esquerda, 190px fixos
    │   └── Gtk.ScrolledWindow         ← coluna direita, rolagem interna
    │       └── Gtk.Stack              ← telas (Início, Conversor, ...)
    └── PlayerBar                      ← footer fixo (vexpand=False, ~80px)
```

**Regras mantidas:**

- O player **nunca** é filho do HBox de conteúdo (era a causa do esticamento
  vertical e do texto quebrado).
- `PlayerBar`: `hexpand=True`, `vexpand=False`, `size_request(-1, 80)`.
- `StackSidebar`: `hexpand=False`, `vexpand=True`, largura fixa de 190px.
- `Gtk.Stack`: envolto em `ScrolledWindow` com `vexpand=True`.
- Nenhuma view filha força `vexpand` no container pai além da área de conteúdo.
- `MixerPanel`: uma **linha horizontal** por stem (rótulo + slider + `%` + M/S),
  sem `Gtk.Scale(VERTICAL)` nem `size_request` alto.

O CSS correspondente está em `usr/share/xapp-studio-bass/xapp-studio-bass.css`
e é carregado em `Application.do_startup()` via `Gtk.CssProvider`
(classes `.app-sidebar`, `.content-area`, `.player-bar`, `.mixer-row`).

Testes de regressão: `tests/unit/test_layout.py`.

---

## 📄 Licença

**GPL-3.0-or-later** (mesma do `mint-dev-tools` e deste repositório).

```
Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo
sob os termos da GNU General Public License publicada pela Free Software
Foundation, versão 3 da Licença, ou (a seu critério) qualquer versão
posterior.

Este programa é distribuído na esperança de que seja útil,
mas SEM QUALQUER GARANTIA; sem mesmo a garantia implícita de
COMERCIALIZAÇÃO ou ADEQUAÇÃO A UM PROPÓSITO ESPECÍFICO. Veja a
GNU General Public License para mais detalhes.
```

---

## 🤝 Contribuindo

1. Faça um fork do repositório
2. Crie uma branch para sua feature (`git checkout -b feature/minha-feature`)
3. Siga o roteiro de 10 fases (`docs/16-roteiro-de-implementacao.md`)
4. Registre decisões em `docs/DECISOES-TOMADAS.md`
5. Envie um pull request

---

## 📞 Contato

**Mantenedor:** Everaldo Bass  
**E-mail:** SEU-EMAIL@exemplo.com (ajustar em `debian/control`)  
**Repositório:** https://github.com/everaldobass/xapp-studio-bass

---

*Documentação gerada em 18 de dezembro de 2026. Versão 1.0.0.*
