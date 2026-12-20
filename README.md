# Saga

Skill para agentes (Claude Code, Codex, Antigravity/Gemini) que aprende com os próprios erros de terminal e de código e não os repete.

Cada erro vira um nó com **erro, escopo, alvo, motivo e correção**, em três escopos:

| Escopo | Prefixo | O que guarda |
|---|---|---|
| Geral | `G-` | Conceitos universais e o nome deles em cada sistema/linguagem (`equivalentes`) |
| Sistema | `S-` | Erros que só acontecem num SO, shell ou IDE (PowerShell, CMD, Bash, fish, SSH, VS Code…) |
| Linguagem | `L-` | Erros de gramática/semântica de uma linguagem (Python, JS, C#, Rust…) |

Nós de sistema e linguagem se ligam aos conceitos gerais. A visão navegável está em [GRAFO.md](GRAFO.md) (gerado).

## Como economiza tokens

- O agente nunca lê o banco: `saga.py buscar` devolve no máximo 3 nós curtos.
- Hook `PostToolUseFailure` no Claude Code (Bash/PowerShell) e `PostToolUse` no Codex e Antigravity: identifica a falha e injeta só a correção conhecida, ou um lembrete para registrar o erro novo. No Codex, se a saída não incluir o código de retorno, a Saga procura linhas típicas de diagnóstico.
- Codex e Antigravity chamam o hook após cada comando. Saídas sem diagnóstico ou com sucesso explícito são ignoradas sem consultar o grafo.
- Hook `PreToolUse`: bloqueia antes de rodar um comando que bate com um padrão `previne` já aprendido. Como roda antes de **todo** comando (~165 ms), a Saga só o liga enquanto existir pelo menos uma regra `previne`, e o desliga sozinha quando não houver nenhuma.

## Instalar

```sh
git clone https://github.com/sekirozin/Saga ~/IA/Saga
python3 ~/IA/Saga/saga.py instalar      # Windows: py -3 $HOME/IA/Saga/saga.py instalar
```

Copia o `SKILL.md` para `~/.claude/skills/saga` (e Codex/Gemini/agents, se existirem) e adiciona os hooks de cada cliente instalado:

- Claude Code: `~/.claude/settings.json`.
- Codex: `~/.codex/hooks.json`. Revise e confie nos hooks Saga em `/hooks` quando um novo hook aparecer.
- Antigravity (CLI/App): `~/.gemini/config/hooks.json`, preservando os demais hooks.

Abra uma nova sessão após a instalação. Todos reutilizam o mesmo grafo.

## Dados

`dados/{geral,sistema,linguagem}.jsonl`, um nó por linha, com `merge=union` no git para que várias máquinas registrem ao mesmo tempo sem conflito. Cada registro faz commit, `pull --rebase` e push.

Desligar os hooks numa sessão: `SAGA_OFF=1`. Liberar um comando bloqueado por engano: acrescente `# saga:ok` ao comando.

## Testes

```sh
python3 -m unittest discover -s tests
```
