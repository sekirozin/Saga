# Saga

Skill para agentes (Claude Code, Codex, Antigravity/Gemini) que aprende com os próprios erros de terminal, ferramentas de edição e código.

Cada erro vira um nó com **erro, escopo, alvo, motivo e correção**, em três escopos:

| Escopo | Prefixo | O que guarda |
|---|---|---|
| Geral | `G-` | Conceitos universais e o nome deles em cada sistema/linguagem (`equivalentes`) |
| Sistema | `S-` | Erros de SO, shell, IDE ou ferramenta do agente (PowerShell, Bash, SSH, Antigravity, Codex, Claude…) |
| Linguagem | `L-` | Erros de gramática/semântica de uma linguagem (Python, JS, C#, Rust…) |

Nós de sistema e linguagem se ligam aos conceitos gerais. A visão navegável está em [GRAFO.md](GRAFO.md) (gerado).

## Como economiza tokens

- O agente nunca lê o banco: `saga.py buscar` devolve no máximo 3 nós curtos.
- Hook `PostToolUseFailure` no Claude Code (Bash/PowerShell/Edit/MultiEdit/Write) e `PostToolUse` no Codex (Bash/apply_patch) e Antigravity (run_command/edit_file/write_file): identifica a falha e injeta a correção ou um lembrete. No Codex, se a saída não incluir o código de retorno, a Saga procura linhas típicas de diagnóstico.
- Codex e Antigravity chamam o hook após comandos e edições. Saídas sem diagnóstico ou com sucesso explícito são ignoradas sem consultar o grafo. Na edição, o diagnóstico é consultado pelo nome da ferramenta, sem armazenar o conteúdo dos argumentos de edição.
- Quando o Codex envia só texto com aparência de erro, a Saga confere o resultado da mesma chamada no trecho final do histórico. Consultas ao grafo podem imprimir erros antigos, inclusive em pipes interrompidos. O hook filtra essas linhas e usa o comando apenas para identificar o ambiente.
- Ao registrar com `--ultimo`, o diagnóstico principal tem prioridade sobre rodapés de versão e resumos de compilação. Use `--erro` para informar uma descrição mais precisa.
- No Claude Code, o hook de falha também cobre `Read`, `Grep` e `Glob`. No Codex a leitura é um comando de terminal, inclusive com as mensagens do Windows em português.
- No Antigravity, `PreInvocation` recupera erros nativos de ferramentas de edição e leitura (`read_file` etc.) no final do transcript, quando o `PostToolUse` não entrega o diagnóstico ao modelo. A mensagem é injetada uma vez por erro.
- No Codex, `Stop` recupera falhas de terminal e edição do turno quando o modo de código não entrega o diagnóstico em `PostToolUse`. Mostra no máximo a última falha de cada tipo, sem repetir orientações já injetadas, em uma única continuação. Uma edição bem-sucedida ou a reexecução bem-sucedida do mesmo comando limpa a respectiva falha.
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
