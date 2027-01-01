# Grafo da Saga

Gerado por `saga.py grafo` — não editar à mão.

71 nós. Conceitos gerais (G) e os erros de sistema (S) e linguagem (L) ligados a eles.

## Geral

### G-4d70

**Aspas aninhadas e escape de caracteres**

Cada shell/linguagem tem regra própria para aspas dentro de aspas
- **bash:** `aspas simples não expandem; ' dentro de '...' vira '\''`
- **cmd:** `^ escapa; "" dentro de aspas`
- **powershell:** `'' dentro de aspas simples; crase escapa em aspas duplas`
- **python:** `use aspas diferentes da externa`
- ↳ [L-083d](#l-083d) linguagem/javascript: Crase interna encerra o template de String.raw antes do caminho
- ↳ [L-bec1](#l-bec1) linguagem/powershell: PowerShell interpreta aspas duplas precedidas de barra invertida no JavaScript embutido
- ↳ [L-fbbf](#l-fbbf) linguagem/python: SyntaxError: f-string: expecting '}' (aspas iguais dentro da f-string)

### G-6b51

**Busca sem correspondência em edição de texto**

A âncora pode divergir do texto recebido
- **python:** `next(iterador, None)`
- ↳ [L-a811](#l-a811) linguagem/python: StopIteration ao buscar linha com next sem valor padrão

### G-9e3b

**Caminho absoluto pertence ao ambiente de execução do comando**

Host e contêiner podem enxergar o mesmo volume em pontos de montagem diferentes.
- **docker:** `docker inspect e docker exec`
- ↳ [S-3081](#s-3081) sistema/docker: sha256sum: No such file or directory ao usar no host um caminho de montagem do contêiner

### G-1ca9

**Codificacoes incompatíveis em pipe de texto**

Texto Unicode pode ser alterado quando processos usam codificacoes diferentes.
- **powershell:** `Definir OutputEncoding como UTF-8 antes de enviar texto Unicode ao programa externo.`
- **python:** `Ler a entrada padrao em UTF-8 quando o pipe envia UTF-8.`
- ↳ [S-f790](#s-f790) sistema/powershell: Pipeline do Windows PowerShell pode corromper caracteres Unicode em script Python

### G-8b0c

**Correspondência exata do texto em edição localizada**

Ferramentas de edição localizam uma âncora literal no estado atual do arquivo; o texto pode ter mudado ou conter diferenças de espaços, quebras de linha ou caracteres.
- **antigravity:** `edit_file: Target literal e Replacement`
- **claude:** `Edit: old_string literal e inequívoca`
- **codex:** `apply_patch: contexto e linhas esperadas correspondem ao arquivo atual`
- ↳ [S-2979](#s-2979) sistema/antigravity: target content not found in the file
- ↳ [S-cf51](#s-cf51) sistema/codex: apply_patch verification failed: Failed to find expected lines

### G-e5ec

**Definir variável de ambiente**

Sintaxe de atribuição/exportação muda por shell
- **bash/zsh:** `export VAR=v`
- **cmd:** `set VAR=v`
- **fish:** `set -gx VAR v`
- **powershell:** `$env:VAR = 'v'`
- ↳ [S-a0e8](#s-a0e8) sistema/fish: fish: Unsupported use of '='. In fish, please use 'set VAR value'

### G-1f22

**Delimitadores literais em modelos de formatação**

Um símbolo reservado no texto pode ser interpretado como instrução de formatação. Escape o literal ou use marcadores explícitos.
- **printf:** `%% no formato ou %s para inserir texto literal`
- **python:** `%% no operador % ou str.replace com um marcador`
- ↳ [L-7aea](#l-7aea) linguagem/python: Python interpreta % literal no JavaScript como especificador de formato

### G-fbec

**Dependência de execução ausente no ambiente ativo**

Biblioteca não instalada para o interpretador em uso
- **python:** `python3 -m venv /tmp/ambiente; /tmp/ambiente/bin/pip install pacote`
- ↳ [L-e5cb](#l-e5cb) linguagem/python: ModuleNotFoundError: No module named fitz
- ↳ [L-3c87](#l-3c87) linguagem/rust: #[implement] da crate windows: could not find windows_core in the list of imported crates

### G-ce42

**Dois processos alteram a mesma pasta de saída durante a compilação**

Um processo remove artefatos que o outro ainda lê
- **tauri:** `aguardar o build Vite antes de empacotar`
- ↳ [S-c655](#s-c655) sistema/tauri: couldn't read dist/assets durante tauri::generate_context!

### G-38e5

**Encadear comandos (o 2º só roda se o 1º der certo)**

Cada shell tem seu operador de encadeamento condicional
- **bash/zsh:** `a && b`
- **cmd:** `a && b`
- **fish:** `a; and b (ou a && b no fish 3+)`
- **powershell5:** `a; if ($?) { b }`
- **pwsh7:** `a && b`
- ↳ [S-ae51](#s-ae51) sistema/powershell: The token '&&' is not a valid statement separator in this version

### G-8734

**Encaminhar a saída de uma estrutura de controle para um pipeline**

Algumas linguagens e shells distinguem instruções de controle de expressões válidas como entrada de pipeline
- **powershell:** `$rows = foreach ($x in $items) { $x }; $rows | Format-List`
- ↳ [S-b9e3](#s-b9e3) sistema/powershell: EmptyPipeElement: Um elemento pipe vazio não é permitido

### G-95b4

**Expansão e divisão de palavras de variáveis**

Shells divergem sobre dividir $VAR em várias palavras
- **bash:** `$VAR sem aspas divide em palavras`
- **fish:** `listas: set cmd a b; $cmd`
- **powershell:** `& $cmd @args`
- **zsh:** `$VAR não divide; use ${=VAR}, array ou função`
- ↳ [S-e184](#s-e184) sistema/zsh: command not found: <comando inteiro guardado numa variável>

### G-791f

**Interpretação de argumentos pelo shell antes de chamar um programa**

O shell interpreta aspas e caminhos conforme o tipo de comando e a plataforma.
- **powershell:** `usar $HOME e delimitar o texto com aspas que não apareçam no conteúdo`
- ↳ [S-9862](#s-9862) sistema/powershell: Apóstrofo tipográfico encerra string de aspas simples no PowerShell
- ↳ [S-9952](#s-9952) sistema/powershell: Caminho com til literal em programa externo no Windows PowerShell

### G-a990

**Invocar o interpretador Python**

O nome do executável muda por SO e ambiente
- **linux/mac:** `python3`
- **venv:** `.venv/bin/python | .venv\Scripts\python.exe`
- **windows:** `py -3`
- ↳ [S-61c0](#s-61c0) sistema/powershell: python3 não é reconhecido / abre a Microsoft Store (exit 9009)

### G-aae3

**JSONDecodeError ao ler stdout de CLI com cores ANSI**

a CLI colore o JSON quando CLICOLOR_FORCE ou TTY forcam cor
- **powershell:** `gh --json com CLICOLOR_FORCE removido`
- **python:** `subprocess capture_output + json.loads`
- ↳ [L-3325](#l-3325) linguagem/python: json.loads falha no stdout do gh com JSONDecodeError Expecting value

### G-0210

**Limite de opções variádicas e argumentos posicionais na CLI**

Opções que aceitam múltiplos valores podem consumir o argumento posicional seguinte.
- **claude:** `claude -p "prompt" --allowedTools Edit ou claude -p --allowedTools Edit -- "prompt"`
- ↳ [S-adc5](#s-adc5) sistema/claude: was read as a value of --allowedTools, not as a prompt

### G-e781

**Mutabilidade de referências na iteração**

Uma referência mutável e uma referência compartilhada exigem padrões de acesso compatíveis com o tipo produzido pelo iterador.
- **cpp:** `const auto& para leitura e auto& para modificar elementos mutáveis`
- **rust:** `iter() produz &T e iter_mut() produz &mut T`
- ↳ [L-9292](#l-9292) linguagem/rust: Rust E0308 ao iterar o resultado de char::encode_utf16 com padrão &unit

### G-67b8

**Normalizar caminhos absolutos para a sintaxe do programa nativo que vai consumi-los**

- **powershell:** `(Get-Item -LiteralPath $arquivo).FullName`
- ↳ [S-afc1](#s-afc1) sistema/powershell: CS1504: csc.exe abre o arquivo de origem em outro caminho quando o argumento tem separadores mistos

### G-6e03

**Passar codigo ou texto com aspas para comando nativo**

Shells reescrevem ou removem aspas ao repassar argumentos para executaveis externos
- **bash:** `python3 - <<'EOF'`
- **powershell:** `@'...'@ | python -`
- ↳ [S-0111](#s-0111) sistema/powershell: python -c com variavel perde aspas duplas no PowerShell 5.1

### G-45d1

**Recursos empacotados e servidor de desenvolvimento**

Uma compilação que ainda aponta para o servidor local falha quando o aplicativo é iniciado sem esse servidor.
- **electron:** `carregar o HTML empacotado na versão distribuída`
- **tauri:** `tauri build com frontendDist e custom-protocol`
- ↳ [S-87e5](#s-87e5) sistema/tauri: Tauri em produção tenta abrir a devUrl e recebe ERR_CONNECTION_REFUSED na porta 1420

### G-5d08

**Redirecionamento da entrada padrão de um processo**

Cada redirecionamento pertence a um comando. Escolher o programa antes de fornecer a entrada evita consumir ou perder o bloco de texto.
- **bash:** `selecione o interpretador e use um único heredoc`
- **powershell:** `envie uma here-string ao processo selecionado`
- ↳ [L-2616](#l-2616) linguagem/bash: Bash aguarda delimitador ao usar dois heredocs em comandos Python ligados por ||

### G-6f91

**Resolução de comandos com o mesmo nome**

O shell escolhe entre scripts e executáveis conforme suas regras de resolução. Especificar o nome completo seleciona a variante adequada.
- **bash:** `type -a nome e caminho explícito do executável`
- **powershell:** `Get-Command npm -All e execução explícita de npm.cmd`
- ↳ [S-3f1b](#s-3f1b) sistema/powershell: PSSecurityException ao carregar o roteiro de bancada .ps1
- ↳ [S-7e57](#s-7e57) sistema/powershell: PowerShell bloqueia npm.ps1 pela política de execução de scripts

### G-182c

**Sistema de módulos (import/export)**

O carregador precisa saber o formato do módulo
- **javascript-cjs:** `const x = require('y')`
- **javascript-esm:** `import x from 'y' (type: module ou .mjs)`
- **python:** `import pkg (precisa estar no sys.path)`
- ↳ [L-3890](#l-3890) linguagem/javascript: SyntaxError: Cannot use import statement outside a module
- ↳ [S-2654](#s-2654) sistema/vite: Svelte SSR via Vite: contexto nulo em push_element ao acessar context.function

### G-9d52

**Tempo de vida de referências em chamadas sucessivas**

A inferência pode manter um empréstimo por mais tempo que uma chamada.
- **rust:** `anotar o parâmetro de referência da closure para admitir um tempo de vida por chamada`
- ↳ [L-2322](#l-2322) linguagem/rust: E0502 ao modificar um valor entre duas chamadas de uma closure de leitura

## Sistema

### antigravity

#### S-0e81

- **Erro:** read_file/edit_file: PROJETO.md does not exist em git worktree (1x)
- **Motivo:** arquivo ignorado pelo git (.git/info/exclude) nao e copiado para o worktree
- **Correção:** ler o PROJETO.md da pasta principal do repositorio; confira se existe antes de ler
- **Certo:** `read_file <repo principal>/PROJETO.md`

#### S-2979

- **Erro:** target content not found in the file (1x)
- **Motivo:** O Target de edit_file não coincide literalmente com uma ocorrência do arquivo atual.
- **Correção:** Leia novamente o trecho com read_file; copie um Target exato com quebras de linha, espaços e contexto suficiente, redefina a Replacement e execute edit_file; confira o trecho final.
- **Errado:** `Target: trecho lembrado ou desatualizado`
- **Certo:** `Target: trecho literal lido do arquivo atual`
- **Conceito:** [G-8b0c](#g-8b0c)

### claude

#### S-adc5

- **Erro:** was read as a value of --allowedTools, not as a prompt (1x)
- **Motivo:** A opção --allowedTools consome uma lista de valores quando o prompt vem depois dela.
- **Correção:** Informe o prompt antes de --allowedTools, ou use -- para encerrar as opções antes do prompt.
- **Errado:** `claude -p --allowedTools Edit "prompt"`
- **Certo:** `claude -p "prompt" --allowedTools Edit`
- **Conceito:** [G-0210](#g-0210)

### codex

#### S-cf51

- **Erro:** apply_patch verification failed: Failed to find expected lines (2x)
- **Motivo:** As linhas de contexto ou remoção do patch não correspondem ao texto atual do arquivo.
- **Correção:** Leia novamente o trecho atual, ajuste o contexto e as linhas removidas do patch para uma ocorrência inequívoca e confirme o resultado.
- **Errado:** `Patch com linhas antigas que já mudaram`
- **Certo:** `Patch elaborado com o texto e contexto atuais`
- **Conceito:** [G-8b0c](#g-8b0c)

#### S-548a

- **Erro:** The model is not supported when using Codex with a ChatGPT account (1x)
- **Motivo:** o modelo padrao de ~/.codex/config.toml nao esta liberado para a conta no codex exec
- **Correção:** passar -m com um modelo aceito (ex.: o usado em sessoes recentes)
- **Certo:** `codex exec -m <modelo> ...`

### docker

#### S-3081

- **Erro:** sha256sum: No such file or directory ao usar no host um caminho de montagem do contêiner (1x)
- **Motivo:** A gravação rodou via docker exec, mas o checksum seguinte rodou no host com a variável que continha o caminho interno do contêiner.
- **Correção:** Confira .Mounts em docker inspect. Rode a verificação interna via docker exec ou use no host o caminho correspondente em Source.
- **Errado:** `sha256sum /container/mount/file`
- **Certo:** `docker exec app sha256sum /container/mount/file`
- **Conceito:** [G-9e3b](#g-9e3b)

### ffmpeg

#### S-1083

- **Erro:** saga.py: error: unrecognized arguments: -fps_mode vfr -frames:v 1 out.jpg --sinal Unrecognized option 'vsync' (1x)
- **Motivo:** FFmpeg 8+ removeu a flag -vsync vfr
- **Correção:** Trocar -vsync vfr por -fps_mode vfr ao extrair frames com select/tile
- **Errado:** `py -3 "$env:USERPROFILE\IA\Saga\saga.py" registrar --ultimo --escopo sistema --alvo ffmpeg --motivo "FFmpeg 8+ removeu a flag -vsync vfr" --correcao "Trocar -vsync vfr por -fps_mode vfr ao extrair fra`
- **Certo:** `ffmpeg -i in.mp4 -vf select=...,tile=6x2 -fps_mode vfr -frames:v 1 out.jpg`

### fish

#### S-a0e8

- **Erro:** fish: Unsupported use of '='. In fish, please use 'set VAR value' (1x)
- **Motivo:** fish não aceita atribuição solta VAR=valor (só como prefixo de comando no fish 3.1+)
- **Correção:** set -gx VAR valor
- **Errado:** `VAR=valor`
- **Certo:** `set -gx VAR valor`
- **Conceito:** [G-e5ec](#g-e5ec)

### git

#### S-35fa

- **Erro:** The following paths are ignored by one of your .gitignore files (1x)
- **Motivo:** git add de arquivo ignorado falha (PROJETO.md do Kraken é ignorado)
- **Correção:** conferir com git check-ignore antes; não forçar arquivo local
- **Certo:** `git check-ignore -v PROJETO.md`

#### S-7120

- **Erro:** error: pathspec 'notas/skydive-analise-20261224.md' did not match any file(s) known to git (1x)
- **Motivo:** git commit -- caminho falha com pathspec em arquivo ainda nao rastreado (handoff.py do Camus nao adiciona notas/)
- **Correção:** Rodar git add no arquivo antes do commit e conferir com git ls-tree origin/main
- **Errado:** `git pull --ff-only -q; py -3 -I - <<'EOF'
p='notas/skydive-analise-20261224.md'
s=open(p,encoding='utf-8',newline='').read()
assert 'Não testado.' in s
open(p,'w',encoding='utf-8',newline='').write(s.`
- **Certo:** `git add notas/x.md && git commit -m msg -- notas/x.md && git push`

### git-bash

#### S-7597

- **Erro:** ls: cannot access 'C:\Users\egsdw\AppData\Local\Temp/antes-*': No such file or directory (1x)
- **Motivo:** glob não casa quando $TEMP vem com barras invertidas do Windows
- **Correção:** converter com cygpath -u ou usar /c/Users/...
- **Errado:** `cd ~/IA/Kraken; npm run build 2>&1 | tail -3; sed -n 120,230p tests/e2e/harness.mjs; cat > "$TEMP/icones.mjs" <<'E'
import { pathToFileURL } from 'node:url';
import { writeFileSync } from 'node:fs';
c`
- **Certo:** `ls "$(cygpath -u "$TEMP")"/antes-*`

### kraken-e2e

#### S-1204

- **Erro:** Error: Tempo esgotado: () => fetch(`${url}/v1/health`).then((r) => r.ok) (1x)
- **Motivo:** Worktree nova nao tem o kraken-sync.exe esperado pelo teste celular
- **Correção:** Prepare o binario debug do sync-server no target da worktree antes de rodar o E2E
- **Errado:** `npm.cmd run check; if ($LASTEXITCODE) { exit $LASTEXITCODE }; npm.cmd test; if ($LASTEXITCODE) { exit $LASTEXITCODE }; npm.cmd run build; if ($LASTEXITCODE) { exit $LASTEXITCODE }; npm.cmd run test:e2`
- **Certo:** `cargo build --manifest-path sync-server/Cargo.toml`

### powershell

#### S-0111

- **Erro:** python -c com variavel perde aspas duplas no PowerShell 5.1 (1x)
- **Motivo:** O PowerShell 5.1 remove aspas duplas nao escapadas ao passar variaveis string para executaveis nativos como python.exe
- **Correção:** Envie o script por stdin usando here-string de aspas simples (@' ... '@ | python -)
- **Errado:** `python -c $py`
- **Certo:** `@' ... '@ | python -`
- **Conceito:** [G-6e03](#g-6e03)

#### S-3f1b

- **Erro:** PSSecurityException ao carregar o roteiro de bancada .ps1 (1x)
- **Motivo:** A política da sessão impede carregar arquivos de script .ps1 nessa máquina.
- **Correção:** Mantenha a política e use um roteiro Python de teste para iniciar o processo que será observado.
- **Certo:** `py -3 bancada.py`
- **Conceito:** [G-6f91](#g-6f91)

#### S-61c0

- **Erro:** python3 não é reconhecido / abre a Microsoft Store (exit 9009) (1x)
- **Motivo:** No Windows o python3 é um alias de execução da Store; o launcher oficial é py
- **Correção:** use py -3 (ou o python da venv)
- **Errado:** `python3 script.py`
- **Certo:** `py -3 script.py`
- **Conceito:** [G-a990](#g-a990)

#### S-7e57

- **Erro:** PowerShell bloqueia npm.ps1 pela política de execução de scripts (1x)
- **Motivo:** O PowerShell resolveu npm para npm.ps1 e a política de execução bloqueou o script.
- **Correção:** Use npm.cmd no PowerShell para chamar o executável do npm.
- **Errado:** `npm run check`
- **Certo:** `npm.cmd run check`
- **Conceito:** [G-6f91](#g-6f91)

#### S-9862

- **Erro:** Apóstrofo tipográfico encerra string de aspas simples no PowerShell (1x)
- **Motivo:** O PowerShell reconhece o caractere U+2019 como delimitador de aspas simples.
- **Correção:** Ao passar texto com apóstrofo interno, delimite o argumento com aspas duplas ou escape o apóstrofo.
- **Errado:** `Write-Output 'd’água'`
- **Certo:** `Write-Output "d’água"`
- **Conceito:** [G-791f](#g-791f)

#### S-9952

- **Erro:** Caminho com til literal em programa externo no Windows PowerShell (1x)
- **Motivo:** O til em argumento de programa nativo pode chegar sem expansão ao diretório pessoal.
- **Correção:** Use a variável HOME do PowerShell entre aspas duplas ou mude de pasta com Set-Location antes de chamar o executável.
- **Errado:** `py -3 ~/projeto/teste.py`
- **Certo:** `Set-Location $HOME; py -3 projeto/teste.py`
- **Conceito:** [G-791f](#g-791f)

#### S-a0d5

- **Erro:** PowerShell Replace com here-string LF nao acha trecho CRLF (1x)
- **Motivo:** here-string enviada pela ferramenta PowerShell grava LF, nao CRLF; Replace com `r`n nao acha o trecho
- **Correção:** normalizar para LF antes de comparar e voltar a CRLF ao gravar
- **Errado:** `` $dir = "$env:LOCALAPPDATA\KrakenInstalacao"; $f = "$dir\instalar-0.10.2.ps1"
$s = [IO.File]::ReadAllText($f)
$old1 = "  `$livre = 0`r`n  while (`$livre -lt 6) {"; $new1 = "  do {`r`n  `$livre = 0`r`n  ``
- **Certo:** `` $s = [IO.File]::ReadAllText($f).Replace("`r`n","`n") ``

#### S-ae51

- **Erro:** The token '&&' is not a valid statement separator in this version (1x)
- **Motivo:** Windows PowerShell 5.1 não tem operadores de cadeia (&&, ||); só o PowerShell 7+
- **Correção:** use 'a; if ($?) { b }' ou rode em pwsh 7
- **Errado:** `a && b`
- **Certo:** `a; if ($?) { b }`
- **Conceito:** [G-38e5](#g-38e5)

#### S-afc1

- **Erro:** CS1504: csc.exe abre o arquivo de origem em outro caminho quando o argumento tem separadores mistos (1x)
- **Motivo:** O csc.exe do .NET Framework recebeu um caminho com barras de estilos diferentes.
- **Correção:** Obtenha o caminho absoluto nativo via Get-Item -LiteralPath e passe FullName ao compilador.
- **Errado:** `$env:PUGOTI_REVIEW_PATH = Join-Path $env:TEMP 'pugotiai-tarefas-20261224'
@'
import ctypes, os, pathlib, subprocess
from ctypes import wintypes
source = pathlib.Path("IA/Testes/joyspeek-rapido-2026122`
- **Certo:** `$origem = (Get-Item -LiteralPath $arquivo).FullName; & $csc /nologo $origem`
- **Conceito:** [G-67b8](#g-67b8)

#### S-b9e3

- **Erro:** EmptyPipeElement: Um elemento pipe vazio não é permitido (1x)
- **Motivo:** foreach (...) { ... } é uma instrução de controle do PowerShell; seu bloco não pode ser seguido diretamente pelo operador de pipeline.
- **Correção:** Atribuir a saída de foreach a uma variável e enviar essa variável ao pipeline em outro comando, ou usar ForEach-Object no pipeline.
- **Errado:** `foreach ($x in $items) { $x } | Format-List`
- **Certo:** `$rows = foreach ($x in $items) { $x }; $rows | Format-List`
- **Conceito:** [G-8734](#g-8734)

#### S-d67e

- **Erro:** Error: Tempo esgotado: () => fetch(`${url}/v1/health`).then((r) => r.ok) (1x)
- **Motivo:** PowerShell nao expande til em argumentos de executaveis, nao suporta expansao de chaves do Bash e a politica bloqueia npm.ps1
- **Correção:** Use USERPROFILE em caminhos externos, caminhos separados por virgula para Get-Content e npm.cmd
- **Errado:** `npm.cmd run check; if ($LASTEXITCODE) { exit $LASTEXITCODE }; npm.cmd test; if ($LASTEXITCODE) { exit $LASTEXITCODE }; npm.cmd run build; if ($LASTEXITCODE) { exit $LASTEXITCODE }; npm.cmd run test:e2`
- **Certo:** `npm.cmd ci`

#### S-f790

- **Erro:** Pipeline do Windows PowerShell pode corromper caracteres Unicode em script Python (1x)
- **Motivo:** A codificação do pipeline divergiu do UTF-8 esperado pelo Python e alterou o texto antes da busca.
- **Correção:** Configure a saída do pipeline como UTF-8 sem BOM antes de enviar o texto para o Python.
- **Errado:** `Enviar script Unicode pelo pipeline sem definir OutputEncoding.`
- **Certo:** `$OutputEncoding = [System.Text.UTF8Encoding]::new($false)`
- **Conceito:** [G-1ca9](#g-1ca9)

### tauri

#### S-87e5

- **Erro:** Tauri em produção tenta abrir a devUrl e recebe ERR_CONNECTION_REFUSED na porta 1420 (1x)
- **Motivo:** A compilação direta com cargo build --release, sem custom-protocol, deixou a WebView apontando para o servidor de desenvolvimento.
- **Correção:** Gere o frontend e compile com a CLI do Tauri para embutir os arquivos configurados em frontendDist.
- **Errado:** `cargo build --release sem custom-protocol`
- **Certo:** `npm.cmd run tauri -- build --no-bundle`
- **Conceito:** [G-45d1](#g-45d1)

#### S-c655

- **Erro:** couldn't read dist/assets durante tauri::generate_context! (1x)
- **Motivo:** Outro build Vite limpou dist enquanto o Tauri empacotava
- **Correção:** Deixar a suíte que gera dist terminar e só então iniciar tauri build
- **Certo:** `npm run pqa; if ($LASTEXITCODE -eq 0) { npm run tauri build }`
- **Conceito:** [G-ce42](#g-ce42)

### vite

#### S-2654

- **Erro:** Svelte SSR via Vite: contexto nulo em push_element ao acessar context.function (2x)
- **Motivo:** Carregar render diretamente pelo Node e o componente pelo Vite pode criar duas instâncias do runtime Svelte com contextos separados.
- **Correção:** Carregue svelte/server e o componente com o mesmo servidor Vite via ssrLoadModule.
- **Errado:** `import { render } from 'svelte/server' com componente via ssrLoadModule`
- **Certo:** `const { render } = await server.ssrLoadModule('svelte/server')`
- **Conceito:** [G-182c](#g-182c)

### zimaos

#### S-9f5a

- **Erro:** bash: line 24: xargs: command not found (1x)
- **Motivo:** ZimaOS nao tem xargs
- **Correção:** usar find -exec comando {} +
- **Errado:** `cat > /tmp/bk.sh <<'E'
set -euo pipefail
umask 077
export DOCKER_CONFIG=/tmp/pugotidice-docker-config
A=/DATA/AppData
B=$A/deploy-backups/vps-grupo3-20261227
[ -e "$B" ] && { echo "já existe: $B"; exi`
- **Certo:** `find . -type f -exec sha256sum {} + > SHA256SUMS`

#### S-c13c

- **Erro:** Inodes: Total: 156114944  Free: 155544596 (1x)
- **Motivo:** No stat, -f nao recebe formato: %T foi lido como arquivo
- **Correção:** Passar o formato com -c
- **Errado:** `ssh pugotilab 'cd /; P=/DATA/AppData/pugoti-backup/relatorios; date; sudo -n cat $P/20261217-0537-resumo.txt; echo "== dif media 17"; sudo -n cat $P/20261217-0537-dif-Media-falta-no-drive.txt $P/20261`
- **Certo:** `stat -f -c %T /DATA/Storage`

### zsh

#### S-e184

- **Erro:** command not found: <comando inteiro guardado numa variável> (2x)
- **Motivo:** zsh não faz word splitting de $VAR sem aspas: a string inteira vira o nome do comando
- **Correção:** use função, array (S=(python3 x.py); $S) ou ${=S}
- **Errado:** `S="python3 x.py"; $S arg`
- **Certo:** `S(){ python3 x.py "$@"; }; S arg`
- **Conceito:** [G-95b4](#g-95b4)

## Linguagem

### bash

#### L-2616

- **Erro:** Bash aguarda delimitador ao usar dois heredocs em comandos Python ligados por || (1x)
- **Motivo:** Cada heredoc precisa de seu próprio corpo e delimitador. Com dois interpretadores alternativos, um bloco ausente ou fora de ordem pode deixar a entrada incompleta.
- **Correção:** Escolha o interpretador antes de entregar o script por um único heredoc ou execute um arquivo com o interpretador escolhido.
- **Errado:** `python3 - <<'A' || py -3 - <<'B'`
- **Certo:** `python3 script.py </dev/null`
- **Conceito:** [G-5d08](#g-5d08)

### cargo

#### L-ecb6

- **Erro:** error: unexpected argument 'local::' found (1x)
- **Motivo:** Multiplos filtros de teste sem separador -- causam unexpected argument no cargo test
- **Correção:** Colocar -- antes de listar multiplos filtros de teste no cargo test
- **Certo:** `cargo test -- runner:: local:: handoff::`

### javascript

#### L-083d

- **Erro:** Crase interna encerra o template de String.raw antes do caminho (1x)
- **Motivo:** Uma crase de Markdown dentro do literal encerra o template JavaScript antes do conteúdo seguinte.
- **Correção:** Monte o texto com aspas simples e insira-o por interpolação no template.
- **Errado:** `` String.raw`Veja `~/pasta` aqui` ``
- **Certo:** `` const trecho = '`~/pasta`'; String.raw`Veja ${trecho} aqui` ``
- **Conceito:** [G-4d70](#g-4d70)

#### L-3890

- **Erro:** SyntaxError: Cannot use import statement outside a module (1x)
- **Motivo:** Node trata .js como CommonJS quando o package.json não tem "type": "module"
- **Correção:** adicione "type": "module" ao package.json, renomeie para .mjs ou use require()
- **Errado:** `import x from 'y' em arquivo .js CommonJS`
- **Certo:** `"type": "module" no package.json`
- **Conceito:** [G-182c](#g-182c)

### powershell

#### L-bec1

- **Erro:** PowerShell interpreta aspas duplas precedidas de barra invertida no JavaScript embutido (1x)
- **Motivo:** Em uma string do PowerShell, a barra invertida não escapa aspas duplas. O trecho pode ser dividido ou chegar alterado ao Node.
- **Correção:** Use uma here-string de aspas simples para o JavaScript ou escape as aspas duplas com a crase do PowerShell.
- **Errado:** `$js = "console.log(\"texto\")"`
- **Certo:** `$js = @'
console.log("texto")
'@`
- **Conceito:** [G-4d70](#g-4d70)

### python

#### L-3325

- **Erro:** json.loads falha no stdout do gh com JSONDecodeError Expecting value (2x)
- **Motivo:** CLICOLOR_FORCE=1 faz o gh emitir ANSI mesmo com capture_output
- **Correção:** tirar CLICOLOR_FORCE do ambiente antes de capturar gh --json
- **Errado:** `json.loads(subprocess.run(['gh','--json',...], capture_output=True).stdout)`
- **Certo:** `sem CLICOLOR_FORCE; depois json.loads`
- **Conceito:** [G-aae3](#g-aae3)

#### L-7aea

- **Erro:** Python interpreta % literal no JavaScript como especificador de formato (1x)
- **Motivo:** Ao usar o operador % em texto com JavaScript, percentuais literais também são processados pelo formatador.
- **Correção:** Use str.replace com um marcador exclusivo ou escape os percentuais literais como %% no modelo.
- **Errado:** `"width: 100%; modo: %s" % modo`
- **Certo:** `"width: 100%; modo: MODO".replace("MODO", modo)`
- **Conceito:** [G-1f22](#g-1f22)

#### L-91fb

- **Erro:** substituicao multilinha nao encontra o trecho em arquivo CRLF aberto com newline='' (1x)
- **Motivo:** newline='' preserva \r\n e o trecho procurado usa apenas \n
- **Correção:** converter o trecho para \r\n quando o arquivo usar CRLF
- **Certo:** `if '\r\n' in s: a = a.replace('\n', '\r\n')`

#### L-a811

- **Erro:** StopIteration ao buscar linha com next sem valor padrão (1x)
- **Motivo:** Nenhuma linha correspondeu à âncora literal
- **Correção:** Usar trecho estável da âncora e verificar o resultado antes de editar
- **Errado:** `linha = next(l for l in linhas if termo in l)`
- **Certo:** `linha = next((l for l in linhas if termo in l), None)`
- **Conceito:** [G-6b51](#g-6b51)

#### L-e5cb

- **Erro:** ModuleNotFoundError: No module named fitz (1x)
- **Motivo:** PyMuPDF ausente no interpretador ativo
- **Correção:** Instalar pymupdf em venv isolado e importar pymupdf
- **Errado:** `pdftotext -layout -f 47 -l 48 '/mnt/pugotilab/Read/RPG/Naruto/Naruto-RPG-Livro.pdf' - | head -155; python3 - <<'PY'
import fitz
p=fitz.open('/mnt/pugotilab/Read/RPG/Naruto/Naruto-RPG-Livro.pdf')[46]
f`
- **Certo:** `python3 -m venv /tmp/ambiente; /tmp/ambiente/bin/pip install pymupdf`
- **Conceito:** [G-fbec](#g-fbec)

#### L-fa11

- **Erro:** Deadlock de pipe no Windows em subprocess dentro de Native Messaging (1x)
- **Motivo:** Sem stdin=subprocess.DEVNULL, o subprocesso filho (ex.: yt-dlp/deno) herda o stdin do processo pai enquanto a thread principal esta bloqueada em sys.stdin.buffer.read(4), causando travamento indefinido em pipes anonimos no Windows.
- **Correção:** Sempre passar stdin=subprocess.DEVNULL em subprocess.run/Popen dentro de hosts Native Messaging ou processos que leem stdin em outra thread.
- **Errado:** `subprocess.run(cmd, capture_output=True)`
- **Certo:** `subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True)`

#### L-fbbf

- **Erro:** SyntaxError: f-string: expecting '}' (aspas iguais dentro da f-string) (1x)
- **Motivo:** Antes do Python 3.12 a f-string não pode reutilizar o mesmo tipo de aspas dentro das chaves
- **Correção:** use o outro tipo de aspas dentro das chaves ou extraia para variável
- **Errado:** `f"{d["k"]}"`
- **Certo:** `f"{d['k']}"`
- **Conceito:** [G-4d70](#g-4d70)

### rust

#### L-2322

- **Erro:** E0502 ao modificar um valor entre duas chamadas de uma closure de leitura (1x)
- **Motivo:** Sem anotação na referência da closure o empréstimo imutável pode abranger ambas as chamadas.
- **Correção:** Se a closure devolve dados próprios, explicite o parâmetro como referência para aceitar um empréstimo por chamada.
- **Errado:** `let read = |v| parse(v);`
- **Certo:** `let read = |v: &Value| parse(v);`
- **Conceito:** [G-9d52](#g-9d52)

#### L-3c87

- **Erro:** #[implement] da crate windows: could not find windows_core in the list of imported crates (1x)
- **Motivo:** o código gerado pela macro usa ::windows_core:: pelo nome, e a crate só estava como dependência indireta
- **Correção:** declarar windows-core no Cargo.toml com a mesma versão menor da windows
- **Errado:** `windows = { version = "0.62", features = [...] }`
- **Certo:** `windows-core = "0.62" junto com windows = "0.62"`
- **Conceito:** [G-fbec](#g-fbec)

#### L-4e57

- **Erro:** tokio select!: prazo com sleep() dentro do laço nunca vence quando outra ramificação dispara antes (1x)
- **Motivo:** cada volta do laço cria um sleep novo; um processo filho que escreve sem parar reinicia o prazo e prende o laço
- **Correção:** criar o sleep fora do laço, com tokio::pin!, e usar reset() no evento que inicia o prazo
- **Errado:** `loop { select! { _ = lines.next() => {} _ = sleep(D) => break } }`
- **Certo:** `let t = sleep(D); pin!(t); loop { select! { _ = lines.next() => {} _ = &mut t => break } }`

#### L-6083

- **Erro:** error: unknown start of token: " (1x)

#### L-9292

- **Erro:** Rust E0308 ao iterar o resultado de char::encode_utf16 com padrão &unit (1x)
- **Motivo:** char::encode_utf16 devolve &mut [u16]. O iterador produz &mut u16, incompatível com o padrão &unit.
- **Correção:** Use .iter().copied() para obter u16 ou o padrão &mut unit para o iterador mutável.
- **Errado:** `for &unit in ch.encode_utf16(&mut buf) { ... }`
- **Certo:** `for unit in ch.encode_utf16(&mut buf).iter().copied() { ... }`
- **Conceito:** [G-e781](#g-e781)
