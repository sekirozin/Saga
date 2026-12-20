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
- Hook `PostToolUseFailure` (Bash/PowerShell): quando um comando falha, injeta só a correção conhecida, ou um lembrete de uma linha para registrar o erro novo.
- Hook `PreToolUse`: bloqueia antes de rodar um comando que bate com um padrão `previne` já aprendido. Como roda antes de **todo** comando (~165 ms), a Saga só o liga enquanto existir pelo menos uma regra `previne`, e o desliga sozinha quando não houver nenhuma.

## Instalar

```sh
git clone https://github.com/sekirozin/Saga ~/IA/Saga
python3 ~/IA/Saga/saga.py instalar      # Windows: py -3 $HOME/IA/Saga/saga.py instalar
```

Copia o `SKILL.md` para `~/.claude/skills/saga` (e Codex/Gemini/agents, se existirem) e adiciona os hooks em `~/.claude/settings.json`.

## Dados

`dados/{geral,sistema,linguagem}.jsonl`, um nó por linha, com `merge=union` no git para que várias máquinas registrem ao mesmo tempo sem conflito. Cada registro faz commit, `pull --rebase` e push.

Desligar os hooks numa sessão: `SAGA_OFF=1`. Liberar um comando bloqueado por engano: acrescente `# saga:ok` ao comando.

## Testes

```sh
python3 -m unittest discover -s tests
```
