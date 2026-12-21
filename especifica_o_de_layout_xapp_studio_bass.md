# Especificação de Layout e UI: XApp Studio Bass

Este documento descreve a arquitetura visual, paleta de cores, estrutura de componentes e regras de comportamento da interface **XApp Studio Bass** (tela "Separar Stems"), servindo como prompt direto para implementação (GTK / Qt / Electron / Web).

## 1. Visão Geral do Estilo e Paleta de Cores

A interface utiliza um **tema escuro (Dark Mode)** integrado ao **padrão nativo do GTK**, com bordas arredondadas discretas nos containers, **sem bordas azuis de foco**, e **verde vibrante** apenas como cor de destaque (accent color) para estados ativos e selecionados.

### Paleta de Cores (Sugestão Hexadecimal)

* **Fundo Principal / Janela / Sidebar:** `#2B2B2D` (Cinza muito escuro)
* **Header Superior & Barra de Player Inferior:** `#232325` (Cinza quase preto)
* **Fundo dos Cards (Playlist e Mixer):** `#4D4D4F` (Cinza médio) ou cor padrão de superfície do tema GTK escuro
* **Fundo Interno do Mixer:** `#333335` (Cinza escuro)
* **Cor de Destaque Principal (Item Selecionado / Sidebar Ativa / Sliders / Play):** `#35A849` (Verde vibrante)
* **Hover / Botão Play Inferior:** `#6BB746` (Verde claro)
* **Texto Principal:** `#FFFFFF` (Branco)
* **Texto Secundário / Subtítulos:** `#B0B0B3` (Cinza claro)
* **Ícone Favorito (Coração):** `#E53935` (Vermelho)

## 2. Estrutura Macro do Layout (Grid / Flex)

A janela é dividida em **4 áreas principais**:

1. **Header Bar (Topo):** Altura fixa (`~40px` - `48px`), ocupando 100% da largura.
2. **Sidebar (Esquerda):** Largura fixa (`~180px` - `200px`), posicionada entre o Header e o Player Bar.
3. **Área de Conteúdo Principal (Centro/Direita):** Ocupa o espaço restante (`flex: 1`), dividida verticalmente em **PlayList** e **Arquivos Processados (Mixer de Stems)**.
4. **Player Bar (Rodapé):** Altura fixa (`~56px` - `64px`), ocupando 100% da largura na parte inferior.

## 3. Detalhamento dos Componentes

### 3.1. Header Bar (Barra Superior)

* **Esquerda:** Campo de busca (`input` com ícone de lupa e placeholder `"Buscar..."`). Fundo `#38383A`, bordas levemente arredondadas.
* **Centro:** Título e subtítulo empilhados e centralizados:
  * Título: `"XApp Studio Bass"` (Bold, branco).
  * Subtítulo: `"Separar Stems"` (Menor, cinza claro).
* **Direita:** Controles da janela e menu:
  * Botão de Menu Hambúrguer (`≡`).
  * Botões padrão de janela: Minimizar (`_`), Maximizar (`□`) e Fechar (`×`).

### 3.2. Sidebar (Menu Lateral Esquerdo)

Lista vertical de navegação com itens de altura uniforme e texto alinhado à esquerda:

1. **Separar Stems** *(Estado Ativo)*: Fundo sólido verde (`#35A849`), texto branco.
2. **Conversor**: Fundo transparente, texto cinza claro/branco, borda inferior sutil.
3. **Biblioteca**: Fundo transparente, texto cinza claro/branco, borda inferior sutil.
4. **Configurações**: Fundo transparente, texto cinza claro/branco.

### 3.3. Área de Conteúdo Principal (View: "Separar Stems")

Fundo cinza escuro (`#2B2B2D`) com padding interno e espaçamento entre os dois blocos principais.

#### A. Seção "PlayList" (Superior)

* **Título:** `"PlayList"` em branco, tamanho médio/grande, alinhado à esquerda fora do card.
* **Container da Lista:**
  * **Altura:** `500px` (`height: 500px`), com rolagem vertical (`overflow-y: auto`) caso os itens ultrapassem essa altura.
  * **Visual:** Padrão do tema GTK (bordas arredondadas sutis, **sem borda azul**).
* **Regra de Botões:** **NÃO** deve existir um botão avulso/global `"Separar stems"` fora ou abaixo da lista, pois a ação de separar stems já fica dentro de cada faixa da música.
* **Itens da Playlist (Faixas de Música):**
  * **Dimensões e Alinhamento:** Altura/largura da faixa definida com `60px` de altura (`height: 60px`), e título da música alinhado à esquerda e centralizado verticalmente (`align-items: center; justify-content: space-between;`).
  * **Estado Padrão (Não selecionada):** Usa a **cor padrão do sistema (GTK)** no fundo da faixa, com texto claro.
  * **Estado Selecionado (Ativa):** Apenas quando a música estiver selecionada, o fundo da faixa muda para **verde (`#35A849`)**.
  * **Esquerda:** Nome da faixa (ex.: `"Ministério Apascentar Music - Ministério Apascentar Music - Te Louvarei ( Legado Ao Vivo )"`). Texto branco, truncado com reticências se necessário.
  * **Direita (3 botões quadrados discretos):**
    1. Botão **Play** (ícone `▶`).
    2. Botão **Nota Musical / Separar Stems** (ícone `♫`).
    3. Botão **Remover / Fechar** (ícone `⊗`).

#### B. Seção "Arquivos Processados" / Mixer de Stems (Inferior)

* **Container Externo:** Card com estilo padrão GTK (fundo cinza médio `#4D4D4F`, bordas arredondadas discretas, **sem borda azul**).
* **Cabeçalho do Card:**
  * **Esquerda:** Título `"Arquivos Processados:"` (Branco).
  * **Direita:** Status do processamento (ex.: `"Música: Eli Soares - Aos Pés da Cruz - Separação concluída."`). Texto menor, branco/cinza claro.
* **Container Interno (Mixer de Stems):**
  * Caixa interna com fundo `#333335` e **borda padrão do GTK** (**sem borda azul ciano**).
  * **Título interno:** `"Mixer de stems"` (pequeno, cinza claro/branco).
  * **4 Faixas de Áudio (Canais/Stems)** empilhadas verticalmente:
    1. `Vocais` (ex.: `5%`)
    2. `Bateria` (ex.: `5%`)
    3. `Baixo` (ex.: `100%`)
    4. `Outros` (ex.: `5%`)
  * **Estrutura de cada faixa do Mixer (Grid/Flex horizontal):**
    * **Label:** Nome do instrumento (largura fixa à esquerda, ex.: `80px`).
    * **Slider (Controle de Volume):** Barra horizontal ocupando a maior parte do espaço (`flex: 1`). Trilho escuro, preenchimento verde (`#35A849`) proporcional ao valor, e botão deslizante (thumb) circular cinza escuro.
    * **Indicador de Valor:** Texto alinhado à direita (ex.: `5%`, `100%`, largura fixa `~45px`).
    * **Botão `M` (Mute):** Botão quadrado cinza escuro com borda sutil.
    * **Botão `S` (Solo):** Botão quadrado cinza escuro com borda sutil.

### 3.4. Player Bar (Rodapé / Controles de Reprodução)

Barra fixa inferior com fundo `#232325` e elementos alinhados horizontalmente:

1. **Controles de Transporte (Esquerda):**
   * Botão **Anterior** (`|◀`) — quadrado cinza escuro.
   * Botão **Play/Pause** (`▶` / `||`) — quadrado maior/destacado com fundo verde (`#6BB746`).
   * Botão **Próxima** (`▶|`) — quadrado cinza escuro.
2. **Informações da Faixa Atual:**
   * Nome da música truncado com reticências (ex.: `"Eli Soares - Eli Soares - Aos Pés da Cruz (..."`).
3. **Barra de Progresso (Centro-Direita):**
   * Slider horizontal com preenchimento verde (`#35A849`) e thumb circular.
   * **Timestamps:** Tempo atual e duração total ao lado direito da barra (ex.: `01:00  04:24`).
4. **Controle de Volume:**
   * Botão com ícone de alto-falante.
   * Valor numérico acima do slider (ex.: `0,44`).
   * Mini slider horizontal de volume com preenchimento verde (`#35A849`).
5. **Ações Extras (Extrema Direita):**
   * Botão **Lista/Áudio** (ícone `♫`).
   * Botão **Download / Exportar** (ícone de seta para baixo/bandeja).
   * Botão **Visualizador / Letra / Opção extra** (ícone de nota/documento).
   * Botão **Favoritar** (ícone de coração vermelho `❤`).

## 4. Diretrizes de Implementação para I.A. (Resumo das Regras)

* **Sem bordas azuis:** Remover qualquer `border: blue` ou `outline` ciano nos containers da `PlayList` e do `Mixer de stems`. Manter o visual limpo padrão do GTK.
* **Sem botão global "Separar Stems":** A separação é acionada exclusivamente pelo ícone de nota musical (`♫`) dentro de cada item da playlist.
* **Altura da PlayList:** Fixar o bloco da playlist em `500px` de altura com scroll vertical interno.
* **Faixas da PlayList:**
  * Tamanho da faixa ajustado (`60px`) com título alinhado à esquerda e centralizado verticalmente.
  * Cor de fundo padrão do sistema GTK por padrão; **verde (`#35A849`) somente na faixa selecionada**.