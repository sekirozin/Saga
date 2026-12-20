#!/usr/bin/env python3
"""Saga: grafo de erros que aprende com as próprias falhas.

Escopos: geral (G-), sistema (S-), linguagem (L-). Cada nó guarda erro, escopo,
alvo, motivo e correção; nós de sistema/linguagem ligam-se a conceitos gerais.
Dados em dados/<escopo>.jsonl (uma linha por nó, merge=union no git).
"""
import hashlib, json, os, re, subprocess, sys, unicodedata
from datetime import date
from pathlib import Path

RAIZ = Path(os.environ.get("SAGA_HOME") or Path(__file__).resolve().parent)
DADOS = RAIZ / "dados"
ESCOPOS = {"geral": "G", "sistema": "S", "linguagem": "L"}
ESTADO = Path(os.environ.get("SAGA_ESTADO") or Path.home() / ".cache" / "saga")
MARCA_OK = "saga:ok"  # comentário no comando que desliga o bloqueio preventivo

# Sinais de que a falha é de gramática/semântica/comando (vale aprender).
SINAIS_APRENDER = re.compile(
    r"syntax|parse|unexpected|not recognized|não é reconhecido|command not found|comando não encontrado|"
    r"unknown (option|command|argument)|unrecognized|invalid (option|argument|syntax)|opção inválida|"
    r"traceback|error\[e\d+|error cs\d+|error ts\d+|\berror:|typeerror|nameerror|attributeerror|"
    r"importerror|modulenotfound|referenceerror|cannot find|not found|undefined|no such|"
    r"is not a valid|not supported|expected|usage:|uso:|panic|exception", re.I)

# O Codex pode enviar apenas stdout/stderr, sem o status do processo.
# Exige uma linha de diagnóstico para evitar consultas em saídas comuns.
DIAGNOSTICO = re.compile(
    r"^(?:Traceback \(most recent call last\):|\s*(?:[\w.]*Error|\w*Exception):|"
    r"\s*(?:fatal |syntax )?error(?:\s+[A-Z]*\d+|\[E\d+\])?:|"
    r"[^\n]+:\s*(?:command not found|not found|no such file|unknown (?:option|command|argument)|"
    r"unrecognized (?:option|argument)|invalid (?:option|argument|syntax)|syntax error|unexpected token)\b|"
    r"\s*The token .+ is not a valid statement separator|\s*ParserError:|\s*panic:)", re.I | re.M)
STATUS_COMANDO = re.compile(
    r"^(?:Process exited with code|Command exited with code|Exit code)\s+(-?\d+)\b", re.I)

# Programa -> alvo (para detectar o contexto do comando).
PROGRAMAS = {
    "python": "python", "python3": "python", "py": "python", "pip": "python", "pip3": "python", "pytest": "python",
    "node": "javascript", "npm": "javascript", "npx": "javascript", "deno": "javascript", "bun": "javascript",
    "tsc": "typescript", "ts-node": "typescript", "cargo": "rust", "rustc": "rust", "go": "go",
    "gcc": "c", "cc": "c", "clang": "c", "make": "c", "g++": "cpp", "clang++": "cpp",
    "javac": "java", "java": "java", "mvn": "java", "gradle": "java", "dotnet": "csharp", "csc": "csharp",
    "pwsh": "powershell", "powershell": "powershell", "powershell.exe": "powershell", "cmd": "cmd", "cmd.exe": "cmd",
    "ssh": "ssh", "scp": "ssh", "rsync": "ssh", "git": "git", "docker": "docker", "fish": "fish",
    "sed": "bash", "awk": "bash", "find": "bash", "grep": "bash", "xargs": "bash",
}


def hoje():
    return date.today().isoformat()


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return t


def tokens(t):
    return set(re.findall(r"[a-z_][a-z0-9_\-]{2,}|&&|\|\||::|\$\(", norm(t))) - {
        "the", "and", "for", "not", "error", "erro", "com", "que", "uma", "para", "line", "linha", "file"}


# ---------------------------------------------------------------- armazenamento
def carregar():
    nos = {}
    for esc in ESCOPOS:
        f = DADOS / f"{esc}.jsonl"
        if not f.exists():
            continue
        for linha in f.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                n = json.loads(linha)
                nos[n["id"]] = n  # última versão de um id vence (merge union + edições)
    return nos


def salvar(nos):
    DADOS.mkdir(parents=True, exist_ok=True)
    for esc in ESCOPOS:
        sel = sorted((n for n in nos.values() if n["escopo"] == esc), key=lambda n: n["id"])
        (DADOS / f"{esc}.jsonl").write_text(
            "".join(json.dumps(n, ensure_ascii=False, sort_keys=True) + "\n" for n in sel), encoding="utf-8")


def novo_id(escopo, alvo, erro, nos):
    base = hashlib.sha1(f"{alvo}|{norm(erro)}".encode()).hexdigest()
    for i in range(4, 41):
        nid = f"{ESCOPOS[escopo]}-{base[:i]}"
        if nid not in nos:
            return nid
    raise SystemExit("colisão de id")


# ---------------------------------------------------------------- busca
def detectar_alvos(comando, ferramenta="Bash"):
    alvos = {"powershell"} if ferramenta.lower().startswith("powershell") else {"bash", "zsh", "sh"}
    for palavra in re.findall(r"(?:^|[\s;|&(])([\w.+\-]+)", comando or ""):
        p = palavra.lower()
        if p in PROGRAMAS:
            alvos.add(PROGRAMAS[p])
        ext = re.search(r"\.(py|js|mjs|ts|rs|go|c|cpp|java|cs|ps1|sh)$", p)
        if ext:
            alvos.add({"py": "python", "js": "javascript", "mjs": "javascript", "ts": "typescript", "rs": "rust",
                       "go": "go", "c": "c", "cpp": "cpp", "java": "java", "cs": "csharp", "ps1": "powershell",
                       "sh": "bash"}[ext.group(1)])
    return alvos


def pontuar(n, texto, toks, alvos):
    s = 0.0
    for sinal in n.get("sinal", []):
        try:
            if re.search(sinal, texto, re.I):
                s += 10
        except re.error:
            if norm(sinal) in norm(texto):
                s += 10
    base = tokens(" ".join([n.get("erro", ""), " ".join(n.get("tags", []))]))
    if base and toks:
        s += 6 * len(base & toks) / len(base)
    if alvos and n.get("alvo") in alvos:
        s += 2
    return s


def buscar(texto, alvos=None, limite=3, minimo=4.0, nos=None):
    nos = nos if nos is not None else carregar()
    toks = tokens(texto)
    res = []
    for n in nos.values():
        if n.get("arquivado"):
            continue
        sc = pontuar(n, texto, toks, alvos or set())
        if sc >= minimo:
            res.append((sc, n.get("vezes", 1), n))
    res.sort(key=lambda r: (-r[0], -r[1]))
    return [r[2] for r in res[:limite]]


def formatar(n, nos, curto=False):
    l = [f"[{n['id']}] {n['escopo']}/{n.get('alvo', '*')} · {n.get('vezes', 1)}x — {n['erro']}"]
    if n.get("motivo") and not curto:
        l.append(f"  motivo: {n['motivo']}")
    if n.get("correcao"):
        l.append(f"  correção: {n['correcao']}")
    if n.get("errado") or n.get("certo"):
        l.append(f"  ✗ {n.get('errado', '?')}  →  ✓ {n.get('certo', '?')}")
    if n.get("equivalentes"):
        l.append("  equivalentes: " + " | ".join(f"{k}: {v}" for k, v in sorted(n["equivalentes"].items())))
    for lid in n.get("liga", []):
        g = nos.get(lid)
        if g:
            eq = g.get("equivalentes", {})
            extra = (" — " + " | ".join(f"{k}: {v}" for k, v in sorted(eq.items()))) if eq and not curto else ""
            l.append(f"  ↳ {g['id']} {g['erro']}{extra}")
    return "\n".join(l)


# ---------------------------------------------------------------- comandos
def cmd_buscar(a):
    nos = carregar()
    alvos = set(a.alvo) if a.alvo else (detectar_alvos(a.comando) if a.comando else set())
    hits = buscar(" ".join(a.texto) + " " + (a.comando or ""), alvos, a.limite, nos=nos)
    print("\n".join(formatar(n, nos) for n in hits) if hits else "saga: nada registrado para isso")


def ler_ultimo():
    f = ESTADO / "ultimo.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def similar(a, b):
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / max(1, len(ta | tb))


def cmd_registrar(a):
    nos = carregar()
    esc = a.escopo
    alvo = "*" if esc == "geral" else (a.alvo or "").lower()
    if esc != "geral" and not alvo:
        raise SystemExit("sistema/linguagem exigem --alvo (ex.: powershell, bash, python)")
    ult = ler_ultimo() if a.ultimo else {}
    erro = a.erro or (ult.get("erro", "").splitlines() or [""])[-1][:160]
    if not erro:
        raise SystemExit("faltou --erro")
    for lid in a.liga or []:
        if lid not in nos:
            raise SystemExit(f"--liga {lid}: nó inexistente")
    equivalentes = dict(e.split("=", 1) for e in (a.equivalente or []))
    # mesmo erro já registrado? reforça em vez de duplicar
    for n in nos.values():
        if n["escopo"] == esc and n.get("alvo") == alvo and (
                similar(n["erro"], erro) >= 0.6 or set(a.sinal or []) & set(n.get("sinal", []))):
            n["vezes"] = n.get("vezes", 1) + 1
            n["visto"] = hoje()
            for campo, val in [("motivo", a.motivo), ("correcao", a.correcao), ("errado", a.errado),
                               ("certo", a.certo), ("previne", a.previne)]:
                if val and not n.get(campo):
                    n[campo] = val
            n["sinal"] = sorted(set(n.get("sinal", [])) | set(a.sinal or []))
            n["liga"] = sorted(set(n.get("liga", [])) | set(a.liga or []))
            n.setdefault("equivalentes", {}).update(equivalentes) if equivalentes else None
            salvar(nos)
            print(f"saga: reforçado {n['id']} ({n['vezes']}x)")
            return finalizar(a, f"reforça {n['id']}")
    n = {"id": novo_id(esc, alvo, erro, nos), "escopo": esc, "alvo": alvo, "erro": erro,
         "motivo": a.motivo or "", "correcao": a.correcao or "", "vezes": 1, "criado": hoje(), "visto": hoje()}
    for campo, val in [("errado", a.errado), ("certo", a.certo), ("previne", a.previne)]:
        if val:
            n[campo] = val
    if a.sinal:
        n["sinal"] = sorted(set(a.sinal))
    if a.liga:
        n["liga"] = sorted(set(a.liga))
    if a.tags:
        n["tags"] = sorted(set(a.tags))
    if equivalentes:
        n["equivalentes"] = equivalentes
    if ult.get("comando") and not n.get("errado"):
        n["errado"] = ult["comando"][:200]
    if a.previne:
        re.compile(a.previne)
    nos[n["id"]] = n
    salvar(nos)
    print(f"saga: novo {n['id']} [{esc}/{alvo}] {erro}")
    if esc != "geral" and not a.liga:
        sug = [g for g in buscar(erro + " " + (a.motivo or ""), None, 2, 2.0, nos) if g["escopo"] == "geral"]
        if sug:
            print("  sugestão de ligação: " + ", ".join(f"{g['id']} ({g['erro']})" for g in sug)
                  + f" → saga.py ligar {n['id']} <G-id>")
    finalizar(a, f"+{n['id']} {esc}/{alvo}: {erro[:60]}")


def cmd_ligar(a):
    nos = carregar()
    for i in (a.de, *a.para):
        if i not in nos:
            raise SystemExit(f"{i}: inexistente")
    nos[a.de]["liga"] = sorted(set(nos[a.de].get("liga", [])) | set(a.para))
    salvar(nos)
    print(f"saga: {a.de} → {', '.join(a.para)}")
    finalizar(a, f"liga {a.de} → {','.join(a.para)}")


def cmd_editar(a):
    nos = carregar()
    n = nos.get(a.id) or sys.exit(f"{a.id}: inexistente")
    if a.campo in ("sinal", "liga", "tags"):
        n[a.campo] = [v for v in a.valor.split(",") if v]
    elif a.campo == "equivalentes":
        n.setdefault("equivalentes", {}).update(dict(e.split("=", 1) for e in a.valor.split(";") if "=" in e))
    elif a.campo == "arquivado":
        n["arquivado"] = a.valor.lower() in ("1", "sim", "true")
    else:
        n[a.campo] = a.valor
    n["visto"] = hoje()
    salvar(nos)
    print(f"saga: {a.id}.{a.campo} atualizado")
    finalizar(a, f"edita {a.id}.{a.campo}")


def cmd_fundir(a):
    """Funde B em A (B some; ligações que apontavam para B passam a A)."""
    nos = carregar()
    A, B = nos.get(a.a), nos.get(a.b)
    if not A or not B:
        raise SystemExit("id inexistente")
    A["vezes"] = A.get("vezes", 1) + B.get("vezes", 1)
    for c in ("sinal", "liga", "tags"):
        v = sorted((set(A.get(c, [])) | set(B.get(c, []))) - {A["id"], B["id"]})
        if v:
            A[c] = v
    for c in ("motivo", "correcao", "errado", "certo", "previne"):
        if B.get(c) and not A.get(c):
            A[c] = B[c]
    if B.get("equivalentes"):
        A["equivalentes"] = {**B["equivalentes"], **A.get("equivalentes", {})}
    del nos[B["id"]]
    for n in nos.values():
        if B["id"] in n.get("liga", []):
            n["liga"] = sorted((set(n["liga"]) - {B["id"]}) | ({A["id"]} - {n["id"]}))
    salvar(nos)
    print(f"saga: {B['id']} fundido em {A['id']}")
    finalizar(a, f"funde {B['id']} em {A['id']}")


def cmd_mostrar(a):
    nos = carregar()
    for i in a.ids:
        n = nos.get(i)
        print(formatar(n, nos) if n else f"{i}: inexistente")
        filhos = [m["id"] for m in nos.values() if i in m.get("liga", [])]
        if n and filhos:
            print("  ← " + ", ".join(sorted(filhos)))


def cmd_revisar(a):
    """Aponta o que melhorar: sem ligação, sem motivo, duplicatas prováveis, promoções a geral."""
    nos = carregar()
    vivos = [n for n in nos.values() if not n.get("arquivado")]
    for n in vivos:
        req = ("motivo", "equivalentes") if n["escopo"] == "geral" else ("motivo", "correcao")
        falta = [c for c in req if not n.get(c)]
        if n["escopo"] != "geral" and not n.get("liga"):
            falta.append("liga")
        if not n.get("sinal") and n["escopo"] != "geral":
            falta.append("sinal")
        if falta:
            print(f"incompleto {n['id']} ({n['erro'][:50]}): falta {', '.join(falta)}")
    for i, x in enumerate(vivos):
        for y in vivos[i + 1:]:
            if x["escopo"] == y["escopo"] and x.get("alvo") == y.get("alvo") and similar(x["erro"], y["erro"]) >= 0.5:
                print(f"duplicata? {x['id']} ~ {y['id']} → saga.py fundir {x['id']} {y['id']}")
    sem_geral = {}
    for n in vivos:
        if n["escopo"] != "geral" and not n.get("liga"):
            for t in tokens(n["erro"]):
                sem_geral.setdefault(t, set()).add(n.get("alvo"))
    for t, alvos in sorted(sem_geral.items()):
        if len(alvos) >= 2:
            print(f"promover? '{t}' aparece em {', '.join(sorted(alvos))} sem conceito geral")


def cmd_stats(_a):
    nos = carregar()
    por = {}
    for n in nos.values():
        por.setdefault((n["escopo"], n.get("alvo", "*")), 0)
        por[(n["escopo"], n.get("alvo", "*"))] += 1
    print(f"saga: {len(nos)} nós · " + " · ".join(f"{e}/{al}: {q}" for (e, al), q in sorted(por.items())))
    top = sorted(nos.values(), key=lambda n: -n.get("vezes", 1))[:5]
    for n in top:
        print(f"  {n.get('vezes', 1)}x {n['id']} {n['erro'][:70]}")


# ---------------------------------------------------------------- GRAFO.md e git
def gerar_grafo(nos):
    lin = ["# Grafo da Saga", "", "Gerado por `saga.py grafo` — não editar à mão.", "",
           f"{len(nos)} nós. Conceitos gerais (G) e os erros de sistema (S) e linguagem (L) ligados a eles.", ""]
    filhos = {}
    for n in nos.values():
        for g in n.get("liga", []):
            filhos.setdefault(g, []).append(n)
    lin.append("## Geral")
    for g in sorted((n for n in nos.values() if n["escopo"] == "geral"), key=lambda n: n["erro"].lower()):
        lin += ["", f"### {g['id']} · {g['erro']}", ""]
        if g.get("motivo"):
            lin.append(f"{g['motivo']}")
        for k, v in sorted(g.get("equivalentes", {}).items()):
            lin.append(f"- **{k}:** `{v}`")
        for f in sorted(filhos.get(g["id"], []), key=lambda n: (n["escopo"], n.get("alvo"), n["id"])):
            lin.append(f"- ↳ [{f['id']}](#{f['id'].lower()}) {f['escopo']}/{f.get('alvo')}: {f['erro']}")
    for esc in ("sistema", "linguagem"):
        lin += ["", f"## {esc.capitalize()}"]
        for alvo in sorted({n.get("alvo") for n in nos.values() if n["escopo"] == esc}):
            lin += ["", f"### {alvo}"]
            for n in sorted((n for n in nos.values() if n["escopo"] == esc and n.get("alvo") == alvo),
                            key=lambda n: -n.get("vezes", 1)):
                lin += ["", f"#### {n['id']}", "", f"**Erro:** {n['erro']} ({n.get('vezes', 1)}x)  "]
                if n.get("motivo"):
                    lin.append(f"**Motivo:** {n['motivo']}  ")
                if n.get("correcao"):
                    lin.append(f"**Correção:** {n['correcao']}  ")
                if n.get("errado"):
                    lin.append(f"**Errado:** `{n['errado']}`  ")
                if n.get("certo"):
                    lin.append(f"**Certo:** `{n['certo']}`  ")
                if n.get("liga"):
                    lin.append("**Conceito:** " + ", ".join(f"[{i}](#{i.lower()})" for i in n["liga"]))
    (RAIZ / "GRAFO.md").write_text("\n".join(lin) + "\n", encoding="utf-8")


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True, check=check)


def sincronizar(msg, push=True):
    gerar_grafo(carregar())
    if not (RAIZ / ".git").exists():
        return print("saga: sem git, só local")
    git("add", "dados", "GRAFO.md")
    if git("diff", "--cached", "--quiet", check=False).returncode:
        git("commit", "-q", "-m", f"saga: {msg}")
    if not push or os.environ.get("SAGA_SEM_PUSH"):
        return
    p = git("pull", "-q", "--rebase", check=False)
    if p.returncode:
        git("rebase", "--abort", check=False)
        return print("saga: pull falhou, commit ficou local:", p.stderr.strip()[:200])
    p = git("push", "-q", check=False)
    print("saga: sincronizado" if p.returncode == 0 else f"saga: push falhou: {p.stderr.strip()[:200]}")


def finalizar(a, msg):
    if not getattr(a, "local", False):
        sincronizar(msg)
    instalar_hooks(instalar=False)


def cmd_grafo(_a):
    gerar_grafo(carregar())
    print(f"saga: {RAIZ / 'GRAFO.md'}")


def cmd_sincronizar(a):
    sincronizar(a.mensagem or "sincroniza")
    instalar_skill(silencioso=True)
    instalar_hooks(instalar=False)


# ---------------------------------------------------------------- hooks
def hook_falha(dados):
    """PostToolUseFailure: injeta correções conhecidas; se for erro novo, lembra de registrar."""
    if dados.get("is_interrupt"):
        return None
    erro = str(dados.get("error") or "")
    comando = str((dados.get("tool_input") or {}).get("command") or "")
    ferramenta = dados.get("tool_name") or "Bash"
    alvos = detectar_alvos(comando, ferramenta)
    nos = carregar()
    hits = buscar(erro + "\n" + comando, alvos, 2, nos=nos)
    if hits:
        return "Saga — erro já conhecido, aplique a correção:\n" + "\n".join(formatar(n, nos, True) for n in hits)
    if not SINAIS_APRENDER.search(erro):
        return None
    ESTADO.mkdir(parents=True, exist_ok=True)
    (ESTADO / "ultimo.json").write_text(json.dumps(
        {"erro": erro[-800:], "comando": comando[:400], "alvos": sorted(alvos)}, ensure_ascii=False), encoding="utf-8")
    return ("Saga — erro novo. Se for de gramática/semântica/comando (não de lógica do projeto), depois de corrigir "
            "registre: `python3 ~/IA/Saga/saga.py registrar --ultimo --escopo sistema|linguagem --alvo <x> "
            "--motivo '...' --correcao '...' --certo '...' [--sinal 'regex'] [--liga G-id]`.")


def hook_previne(dados):
    """PreToolUse: bloqueia comando que bate com um padrão 'previne' já aprendido."""
    comando = str((dados.get("tool_input") or {}).get("command") or "")
    if not comando or MARCA_OK in comando:
        return None
    alvos = detectar_alvos(comando, dados.get("tool_name") or "Bash")
    for n in carregar().values():
        p = n.get("previne")
        if p and not n.get("arquivado") and n.get("alvo") in alvos | {"*"}:
            try:
                if re.search(p, comando):
                    return (f"Saga {n['id']}: {n['erro']}. {n.get('correcao', '')} "
                            f"(falso positivo? acrescente o comentário `# {MARCA_OK}` ao comando)")
            except re.error:
                continue
    return None


def erro_saida(saida):
    """Retorna o diagnóstico de uma execução com falha, se identificável."""
    if isinstance(saida, dict):
        status = saida.get("exit_code")
        texto = str(saida.get("output") or saida.get("stderr") or "")
        if status is not None:
            return texto if status != 0 else ""
        saida = texto
    if not isinstance(saida, str):
        return ""
    # No Antigravity e em alguns formatos do Codex, o status vem antes da saída.
    for linha in saida.splitlines()[:5]:
        status = STATUS_COMANDO.match(linha)
        if status:
            return saida if int(status[1]) != 0 else ""
    return saida if DIAGNOSTICO.search(saida) else ""


def adaptar_antigravity(dados):
    chamada = dados.get("toolCall") or {}
    comando = (chamada.get("args") or {}).get("CommandLine") or ""
    return {"tool_name": "PowerShell" if os.name == "nt" else "Bash",
            "tool_input": {"command": comando},
            "error": dados.get("error") or erro_saida(dados.get("result"))}


def cmd_hook(evento, agente):
    try:
        dados = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return
    if os.environ.get("SAGA_OFF"):
        if agente == "antigravity":
            print("{}")
        return
    try:
        original = dados
        if agente == "antigravity":
            dados = adaptar_antigravity(dados)
        elif agente == "codex" and evento == "falha":
            dados["error"] = erro_saida(dados.get("tool_response"))
        if agente == "codex" and os.name == "nt":
            dados["tool_name"] = "PowerShell"
        if evento == "falha":
            txt = hook_falha(dados) if dados.get("error") else None
            if not txt:
                if agente == "antigravity":
                    print("{}")
                return
            if agente == "antigravity":
                saida = original.get("result") or original.get("error") or ""
                resposta = {"overwriteResult": f"{saida}\n\n{txt}"}
            else:
                evento = "PostToolUse" if agente == "codex" else "PostToolUseFailure"
                resposta = {"hookSpecificOutput": {"hookEventName": evento, "additionalContext": txt}}
        else:
            txt = hook_previne(dados)
            if not txt:
                if agente == "antigravity":
                    print("{}")
                return
            if agente == "antigravity":
                resposta = {"decision": "deny", "reason": txt}
            else:
                resposta = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                    "permissionDecisionReason": txt}}
        print(json.dumps(resposta, ensure_ascii=False))
    except Exception as e:  # hook nunca pode quebrar a sessão
        print(f"saga hook: {e}", file=sys.stderr)


# ---------------------------------------------------------------- instalação
DESTINOS_SKILL = [".claude/skills/saga", ".codex/skills/saga", ".agents/skills/saga", ".gemini/config/skills/saga"]


def instalar_skill(silencioso=False):
    origem = RAIZ / "SKILL.md"
    for d in DESTINOS_SKILL:
        alvo = Path(os.environ.get("SAGA_SKILLS_HOME") or Path.home()) / d / "SKILL.md"
        if not alvo.parent.parent.exists():
            continue
        if not alvo.exists() or alvo.read_bytes() != origem.read_bytes():
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_bytes(origem.read_bytes())
            if not silencioso:
                print(f"skill → {alvo}")


def arquivo_settings():
    return Path(os.environ.get("SAGA_SETTINGS") or Path.home() / ".claude" / "settings.json")


def tem_hook_saga(hooks, evento):
    return any("saga.py" in h.get("command", "") for e in hooks.get(evento, []) for h in e.get("hooks", []))


def configurar_hooks(cfg, agente, instalar, quer_previne):
    s = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
    grupo = "saga" if agente == "antigravity" else "hooks"
    hooks = s.setdefault(grupo, {})
    evento_falha = "PostToolUseFailure" if agente == "claude" else "PostToolUse"
    if not instalar and not tem_hook_saga(hooks, evento_falha):
        return
    py = "py -3" if os.name == "nt" else "python3"
    script = str(RAIZ / "saga.py").replace("\\", "/")
    matcher = {"claude": "Bash|PowerShell", "codex": "^Bash$", "antigravity": "run_command"}[agente]
    opcao = "" if agente == "claude" else f" --agente {agente}"
    mudou = []
    for evento, arg, quer in ((evento_falha, "falha", True), ("PreToolUse", "previne", quer_previne)):
        tem = tem_hook_saga(hooks, evento)
        if quer and not tem:
            hooks.setdefault(evento, []).append({"matcher": matcher, "hooks": [
                {"type": "command", "command": f'{py} "{script}" hook {arg}{opcao}', "timeout": 10}]})
            mudou.append(f"+{evento}")
        elif tem and not quer:
            hooks[evento] = [e for e in hooks[evento]
                             if not any("saga.py" in h.get("command", "") for h in e.get("hooks", []))]
            if not hooks[evento]:
                del hooks[evento]
            mudou.append(f"-{evento}")
    if mudou:
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"saga: hooks {' '.join(mudou)} em {cfg}")


def instalar_hooks(instalar=True):
    """Só mantém o PreToolUse se houver regra preventiva e respeita instalações existentes."""
    casa = Path(os.environ.get("SAGA_SKILLS_HOME") or Path.home())
    codex = casa / ".codex"
    antigravity = casa / ".gemini" / "config"
    quer_previne = any(n.get("previne") and not n.get("arquivado") for n in carregar().values())
    configurar_hooks(arquivo_settings(), "claude", instalar, quer_previne)
    for pasta, agente in ((codex, "codex"), (antigravity, "antigravity")):
        if pasta.exists():
            configurar_hooks(pasta / "hooks.json", agente, instalar, quer_previne)


def cmd_instalar(_a):
    instalar_skill()
    instalar_hooks()
    print("saga: instalada")


# ---------------------------------------------------------------- CLI
def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    # Os clientes chamam este formato fixo em cada comando. Evita montar
    # todos os subparsers da CLI no caminho frequente do hook.
    if len(argv) >= 2 and argv[0] == "hook" and argv[1] in ("falha", "previne"):
        if len(argv) == 2:
            return cmd_hook(argv[1], "claude")
        if len(argv) == 4 and argv[2] == "--agente" and argv[3] in ("claude", "codex", "antigravity"):
            return cmd_hook(argv[1], argv[3])
    import argparse

    p = argparse.ArgumentParser(prog="saga.py", description=__doc__.splitlines()[0])
    sp = p.add_subparsers(dest="cmd", required=True)

    b = sp.add_parser("buscar", help="procura correções conhecidas para um erro")
    b.add_argument("texto", nargs="+")
    b.add_argument("--comando", help="comando que falhou (detecta o alvo)")
    b.add_argument("--alvo", action="append")
    b.add_argument("--limite", type=int, default=3)
    b.set_defaults(f=cmd_buscar)

    r = sp.add_parser("registrar", help="registra (ou reforça) um erro aprendido")
    r.add_argument("--escopo", required=True, choices=list(ESCOPOS))
    r.add_argument("--alvo", help="powershell, bash, cmd, ssh, vscode, python, rust... (geral = *)")
    r.add_argument("--erro", help="mensagem/resumo do erro (padrão com --ultimo: última linha do erro)")
    r.add_argument("--motivo")
    r.add_argument("--correcao")
    r.add_argument("--errado")
    r.add_argument("--certo")
    r.add_argument("--sinal", action="append", help="regex que reconhece o erro na saída")
    r.add_argument("--previne", help="regex do comando errado: bloqueia antes de rodar")
    r.add_argument("--liga", action="append", help="id de conceito geral relacionado")
    r.add_argument("--tags", action="append")
    r.add_argument("--equivalente", action="append", help="geral: alvo=forma (ex.: powershell='a; if ($?) {b}')")
    r.add_argument("--ultimo", action="store_true", help="usa o último erro capturado pelo hook")
    r.add_argument("--local", action="store_true", help="não faz commit/push")
    r.set_defaults(f=cmd_registrar)

    l = sp.add_parser("ligar", help="liga um nó a conceitos gerais")
    l.add_argument("de")
    l.add_argument("para", nargs="+")
    l.add_argument("--local", action="store_true")
    l.set_defaults(f=cmd_ligar)

    e = sp.add_parser("editar", help="muda um campo de um nó")
    e.add_argument("id")
    e.add_argument("campo")
    e.add_argument("valor")
    e.add_argument("--local", action="store_true")
    e.set_defaults(f=cmd_editar)

    fu = sp.add_parser("fundir", help="funde o nó B no A")
    fu.add_argument("a")
    fu.add_argument("b")
    fu.add_argument("--local", action="store_true")
    fu.set_defaults(f=cmd_fundir)

    m = sp.add_parser("mostrar", help="mostra nós e quem aponta para eles")
    m.add_argument("ids", nargs="+")
    m.set_defaults(f=cmd_mostrar)

    sp.add_parser("revisar", help="lista nós incompletos, duplicatas e promoções").set_defaults(f=cmd_revisar)
    sp.add_parser("stats", help="resumo do grafo").set_defaults(f=cmd_stats)
    sp.add_parser("grafo", help="gera GRAFO.md").set_defaults(f=cmd_grafo)
    s = sp.add_parser("sincronizar", help="commit + pull --rebase + push e atualiza a skill instalada")
    s.add_argument("mensagem", nargs="?")
    s.set_defaults(f=cmd_sincronizar)
    sp.add_parser("instalar", help="instala a skill e os hooks do Claude Code, Codex e Antigravity").set_defaults(f=cmd_instalar)
    h = sp.add_parser("hook", help="uso interno dos hooks")
    h.add_argument("evento", choices=["falha", "previne"])
    h.add_argument("--agente", choices=["claude", "codex", "antigravity"], default="claude")
    h.set_defaults(f=lambda a: cmd_hook(a.evento, a.agente))

    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
