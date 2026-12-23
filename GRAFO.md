# Grafo da Saga

Gerado por `saga.py grafo` — não editar à mão.

36 nós. Conceitos gerais (G) e os erros de sistema (S) e linguagem (L) ligados a eles.

## Geral

### G-4d70 · Aspas aninhadas e escape de caracteres

Cada shell/linguagem tem regra própria para aspas dentro de aspas
- **bash:** `aspas simples não expandem; ' dentro de '...' vira '\''`
- **cmd:** `^ escapa; "" dentro de aspas`
- **powershell:** `'' dentro de aspas simples; crase escapa em aspas duplas`
- **python:** `use aspas diferentes da externa`
- ↳ [L-fbbf](#l-fbbf) linguagem/python: SyntaxError: f-string: expecting '}' (aspas iguais dentro da f-string)

### G-1ca9 · Codificacoes incompatíveis em pipe de texto

Texto Unicode pode ser alterado quando processos usam codificacoes diferentes.
- **powershell:** `Definir OutputEncoding como UTF-8 antes de enviar texto Unicode ao programa externo.`
- **python:** `Ler a entrada padrao em UTF-8 quando o pipe envia UTF-8.`
- ↳ [S-f790](#s-f790) sistema/powershell: Pipeline do Windows PowerShell pode corromper caracteres Unicode em script Python

### G-8b0c · Correspondência exata do texto em edição localizada

Ferramentas de edição localizam uma âncora literal no estado atual do arquivo; o texto pode ter mudado ou conter diferenças de espaços, quebras de linha ou caracteres.
- **antigravity:** `edit_file: Target literal e Replacement`
- **claude:** `Edit: old_string literal e inequívoca`
- **codex:** `apply_patch: contexto e linhas esperadas correspondem ao arquivo atual`
- ↳ [S-2979](#s-2979) sistema/antigravity: target content not found in the file
- ↳ [S-cf51](#s-cf51) sistema/codex: apply_patch verification failed: Failed to find expected lines

### G-e5ec · Definir variável de ambiente

Sintaxe de atribuição/exportação muda por shell
- **bash/zsh:** `export VAR=v`
- **cmd:** `set VAR=v`
- **fish:** `set -gx VAR v`
- **powershell:** `$env:VAR = 'v'`
- ↳ [S-a0e8](#s-a0e8) sistema/fish: fish: Unsupported use of '='. In fish, please use 'set VAR value'

### G-fbec · Dependência de execução ausente no ambiente ativo

Biblioteca não instalada para o interpretador em uso
- **python:** `python3 -m venv /tmp/ambiente; /tmp/ambiente/bin/pip install pacote`
- ↳ [L-e5cb](#l-e5cb) linguagem/python: ModuleNotFoundError: No module named fitz
- ↳ [L-3c87](#l-3c87) linguagem/rust: #[implement] da crate windows: could not find windows_core in the list of imported crates

### G-38e5 · Encadear comandos (o 2º só roda se o 1º der certo)

Cada shell tem seu operador de encadeamento condicional
- **bash/zsh:** `a && b`
- **cmd:** `a && b`
- **fish:** `a; and b (ou a && b no fish 3+)`
- **powershell5:** `a; if ($?) { b }`
- **pwsh7:** `a && b`
- ↳ [S-ae51](#s-ae51) sistema/powershell: The token '&&' is not a valid statement separator in this version

### G-8734 · Encaminhar a saída de uma estrutura de controle para um pipeline

Algumas linguagens e shells distinguem instruções de controle de expressões válidas como entrada de pipeline
- **powershell:** `$rows = foreach ($x in $items) { $x }; $rows | Format-List`
- ↳ [S-b9e3](#s-b9e3) sistema/powershell: EmptyPipeElement: Um elemento pipe vazio não é permitido

### G-95b4 · Expansão e divisão de palavras de variáveis

Shells divergem sobre dividir $VAR em várias palavras
- **bash:** `$VAR sem aspas divide em palavras`
- **fish:** `listas: set cmd a b; $cmd`
- **powershell:** `& $cmd @args`
- **zsh:** `$VAR não divide; use ${=VAR}, array ou função`
- ↳ [S-e184](#s-e184) sistema/zsh: command not found: <comando inteiro guardado numa variável>

### G-791f · Interpretação de argumentos pelo shell antes de chamar um programa

O shell interpreta aspas e caminhos conforme o tipo de comando e a plataforma.
- **powershell:** `usar $HOME e delimitar o texto com aspas que não apareçam no conteúdo`
- ↳ [S-9862](#s-9862) sistema/powershell: Apóstrofo tipográfico encerra string de aspas simples no PowerShell
- ↳ [S-9952](#s-9952) sistema/powershell: Caminho com til literal em programa externo no Windows PowerShell

### G-a990 · Invocar o interpretador Python

O nome do executável muda por SO e ambiente
- **linux/mac:** `python3`
- **venv:** `.venv/bin/python | .venv\Scripts\python.exe`
- **windows:** `py -3`
- ↳ [S-61c0](#s-61c0) sistema/powershell: python3 não é reconhecido / abre a Microsoft Store (exit 9009)

### G-0210 · Limite de opções variádicas e argumentos posicionais na CLI

Opções que aceitam múltiplos valores podem consumir o argumento posicional seguinte.
- **claude:** `claude -p "prompt" --allowedTools Edit ou claude -p --allowedTools Edit -- "prompt"`
- ↳ [S-adc5](#s-adc5) sistema/claude: was read as a value of --allowedTools, not as a prompt

### G-182c · Sistema de módulos (import/export)

O carregador precisa saber o formato do módulo
- **javascript-cjs:** `const x = require('y')`
- **javascript-esm:** `import x from 'y' (type: module ou .mjs)`
- **python:** `import pkg (precisa estar no sys.path)`
- ↳ [L-3890](#l-3890) linguagem/javascript: SyntaxError: Cannot use import statement outside a module
- ↳ [S-2654](#s-2654) sistema/vite: Svelte SSR via Vite: contexto nulo em push_element ao acessar context.function

### G-9d52 · Tempo de vida de referências em chamadas sucessivas

A inferência pode manter um empréstimo por mais tempo que uma chamada.
- **rust:** `anotar o parâmetro de referência da closure para admitir um tempo de vida por chamada`
- ↳ [L-2322](#l-2322) linguagem/rust: E0502 ao modificar um valor entre duas chamadas de uma closure de leitura

## Sistema

### antigravity

#### S-2979

**Erro:** target content not found in the file (1x)  
**Motivo:** O Target de edit_file não coincide literalmente com uma ocorrência do arquivo atual.  
**Correção:** Leia novamente o trecho com read_file; copie um Target exato com quebras de linha, espaços e contexto suficiente, redefina a Replacement e execute edit_file; confira o trecho final.  
**Errado:** `Target: trecho lembrado ou desatualizado`  
**Certo:** `Target: trecho literal lido do arquivo atual`  
**Conceito:** [G-8b0c](#g-8b0c)

### claude

#### S-adc5

**Erro:** was read as a value of --allowedTools, not as a prompt (1x)  
**Motivo:** A opção --allowedTools consome uma lista de valores quando o prompt vem depois dela.  
**Correção:** Informe o prompt antes de --allowedTools, ou use -- para encerrar as opções antes do prompt.  
**Errado:** `claude -p --allowedTools Edit "prompt"`  
**Certo:** `claude -p "prompt" --allowedTools Edit`  
**Conceito:** [G-0210](#g-0210)

### codex

#### S-cf51

**Erro:** apply_patch verification failed: Failed to find expected lines (2x)  
**Motivo:** As linhas de contexto ou remoção do patch não correspondem ao texto atual do arquivo.  
**Correção:** Leia novamente o trecho atual, ajuste o contexto e as linhas removidas do patch para uma ocorrência inequívoca e confirme o resultado.  
**Errado:** `Patch com linhas antigas que já mudaram`  
**Certo:** `Patch elaborado com o texto e contexto atuais`  
**Conceito:** [G-8b0c](#g-8b0c)

### fish

#### S-a0e8

**Erro:** fish: Unsupported use of '='. In fish, please use 'set VAR value' (1x)  
**Motivo:** fish não aceita atribuição solta VAR=valor (só como prefixo de comando no fish 3.1+)  
**Correção:** set -gx VAR valor  
**Errado:** `VAR=valor`  
**Certo:** `set -gx VAR valor`  
**Conceito:** [G-e5ec](#g-e5ec)

### powershell

#### S-61c0

**Erro:** python3 não é reconhecido / abre a Microsoft Store (exit 9009) (1x)  
**Motivo:** No Windows o python3 é um alias de execução da Store; o launcher oficial é py  
**Correção:** use py -3 (ou o python da venv)  
**Errado:** `python3 script.py`  
**Certo:** `py -3 script.py`  
**Conceito:** [G-a990](#g-a990)

#### S-7e57

**Erro:** npm.ps1 nao pode ser carregado porque a execucao de scripts foi desabilitada (1x)  
**Motivo:** ExecutionPolicy bloqueia npm.ps1 no Windows PowerShell  
**Correção:** Usar npm.cmd em vez de npm no PowerShell  
**Certo:** `npm.cmd run check`  

#### S-9862

**Erro:** Apóstrofo tipográfico encerra string de aspas simples no PowerShell (1x)  
**Motivo:** O PowerShell reconhece o caractere U+2019 como delimitador de aspas simples.  
**Correção:** Ao passar texto com apóstrofo interno, delimite o argumento com aspas duplas ou escape o apóstrofo.  
**Errado:** `C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -Command $OutputEncoding=[System.Text.UTF8Encoding]::new($false); $env:PYTHONUTF8=1; Set-Location ~/IA/PugotiAI; @'
import {createServer} from`  
**Certo:** `Write-Output d’água`  
**Conceito:** [G-791f](#g-791f)

#### S-9952

**Erro:** Caminho com til literal em programa externo no Windows PowerShell (1x)  
**Motivo:** O til em argumento de programa nativo pode chegar sem expansão ao diretório pessoal.  
**Correção:** Use a variável HOME do PowerShell entre aspas duplas ou mude de pasta com Set-Location antes de chamar o executável.  
**Errado:** `py -3 ~/projeto/teste.py`  
**Certo:** `Set-Location $HOME; py -3 projeto/teste.py`  
**Conceito:** [G-791f](#g-791f)

#### S-ae51

**Erro:** The token '&&' is not a valid statement separator in this version (1x)  
**Motivo:** Windows PowerShell 5.1 não tem operadores de cadeia (&&, ||); só o PowerShell 7+  
**Correção:** use 'a; if ($?) { b }' ou rode em pwsh 7  
**Errado:** `a && b`  
**Certo:** `a; if ($?) { b }`  
**Conceito:** [G-38e5](#g-38e5)

#### S-b9e3

**Erro:** EmptyPipeElement: Um elemento pipe vazio não é permitido (1x)  
**Motivo:** foreach (...) { ... } é uma instrução de controle do PowerShell; seu bloco não pode ser seguido diretamente pelo operador de pipeline.  
**Correção:** Atribuir a saída de foreach a uma variável e enviar essa variável ao pipeline em outro comando, ou usar ForEach-Object no pipeline.  
**Errado:** `foreach ($x in $items) { $x } | Format-List`  
**Certo:** `$rows = foreach ($x in $items) { $x }; $rows | Format-List`  
**Conceito:** [G-8734](#g-8734)

#### S-f790

**Erro:** Pipeline do Windows PowerShell pode corromper caracteres Unicode em script Python (1x)  
**Motivo:** A codificacao padrao do pipeline divergiu do UTF-8 esperado na entrada do Python; a busca por texto acentuado nao encontrou a ancora.  
**Correção:** Defina OutputEncoding como UTF-8 sem BOM antes do pipeline para o Python.  
**Errado:** `Enviar script Unicode pelo pipeline sem definir OutputEncoding.`  
**Certo:** `$OutputEncoding = [System.Text.UTF8Encoding]::new($false) antes de enviar o script para py -3.`  
**Conceito:** [G-1ca9](#g-1ca9)

### tauri

#### S-87e5

**Erro:** WebView2 ERR_CONNECTION_REFUSED 127.0.0.1:1420 ao abrir pugotiai.exe compilado com cargo build --release (1x)  
**Motivo:** cargo build --release --bin pugotiai sem custom-protocol aponta o WebView para devUrl 127.0.0.1:1420  
**Correção:** Usar npm.cmd run tauri -- build --no-bundle (ou --features tauri/custom-protocol apos npm.cmd run build) para embutir dist/  
**Certo:** `npm.cmd run tauri -- build --no-bundle`  

### vite

#### S-2654

**Erro:** Svelte SSR via Vite: contexto nulo em push_element ao acessar context.function (2x)  
**Motivo:** Carregar render diretamente pelo Node e o componente pelo Vite pode criar duas instâncias do runtime Svelte com contextos separados.  
**Correção:** Carregue svelte/server e o componente com o mesmo servidor Vite via ssrLoadModule.  
**Errado:** `import { render } from 'svelte/server' com componente via ssrLoadModule`  
**Certo:** `const { render } = await server.ssrLoadModule('svelte/server')`  
**Conceito:** [G-182c](#g-182c)

### zsh

#### S-e184

**Erro:** command not found: <comando inteiro guardado numa variável> (2x)  
**Motivo:** zsh não faz word splitting de $VAR sem aspas: a string inteira vira o nome do comando  
**Correção:** use função, array (S=(python3 x.py); $S) ou ${=S}  
**Errado:** `S="python3 x.py"; $S arg`  
**Certo:** `S(){ python3 x.py "$@"; }; S arg`  
**Conceito:** [G-95b4](#g-95b4)

## Linguagem

### bash

#### L-2616

**Erro:** comando com dois heredocs ligados por || abriu o Python interativo e travou até o tempo limite (1x)  
**Motivo:** o corpo do primeiro heredoc ficou vazio e o interpretador entrou em modo interativo, sem fim de entrada  
**Correção:** gravar o script em arquivo e chamar só py -3, com timeout e </dev/null  
**Errado:** `python3 - <<'A' || py -3 - <<'B'`  
**Certo:** `py -3 script.py </dev/null`  

### javascript

#### L-3890

**Erro:** SyntaxError: Cannot use import statement outside a module (1x)  
**Motivo:** Node trata .js como CommonJS quando o package.json não tem "type": "module"  
**Correção:** adicione "type": "module" ao package.json, renomeie para .mjs ou use require()  
**Errado:** `import x from 'y' em arquivo .js CommonJS`  
**Certo:** `"type": "module" no package.json`  
**Conceito:** [G-182c](#g-182c)

### powershell

#### L-bec1

**Erro:** Node.js v26.15.0 (1x)  
**Motivo:** Escape por barra invertida não protege aspas em strings PowerShell.  
**Correção:** Use here-string de aspas simples para trechos JavaScript contendo aspas.  
**Errado:** `$d=Join-Path $env:TEMP 'pugotiai-pastas-stage2'; $p=Join-Path $d 'ui-test.mjs'; $s=[IO.File]::ReadAllText($p)
$s=$s.Replace("conv('d','Outra conversa','a')]", "conv('d','Outra conversa','a'), ...Array`  
**Certo:** `$trecho = @'
comando contendo aspas
'@`  

### python

#### L-7aea

**Erro:** cmp: /tmp/tmp.oMoCNtcOPq/antes-rastreio.png: No such file or directory (1x)  
**Motivo:** Operador % de formatação em texto com JS que contém % literal  
**Correção:** Usar replace com marcador em vez de %  
**Errado:** `cd ~/IA/Aimtrainer; T=$(mktemp -d); echo $T; mkdir $T/antes $T/depois; git archive HEAD | tar -x -C $T/antes; cp -r index.html estilo.css js $T/depois
for v in antes depois; do for m in gridshot gridf`  
**Certo:** `texto.replace('MODO', m)`  

#### L-e5cb

**Erro:** ModuleNotFoundError: No module named fitz (1x)  
**Motivo:** PyMuPDF ausente no interpretador ativo  
**Correção:** Instalar pymupdf em venv isolado e importar pymupdf  
**Errado:** `pdftotext -layout -f 47 -l 48 '/mnt/pugotilab/Read/RPG/Naruto/Naruto-RPG-Livro.pdf' - | head -155; python3 - <<'PY'
import fitz
p=fitz.open('/mnt/pugotilab/Read/RPG/Naruto/Naruto-RPG-Livro.pdf')[46]
f`  
**Certo:** `python3 -m venv /tmp/ambiente; /tmp/ambiente/bin/pip install pymupdf`  
**Conceito:** [G-fbec](#g-fbec)

#### L-fbbf

**Erro:** SyntaxError: f-string: expecting '}' (aspas iguais dentro da f-string) (1x)  
**Motivo:** Antes do Python 3.12 a f-string não pode reutilizar o mesmo tipo de aspas dentro das chaves  
**Correção:** use o outro tipo de aspas dentro das chaves ou extraia para variável  
**Errado:** `f"{d["k"]}"`  
**Certo:** `f"{d['k']}"`  
**Conceito:** [G-4d70](#g-4d70)

### rust

#### L-2322

**Erro:** E0502 ao modificar um valor entre duas chamadas de uma closure de leitura (1x)  
**Motivo:** Sem anotação na referência da closure o empréstimo imutável pode abranger ambas as chamadas.  
**Correção:** Se a closure devolve dados próprios, explicite o parâmetro como referência para aceitar um empréstimo por chamada.  
**Errado:** `let read = |v| parse(v);`  
**Certo:** `let read = |v: &Value| parse(v);`  
**Conceito:** [G-9d52](#g-9d52)

#### L-3c87

**Erro:** #[implement] da crate windows: could not find windows_core in the list of imported crates (1x)  
**Motivo:** o código gerado pela macro usa ::windows_core:: pelo nome, e a crate só estava como dependência indireta  
**Correção:** declarar windows-core no Cargo.toml com a mesma versão menor da windows  
**Errado:** `windows = { version = "0.62", features = [...] }`  
**Certo:** `windows-core = "0.62" junto com windows = "0.62"`  
**Conceito:** [G-fbec](#g-fbec)

#### L-9292

**Erro:** error: could not compile `pugotiai` (lib test) due to 1 previous error (1x)  
**Motivo:** char::encode_utf16 retorna &mut [u16], incompatível com padrão for &unit  
**Correção:** Usar for &mut unit ou .iter().copied() ao iterar encode_utf16  
**Errado:** `$env:CARGO_TARGET_DIR = "C:\Users\egsdw\IA\PugotiAI\src-tauri\target-fila"; $env:LIBCLANG_PATH = "$env:APPDATA\Python\Python313\site-packages\clang\native"; $cmakeDir = "C:\Program Files (x86)\Microso`  
**Certo:** `for &mut unit in ch.encode_utf16(&mut buf) { ... }`  
