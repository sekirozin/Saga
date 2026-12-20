---
name: saga
description: Memória de erros de terminal, ferramentas de agentes (edição, patch) e código (sintaxe/semântica). Use quando uma ferramenta, comando ou código falhar ou a Saga avisar; busque, corrija e registre.
---

# Saga

Grafo em `~/IA/Saga` (repo `sekirozin/Saga`). Não leia os dados nem o `GRAFO.md`: use o script, que devolve só o que importa. No Windows troque `python3 ~` por `py -3 $HOME`.

## Escopos

- **geral** (`G-`): conceito que vale em qualquer sistema/linguagem, com os nomes de cada um em `--equivalente alvo=forma` (ex.: encadear comandos, aspas, caminhos, codificação).
- **sistema** (`S-`): falha num SO, shell, IDE ou ferramenta do agente (`--alvo` powershell, cmd, bash, zsh, fish, ssh, vscode, git, docker, antigravity, codex, claude...).
- **linguagem** (`L-`): gramática ou semântica de uma linguagem (`--alvo` python, javascript, typescript, c, cpp, csharp, java, rust, go...).

Sistema e linguagem devem se ligar (`--liga G-id`) a um conceito geral: é isso que forma o grafo.

## Fluxo

1. **Errou?** Se o hook não trouxe nada: `python3 ~/IA/Saga/saga.py buscar "<trecho do erro>" --comando "<comando ou nome da ferramenta>"`. Para erros de edição, informe o nome (ex.: `edit_file`, `apply_patch`, `Edit`).
2. **Conhecido** → aplique a correção mostrada. Ao resolver, reforce com o mesmo `registrar` (conta +1).
3. **Novo** → corrija pela causa. Depois registre (o hook guarda o último erro; `--ultimo` o reaproveita):
   ```
   python3 ~/IA/Saga/saga.py registrar --ultimo --escopo sistema --alvo powershell \
     --erro "'&&' não é separador válido" --motivo "PS 5.1 não tem &&" \
     --correcao "use ; if ($?) { ... } ou pwsh 7" --errado "a && b" --certo "a; if ($?) { b }" \
     --sinal "token '&&' is not a valid" --liga G-xxxx [--previne "regex do comando errado"]
   ```
   Sem conceito geral adequado, crie-o antes (`--escopo geral --erro "<conceito>" --equivalente bash='...'`).
   `--previne` faz o hook bloquear o comando errado antes de rodar (o hook PreToolUse só fica ligado enquanto existir alguma regra dessas): use só com regex bem específica.
4. Registrar já faz commit + push. Sem rede: `--local` e depois `saga.py sincronizar`.

Não registre: erro de lógica do projeto, teste que falhou por regra de negócio, `grep` sem resultado, rede fora do ar. Registre erros reutilizáveis de ferramenta, como âncora de edição divergente, usando mensagens e exemplos genéricos sem conteúdo privado do arquivo.

## Manutenção (auto-reinvenção)

`saga.py revisar` lista nós incompletos, duplicatas e padrões a promover para geral; resolva com `editar <id> <campo> <valor>`, `ligar <id> <G-id>`, `fundir <A> <B>` ou `editar <id> arquivado sim`. Melhorias no próprio fluxo: edite este `SKILL.md` no repo e rode `saga.py sincronizar` (reinstala a skill). Outros: `mostrar <id>`, `stats`, `grafo`.
