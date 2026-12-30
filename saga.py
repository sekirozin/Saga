#!/usr/bin/env python3
"""Saga: grafo de erros que aprende com as próprias falhas.

Escopos: geral (G-), sistema (S-), linguagem (L-). Cada nó guarda erro, escopo,
alvo, motivo e correção; nós de sistema/linguagem ligam-se a conceitos gerais.
Dados em dados/<escopo>.jsonl (uma linha por nó, merge=union no git).
"""
import hashlib, json, os, re, subprocess, sys, unicodedata
from datetime import date
from pathlib import Path, PureWindowsPath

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
    r"is not a valid|not supported|expected|usage:|uso:|panic|exception|"
    r"verification failed|invalid patch|multiple matches|not unique|already exists|does not exist|was read as a value of|"
    r"não é possível localizar|não pode encontrar o (arquivo|caminho)", re.I)

# O Codex pode enviar apenas stdout/stderr, sem o status do processo.
# Exige uma linha de diagnóstico para evitar consultas em saídas comuns.
DIAGNOSTICO = re.compile(
    r"^(?:Traceback \(most recent call last\):|\s*(?:[\w.]*Error|\w*Exception):|"
    r"\s*(?:fatal |syntax )?error(?:\s+[A-Z]*\d+|\[E\d+\])?:|"
    r"[^\n\"'\x60=(){}]+:\s*(?:command not found|not found|no such file|unknown (?:option|command|argument)|"
    r"unrecognized (?:option|argument)|invalid (?:option|argument|syntax)|syntax error|unexpected token)\b|"
    r"\s*The token .+ is not a valid statement separator|\s*ParserError:|\s*panic:|"
    r"\s*\+\s*CategoryInfo\s*:\s*(?:ParserError|ObjectNotFound|SecurityError)\b|"
    r"[\"“].+ was read as a value of --[\w-]+)", re.I | re.M)
STATUS_COMANDO = re.compile(
    r"^(?:Process exited with code|Command exited with code|Exit code):?\s+(-?\d+)\b", re.I)
LINHA_SAGA = re.compile(
    r"^(?:\[[GSL]-[0-9a-f]+\] (?:geral|sistema|linguagem)/|"
    r"  (?:motivo:|correção:|equivalentes:|✗ |↳ |← |\d+x [GSL]-)|"
    r"(?:incompleto|duplicata\?) [GSL]-|saga: (?:\d+ nós|novo |reforçado )|"
    r"Saga — erro |[0-9a-f]+ (?:\S+ )?saga: )", re.M)
DIAGNOSTICO_EDICAO = re.compile(
    r"^\s*(?:error\b|failed\b|apply_patch verification failed\b|invalid patch\b|"
    r"target content not found\b|string to replace not found\b|old_string .+not found\b|"
    r"multiple matches\b|.+(?:not unique|already exists)\s*$)", re.I | re.M)

FERRAMENTAS_EDICAO = {
    "edit_file": "antigravity", "write_file": "antigravity",
    "apply_patch": "codex", "edit": "claude", "multiedit": "claude", "write": "claude",
}

# Ferramentas de leitura e busca (no Codex a leitura é comando de terminal).
FERRAMENTAS_LEITURA = {
    "read_file": "antigravity", "view_file": "antigravity", "list_dir": "antigravity",
    "grep_search": "antigravity", "find_by_name": "antigravity",
    "read": "claude", "grep": "claude", "glob": "claude",
}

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
    "claude": "claude", "codex": "codex", "agy": "antigravity",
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
    ferramenta = ferramenta.lower()
    if ferramenta in FERRAMENTAS_LEITURA:
        return {ferramenta, FERRAMENTAS_LEITURA[ferramenta]}
    nome = ferramenta if ferramenta in FERRAMENTAS_EDICAO else (comando or "").strip().lower()
    if nome in FERRAMENTAS_EDICAO:
        return {nome, FERRAMENTAS_EDICAO[nome]}
    alvos = {"powershell"} if ferramenta.startswith("powershell") else {"bash", "zsh", "sh"}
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


def diagnostico_principal(erro):
    """Prefere a causa a rodapés de versão, resumos do compilador e falhas em cascata."""
    linhas = [l.strip() for l in erro.splitlines() if l.strip()]
    for linha in linhas:
        if re.match(r"(?:[\w.]+(?:Error|Exception):|error\[E\d+\]:|error [A-Z]+\d+:|panic:|[A-Za-z]+-[A-Za-z]+ : )", linha, re.I):
            return linha[:160]
    for linha in linhas:
        if DIAGNOSTICO.match(linha) and not linha.startswith(("Traceback ", "error: could not compile ")):
            return linha[:160]
    return next((l[:160] for l in reversed(linhas) if not re.match(
        r"^(?:Node\.js v[\d.]+$|error: could not compile |at |FAILED \()", l)), "")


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
    erro = a.erro or ult.get("diagnostico") or diagnostico_principal(ult.get("erro", ""))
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
def codigo_markdown(texto):
    """Mantenha crases de exemplos de shell e JavaScript dentro do código."""
    if "`" not in texto:
        return f"`{texto}`"
    cerca = "`" * (1 + max(map(len, re.findall(r"`+", texto))))
    return f"{cerca} {texto} {cerca}"


def gerar_grafo(nos):
    lin = ["# Grafo da Saga", "", "Gerado por `saga.py grafo` — não editar à mão.", "",
           f"{len(nos)} nós. Conceitos gerais (G) e os erros de sistema (S) e linguagem (L) ligados a eles.", ""]
    filhos = {}
    for n in nos.values():
        for g in n.get("liga", []):
            filhos.setdefault(g, []).append(n)
    lin.append("## Geral")
    for g in sorted((n for n in nos.values() if n["escopo"] == "geral"), key=lambda n: n["erro"].lower()):
        lin += ["", f"### {g['id']}", "", f"**{g['erro']}**", ""]
        if g.get("motivo"):
            lin.append(f"{g['motivo']}")
        for k, v in sorted(g.get("equivalentes", {}).items()):
            lin.append(f"- **{k}:** {codigo_markdown(v)}")
        for f in sorted(filhos.get(g["id"], []), key=lambda n: (n["escopo"], n.get("alvo"), n["id"])):
            lin.append(f"- ↳ [{f['id']}](#{f['id'].lower()}) {f['escopo']}/{f.get('alvo')}: {f['erro']}")
    for esc in ("sistema", "linguagem"):
        lin += ["", f"## {esc.capitalize()}"]
        for alvo in sorted({n.get("alvo") for n in nos.values() if n["escopo"] == esc}):
            lin += ["", f"### {alvo}"]
            for n in sorted((n for n in nos.values() if n["escopo"] == esc and n.get("alvo") == alvo),
                            key=lambda n: -n.get("vezes", 1)):
                lin += ["", f"#### {n['id']}", "", f"- **Erro:** {n['erro']} ({n.get('vezes', 1)}x)"]
                if n.get("motivo"):
                    lin.append(f"- **Motivo:** {n['motivo']}")
                if n.get("correcao"):
                    lin.append(f"- **Correção:** {n['correcao']}")
                if n.get("errado"):
                    lin.append(f"- **Errado:** {codigo_markdown(n['errado'])}")
                if n.get("certo"):
                    lin.append(f"- **Certo:** {codigo_markdown(n['certo'])}")
                if n.get("liga"):
                    lin.append("- **Conceito:** " + ", ".join(f"[{i}](#{i.lower()})" for i in n["liga"]))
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
    edicao = ferramenta.lower() in FERRAMENTAS_EDICAO
    if not edicao and LINHA_SAGA.search(erro):
        # Um consumidor como Select-Object -First pode encerrar o pipe com código 1.
        # Preserve outros diagnósticos, inclusive se o próprio script falhou.
        erro = "\n".join(l for l in erro.splitlines() if not LINHA_SAGA.match(l)).strip()
        if not erro or not DIAGNOSTICO.search(erro):
            return None
    if ferramenta.lower() in FERRAMENTAS_LEITURA:
        if "requested permissions" in erro:  # permissão negada não é erro a aprender
            return None
        comando = ferramenta
        args = dados.get("tool_input") or {}
        caminho = str(args.get("file_path") or args.get("Path") or args.get("AbsolutePath") or "").strip('"')
        # Sem o nome do arquivo, "file does not exist" não ensina nada.
        nome = PureWindowsPath(caminho).name
        if nome and nome not in erro:
            erro = f"{erro} ({nome})"
    if edicao:
        # Target/Replacement e conteúdo de arquivos podem ser extensos ou privados.
        # Aprendemos o diagnóstico e o nome da ferramenta, sem copiar os argumentos.
        comando = ferramenta
        linhas = [linha.strip() for linha in erro.splitlines() if linha.strip()]
        erro = next((linha for linha in linhas if DIAGNOSTICO_EDICAO.match(linha)
                     and SINAIS_APRENDER.search(linha) and linha.lower() != "error:"),
                    linhas[0] if linhas else "")[:400]
    alvos = detectar_alvos(comando, ferramenta)
    nos = carregar()
    # O comando identifica o ambiente, mas pode conter o exemplo que se está pesquisando.
    hits = buscar(erro, alvos, 2, nos=nos)
    if hits:
        # A correção específica já inclui a referência ao conceito geral.
        ligados = {lid for n in hits if n.get("correcao") for lid in n.get("liga", [])}
        hits = [n for n in hits if n["escopo"] != "geral" or n["id"] not in ligados]
        return "Saga — erro já conhecido, aplique a correção:\n" + "\n".join(formatar(n, nos, True) for n in hits)
    if not SINAIS_APRENDER.search(erro):
        return None
    ESTADO.mkdir(parents=True, exist_ok=True)
    (ESTADO / "ultimo.json").write_text(json.dumps(
        {"erro": erro[-800:], "diagnostico": diagnostico_principal(erro),
         "comando": comando[:400], "alvos": sorted(alvos)}, ensure_ascii=False), encoding="utf-8")
    return ("Saga — erro novo. Se for de ferramenta, gramática, semântica ou comando (não de lógica do projeto), depois de corrigir "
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


def erro_saida(saida, ferramenta="Bash"):
    """Retorna o diagnóstico de uma execução com falha, se identificável."""
    if isinstance(saida, dict):
        status = saida.get("exit_code")
        erro = saida.get("error")
        texto = str(saida.get("output") or saida.get("stderr") or (erro if isinstance(erro, str) else "") or "")
        if status is not None:
            return "" if status in (0, "0") else texto
        if isinstance(erro, str) and erro:
            return erro
        saida = texto
    if not isinstance(saida, str):
        return ""
    # No Antigravity e em alguns formatos do Codex, o status vem antes da saída.
    for linha in saida.splitlines()[:5]:
        status = STATUS_COMANDO.match(linha)
        if status:
            return saida if int(status[1]) != 0 else ""
    padrao = DIAGNOSTICO_EDICAO if ferramenta.lower() in FERRAMENTAS_EDICAO else DIAGNOSTICO
    return saida if padrao.search(saida) else ""


def adaptar_antigravity(dados):
    chamada = dados.get("toolCall") or {}
    ferramenta = chamada.get("name") or "run_command"
    if ferramenta.lower() not in FERRAMENTAS_EDICAO:
        ferramenta = "PowerShell" if os.name == "nt" else "Bash"
    comando = (chamada.get("args") or {}).get("CommandLine") or ""
    return {"tool_name": ferramenta,
            "tool_input": {"command": comando},
            "error": dados.get("error") or erro_saida(dados.get("result"), ferramenta)}


def ler_final_transcript(caminho):
    if not caminho:
        return []
    p = Path(caminho).expanduser()
    if not p.is_file():
        return []
    with p.open("rb") as f:
        tamanho = f.seek(0, 2)
        inicio = max(0, tamanho - 256 * 1024)
        f.seek(inicio)
        if inicio:
            f.readline()
        linhas = f.read().splitlines()
    registros = []
    for linha in linhas:
        try:
            registro = json.loads(linha)
            if isinstance(registro, dict):
                registros.append(registro)
        except (ValueError, UnicodeError):
            continue
    return registros


def erro_codex(dados):
    ferramenta = dados.get("tool_name") or "Bash"
    resposta = dados.get("tool_response")
    erro = erro_saida(resposta, ferramenta)
    chamada = dados.get("tool_use_id")
    if not erro or not chamada or ferramenta.lower() in FERRAMENTAS_EDICAO:
        return erro
    if isinstance(resposta, dict) and resposta.get("exit_code") is not None:
        return erro
    # Em modo de código, Bash pode fornecer só o texto. Confirme o status
    # pelo id da ferramenta, mesmo quando há vários comandos em paralelo.
    try:
        registros = ler_final_transcript(dados.get("transcript_path"))
    except OSError:
        # Histórico indisponível: ainda vale o diagnóstico do PostToolUse.
        return erro
    for registro in reversed(registros):
        p = registro.get("payload") or {}
        if p.get("type") != "item_completed" or p.get("turn_id") != dados.get("turn_id"):
            continue
        item = p.get("item") or {}
        if item.get("type") == "CommandExecution" and item.get("id") == chamada:
            return "" if item.get("exit_code") in (0, "0") else erro
    return erro


def erros_nativos_antigravity(dados):
    """Erros nativos de edição e leitura podem aparecer apenas no transcript."""
    registros = ler_final_transcript(dados.get("transcriptPath"))
    # Só a última resposta do modelo e os passos de ferramenta posteriores
    # pertencem à chamada que está prestes a receber a correção.
    for i in range(len(registros) - 1, -1, -1):
        if registros[i].get("type") == "PLANNER_RESPONSE":
            resposta = registros[i]
            break
    else:
        return []
    chamadas = resposta.get("tool_calls") or []
    if not chamadas:
        return []
    erros = []
    for passo in registros[i + 1:]:
        if passo.get("status") != "ERROR" or not passo.get("error"):
            continue
        indice = passo.get("step_index", -1) - resposta.get("step_index", -1) - 1
        if not 0 <= indice < len(chamadas):
            continue
        nome = chamadas[indice].get("name") or ""
        falha = {"tool_name": nome, "error": passo["error"]}
        if nome.lower() in FERRAMENTAS_LEITURA:
            falha["tool_input"] = chamadas[indice].get("args") or {}
        elif nome.lower() not in FERRAMENTAS_EDICAO:
            continue
        erros.append((passo["step_index"], falha))
    return erros


def recuperar_falhas_antigravity(dados):
    erros = erros_nativos_antigravity(dados)
    if not erros:
        return {}
    chave = hashlib.sha256(str(dados["transcriptPath"]).encode()).hexdigest()
    estado = ESTADO / "antigravity-edicao" / chave
    anterior = int(estado.read_text()) if estado.exists() else -1
    msgs = []
    for indice, falha in erros:
        if indice > anterior:
            txt = hook_falha(falha)
            if txt:
                msgs.append(txt)
    ultimo = max(indice for indice, _ in erros)
    if ultimo > anterior:
        estado.parent.mkdir(parents=True, exist_ok=True)
        estado.write_text(str(ultimo))
    if not msgs:
        return {}
    return {"injectSteps": [{"systemMessage": {"systemMessage": msg}} for msg in dict.fromkeys(msgs)]}


def recuperar_falhas_codex(dados):
    """Recupera erros de terminal e edição que não dispararam PostToolUse."""
    if dados.get("stop_hook_active"):
        return {}
    registros = ler_final_transcript(dados.get("transcript_path"))
    chamadas = {}
    falhas = {}
    avisos = []
    turno = False
    for indice, registro in enumerate(registros):
        p = registro.get("payload") or {}
        tipo = p.get("type")
        if registro.get("type") == "event_msg" and tipo == "task_started":
            turno = p.get("turn_id") == dados.get("turn_id")
            chamadas.clear()
            falhas.clear()
            avisos.clear()
        if registro.get("type") == "event_msg" and tipo == "item_completed" and p.get("turn_id") == dados.get("turn_id"):
            # Em turnos longos, task_started pode ter ficado fora da cauda lida.
            turno = True
            item = p.get("item") or {}
            if item.get("type") == "CommandExecution":
                comando = " ".join(item.get("command") or [])
                status = item.get("exit_code")
                if status == 0:
                    anterior = falhas.get("terminal")
                    if anterior and anterior[1]["tool_input"]["command"] == comando:
                        falhas.pop("terminal", None)
                elif isinstance(status, int) and item.get("aggregated_output"):
                    ferramenta = "PowerShell" if os.name == "nt" else "Bash"
                    falhas["terminal"] = (indice, {"tool_name": ferramenta, "tool_input": {"command": comando},
                                                    "error": item["aggregated_output"]})
        if not turno or registro.get("type") != "response_item":
            continue
        if tipo in ("function_call", "custom_tool_call"):
            nome = p.get("name")
            if p.get("call_id") and (nome == "apply_patch" or (
                    nome == "exec" and "tools.apply_patch(" in str(p.get("input") or ""))):
                chamadas[p["call_id"]] = nome
        elif tipo in ("function_call_output", "custom_tool_call_output") and p.get("call_id") in chamadas:
            saida = p.get("output")
            if isinstance(saida, list):
                saida = "\n".join(x.get("text", "") for x in saida if isinstance(x, dict))
            # Um script que contém apply_patch também pode falhar em outra
            # instrução. Nesse caso só atribuímos erros explícitos ao patch.
            if chamadas[p["call_id"]] == "exec" and not re.search(
                    r"^\s*(?:apply_patch verification failed|invalid patch|failed to find expected lines)\b",
                    str(saida), re.I | re.M):
                falha = ""
            else:
                falha = erro_saida(saida, "apply_patch")
            if falha:
                falhas["edicao"] = (indice, {"tool_name": "apply_patch", "error": falha})
            else:
                falhas.pop("edicao", None)
        elif tipo == "message":
            conteudo = p.get("content") or []
            if isinstance(conteudo, list):
                conteudo = "\n".join(x.get("text", "") for x in conteudo if isinstance(x, dict))
            if "Saga — erro" in str(conteudo):
                avisos.append((indice, str(conteudo)))
    # Uma orientação já injetada por PostToolUse não precisa ser repetida.
    msgs = []
    for indice, falha in sorted(falhas.values(), key=lambda par: par[0]):
        txt = hook_falha(falha)
        if txt and txt not in msgs and not any(i > indice and txt in aviso for i, aviso in avisos):
            msgs.append(txt)
    if not msgs:
        return {}
    return {"decision": "block", "reason": "\n\n".join(msgs) + "\nConsulte a Saga e considere a correção conforme o pedido atual."}


def _texto_erro_claude(registro, bloco):
    for bruto in (registro.get("toolUseResult"), registro.get("tool_use_result"), bloco.get("content")):
        texto = ("\n".join(x.get("text", "") for x in bruto if isinstance(x, dict))
                 if isinstance(bruto, list) else bruto if isinstance(bruto, str) else "").strip()
        if texto:
            return re.sub(r"</?tool_use_error>", "", texto).strip()
    return ""


def recuperar_falhas_claude(dados):
    """Recupera erros de edição do Claude Code (validação de Edit não dispara PostToolUseFailure)."""
    if dados.get("stop_hook_active"):
        return {}
    registros = ler_final_transcript(dados.get("transcript_path"))
    chamadas, falha, avisos = {}, None, []
    for indice, registro in enumerate(registros):
        if registro.get("isSidechain"):
            continue
        tipo = registro.get("type")
        conteudo = (registro.get("message") or {}).get("content")
        if tipo == "user" and not registro.get("isMeta"):
            if isinstance(conteudo, str):
                if "Saga — erro" in conteudo:
                    avisos.append((indice, conteudo))
                elif not conteudo.startswith("Stop hook feedback:"):
                    chamadas.clear()
                    falha = None
                    avisos.clear()
            elif isinstance(conteudo, list):
                tem_resultado = False
                for bloco in conteudo:
                    if not isinstance(bloco, dict):
                        continue
                    if bloco.get("type") == "tool_result":
                        tem_resultado = True
                        tid = bloco.get("tool_use_id")
                        if tid in chamadas:
                            if bloco.get("is_error"):
                                erro = _texto_erro_claude(registro, bloco)
                                if erro:
                                    falha = (indice, {"tool_name": chamadas[tid], "error": erro})
                            else:
                                falha = None
                    elif "Saga — erro" in str(bloco.get("text") or ""):
                        avisos.append((indice, str(bloco.get("text") or "")))
                if not tem_resultado:
                    chamadas.clear()
                    falha = None
                    avisos.clear()
        elif tipo == "assistant" and isinstance(conteudo, list):
            for bloco in conteudo:
                if isinstance(bloco, dict) and bloco.get("type") == "tool_use":
                    nome, tid = bloco.get("name") or "", bloco.get("id")
                    if tid and nome.lower() in FERRAMENTAS_EDICAO:
                        chamadas[tid] = nome
        elif tipo in ("attachment", "system"):
            texto = json.dumps(registro, ensure_ascii=False)
            if "Saga — erro" in texto:
                avisos.append((indice, texto))
    if not falha:
        return {}
    txt = hook_falha(falha[1])
    if not txt or any(i > falha[0] and txt in aviso for i, aviso in avisos):
        return {}
    return {"decision": "block", "reason": txt + "\nConsulte a Saga e considere a correção conforme o pedido atual."}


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
        if evento == "invocacao" and agente == "antigravity":
            print(json.dumps(recuperar_falhas_antigravity(dados), ensure_ascii=False))
            return
        if evento == "finalizacao" and agente in ("claude", "codex"):
            res = recuperar_falhas_codex(dados) if agente == "codex" else recuperar_falhas_claude(dados)
            if agente == "codex" or res:
                print(json.dumps(res, ensure_ascii=False))
            return
        original = dados
        if agente == "antigravity":
            dados = adaptar_antigravity(dados)
        elif agente == "codex" and evento == "falha":
            dados["error"] = erro_codex(dados)
        if agente == "codex" and os.name == "nt" and dados.get("tool_name") == "Bash":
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
    matcher_shell = {"claude": "Bash|PowerShell", "codex": "^Bash$", "antigravity": "run_command"}[agente]
    matcher_falha = {
        "claude": "Bash|PowerShell|Edit|MultiEdit|Write|Read|Grep|Glob",
        "codex": "^(Bash|apply_patch|Edit|Write)$",
        "antigravity": "run_command|edit_file|write_file",
    }[agente]
    opcao = "" if agente == "claude" else f" --agente {agente}"
    mudou = []
    eventos = [(evento_falha, "falha", True, matcher_falha),
               ("PreToolUse", "previne", quer_previne, matcher_shell)]
    if agente in ("claude", "codex"):
        eventos.append(("Stop", "finalizacao", True, None))
    for evento, arg, quer, matcher in eventos:
        anteriores = hooks.get(evento, [])
        esperado = {"hooks": [
            {"type": "command", "command": f'{py} "{script}" hook {arg}{opcao}', "timeout": 10}]}
        if matcher is not None:
            esperado["matcher"] = matcher
        novos = []
        inserido = False
        for entrada in anteriores:
            handlers = entrada.get("hooks", [])
            outros = [h for h in handlers if "saga.py" not in h.get("command", "")]
            if outros == handlers:
                novos.append(entrada)
                continue
            if outros:
                novos.append({**entrada, "hooks": outros})
            if quer and not inserido:
                novos.append(esperado)
                inserido = True
        if quer and not inserido:
            novos.append(esperado)
        if novos != anteriores:
            if novos:
                hooks[evento] = novos
            else:
                hooks.pop(evento, None)
            mudou.append(evento)
    if agente == "antigravity":
        anteriores = hooks.get("PreInvocation", [])
        novos = [h for h in anteriores if "saga.py" not in h.get("command", "")]
        novos.append({"type": "command", "command": f'{py} "{script}" hook invocacao{opcao}', "timeout": 10})
        if novos != anteriores:
            hooks["PreInvocation"] = novos
            mudou.append("PreInvocation")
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
    if len(argv) >= 2 and argv[0] == "hook" and argv[1] in ("falha", "previne", "invocacao", "finalizacao"):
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
    r.add_argument("--erro", help="mensagem/resumo do erro (padrão com --ultimo: diagnóstico principal)")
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
    h.add_argument("evento", choices=["falha", "previne", "invocacao", "finalizacao"])
    h.add_argument("--agente", choices=["claude", "codex", "antigravity"], default="claude")
    h.set_defaults(f=lambda a: cmd_hook(a.evento, a.agente))

    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
