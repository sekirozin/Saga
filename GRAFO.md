# Grafo da Saga

Gerado por `saga.py grafo` — não editar à mão.

12 nós. Conceitos gerais (G) e os erros de sistema (S) e linguagem (L) ligados a eles.

## Geral

### G-4d70 · Aspas aninhadas e escape de caracteres

Cada shell/linguagem tem regra própria para aspas dentro de aspas
- **bash:** `aspas simples não expandem; ' dentro de '...' vira '\''`
- **cmd:** `^ escapa; "" dentro de aspas`
- **powershell:** `'' dentro de aspas simples; crase escapa em aspas duplas`
- **python:** `use aspas diferentes da externa`
- ↳ [L-fbbf](#l-fbbf) linguagem/python: SyntaxError: f-string: expecting '}' (aspas iguais dentro da f-string)

### G-e5ec · Definir variável de ambiente

Sintaxe de atribuição/exportação muda por shell
- **bash/zsh:** `export VAR=v`
- **cmd:** `set VAR=v`
- **fish:** `set -gx VAR v`
- **powershell:** `$env:VAR = 'v'`
- ↳ [S-a0e8](#s-a0e8) sistema/fish: fish: Unsupported use of '='. In fish, please use 'set VAR value'

### G-38e5 · Encadear comandos (o 2º só roda se o 1º der certo)

Cada shell tem seu operador de encadeamento condicional
- **bash/zsh:** `a && b`
- **cmd:** `a && b`
- **fish:** `a; and b (ou a && b no fish 3+)`
- **powershell5:** `a; if ($?) { b }`
- **pwsh7:** `a && b`
- ↳ [S-ae51](#s-ae51) sistema/powershell: The token '&&' is not a valid statement separator in this version

### G-95b4 · Expansão e divisão de palavras de variáveis

Shells divergem sobre dividir $VAR em várias palavras
- **bash:** `$VAR sem aspas divide em palavras`
- **fish:** `listas: set cmd a b; $cmd`
- **powershell:** `& $cmd @args`
- **zsh:** `$VAR não divide; use ${=VAR}, array ou função`
- ↳ [S-e184](#s-e184) sistema/zsh: command not found: <comando inteiro guardado numa variável>

### G-a990 · Invocar o interpretador Python

O nome do executável muda por SO e ambiente
- **linux/mac:** `python3`
- **venv:** `.venv/bin/python | .venv\Scripts\python.exe`
- **windows:** `py -3`
- ↳ [S-61c0](#s-61c0) sistema/powershell: python3 não é reconhecido / abre a Microsoft Store (exit 9009)

### G-182c · Sistema de módulos (import/export)

O carregador precisa saber o formato do módulo
- **javascript-cjs:** `const x = require('y')`
- **javascript-esm:** `import x from 'y' (type: module ou .mjs)`
- **python:** `import pkg (precisa estar no sys.path)`
- ↳ [L-3890](#l-3890) linguagem/javascript: SyntaxError: Cannot use import statement outside a module

## Sistema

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

#### S-ae51

**Erro:** The token '&&' is not a valid statement separator in this version (1x)  
**Motivo:** Windows PowerShell 5.1 não tem operadores de cadeia (&&, ||); só o PowerShell 7+  
**Correção:** use 'a; if ($?) { b }' ou rode em pwsh 7  
**Errado:** `a && b`  
**Certo:** `a; if ($?) { b }`  
**Conceito:** [G-38e5](#g-38e5)

### zsh

#### S-e184

**Erro:** command not found: <comando inteiro guardado numa variável> (1x)  
**Motivo:** zsh não faz word splitting de $VAR sem aspas: a string inteira vira o nome do comando  
**Correção:** use função, array (S=(python3 x.py); $S) ou ${=S}  
**Errado:** `S="python3 x.py"; $S arg`  
**Certo:** `S(){ python3 x.py "$@"; }; S arg`  
**Conceito:** [G-95b4](#g-95b4)

## Linguagem

### javascript

#### L-3890

**Erro:** SyntaxError: Cannot use import statement outside a module (1x)  
**Motivo:** Node trata .js como CommonJS quando o package.json não tem "type": "module"  
**Correção:** adicione "type": "module" ao package.json, renomeie para .mjs ou use require()  
**Errado:** `import x from 'y' em arquivo .js CommonJS`  
**Certo:** `"type": "module" no package.json`  
**Conceito:** [G-182c](#g-182c)

### python

#### L-fbbf

**Erro:** SyntaxError: f-string: expecting '}' (aspas iguais dentro da f-string) (1x)  
**Motivo:** Antes do Python 3.12 a f-string não pode reutilizar o mesmo tipo de aspas dentro das chaves  
**Correção:** use o outro tipo de aspas dentro das chaves ou extraia para variável  
**Errado:** `f"{d["k"]}"`  
**Certo:** `f"{d['k']}"`  
**Conceito:** [G-4d70](#g-4d70)
