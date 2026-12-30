import io, json, os, subprocess, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "saga.py"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.env = {**os.environ, "SAGA_HOME": str(self.home), "SAGA_ESTADO": str(self.home / "estado"),
                    "SAGA_SEM_PUSH": "1", "SAGA_SETTINGS": str(Path(self.tmp.name) / "settings.json"),
                    "SAGA_SKILLS_HOME": str(Path(self.tmp.name) / "casa")}
        (Path(self.tmp.name) / "casa" / ".claude" / "skills").mkdir(parents=True)
        (self.home / "casa" / ".codex" / "skills").mkdir(parents=True)
        (self.home / "casa" / ".gemini" / "config" / "skills").mkdir(parents=True)
        self.env.pop("SAGA_OFF", None)
        (self.home / "SKILL.md").write_text("x")

    def tearDown(self):
        self.tmp.cleanup()

    def saga(self, *args, entrada=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], input=entrada, capture_output=True,
                           text=True, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def nos(self):
        out = {}
        for f in (self.home / "dados").glob("*.jsonl"):
            for l in f.read_text().splitlines():
                n = json.loads(l)
                out[n["id"]] = n
        return out

    def geral(self):
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "Encadear comandos",
                  "--equivalente", "bash=a && b", "--equivalente", "powershell5=a; if ($?) { b }")
        return next(i for i in self.nos() if i.startswith("G-"))

    def ps(self, gid):
        return self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "powershell",
                         "--erro", "The token '&&' is not a valid statement separator", "--motivo", "PS 5.1",
                         "--correcao", "use ; if ($?)", "--sinal", "token '&&' is not a valid", "--liga", gid)


class TestRegistro(Base):
    def test_escopos_e_ligacao(self):
        gid = self.geral()
        self.ps(gid)
        nos = self.nos()
        s = next(n for n in nos.values() if n["escopo"] == "sistema")
        self.assertTrue(s["id"].startswith("S-"))
        self.assertEqual(s["liga"], [gid])
        self.assertTrue((self.home / "dados" / "sistema.jsonl").exists())

    def test_reforca_em_vez_de_duplicar(self):
        gid = self.geral()
        self.ps(gid)
        out = self.ps(gid)
        self.assertIn("reforçado", out)
        s = [n for n in self.nos().values() if n["escopo"] == "sistema"]
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]["vezes"], 2)

    def test_exige_alvo_fora_do_geral(self):
        p = subprocess.run([sys.executable, str(SCRIPT), "registrar", "--local", "--escopo", "linguagem",
                            "--erro", "x"], capture_output=True, text=True, env=self.env)
        self.assertNotEqual(p.returncode, 0)

    def test_liga_inexistente_falha(self):
        p = subprocess.run([sys.executable, str(SCRIPT), "registrar", "--local", "--escopo", "linguagem",
                            "--alvo", "python", "--erro", "x", "--liga", "G-nada"], capture_output=True, text=True,
                           env=self.env)
        self.assertNotEqual(p.returncode, 0)

    def test_fundir_redireciona_ligacoes(self):
        gid = self.geral()
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "Operadores de cadeia")
        g2 = next(i for i in self.nos() if i.startswith("G-") and i != gid)
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "cmd", "--erro", "outro", "--liga", g2)
        self.saga("fundir", "--local", gid, g2)
        nos = self.nos()
        self.assertNotIn(g2, nos)
        self.assertEqual(next(n for n in nos.values() if n["escopo"] == "sistema")["liga"], [gid])

    def test_grafo_md(self):
        gid = self.geral()
        self.ps(gid)
        self.saga("editar", "--local", gid, "equivalentes", "js=String.raw`texto`")
        self.saga("grafo")
        md = (self.home / "GRAFO.md").read_text()
        self.assertIn(gid, md)
        self.assertIn(f"### {gid}\n", md)
        self.assertIn(f"[{gid}](#{gid.lower()})", md)
        self.assertIn("`` String.raw`texto` ``", md)
        self.assertIn("### powershell", md)


class TestBuscaEHooks(Base):
    def test_busca_por_sinal_traz_conceito(self):
        gid = self.geral()
        self.ps(gid)
        out = self.saga("buscar", "ParserError: The token '&&' is not a valid statement separator in this version")
        self.assertIn("S-", out)
        self.assertIn(gid, out)

    def test_busca_sem_resultado(self):
        self.geral()
        self.assertIn("nada registrado", self.saga("buscar", "segmentation fault core dumped"))

    def test_hook_falha_conhecido(self):
        gid = self.geral()
        self.ps(gid)
        ev = {"tool_name": "PowerShell", "tool_input": {"command": "a && b"},
              "error": "Exit code 1\nThe token '&&' is not a valid statement separator in this version."}
        out = json.loads(self.saga("hook", "falha", entrada=json.dumps(ev)))
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("já conhecido", ctx)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PostToolUseFailure")

    def test_hook_falha_novo_guarda_ultimo(self):
        ev = {"tool_name": "Bash", "tool_input": {"command": "foo --bar"}, "error": "Exit code 2\nfoo: unknown option --bar"}
        out = json.loads(self.saga("hook", "falha", entrada=json.dumps(ev)))
        self.assertIn("erro novo", out["hookSpecificOutput"]["additionalContext"])
        self.saga("registrar", "--local", "--ultimo", "--escopo", "sistema", "--alvo", "bash", "--correcao", "sem --bar")
        n = next(iter(self.nos().values()))
        self.assertEqual(n["erro"], "foo: unknown option --bar")
        self.assertEqual(n["errado"], "foo --bar")

    def test_ultimo_prefere_diagnostico_a_sintoma_e_rodape(self):
        for erro, esperado in (
            ("TypeError: not enough arguments for format string\ncmp: antes.png: No such file or directory",
             "TypeError: not enough arguments for format string"),
            ("SyntaxError: Unexpected token\n    at node:vm:1:5\nNode.js v26.15.0",
             "SyntaxError: Unexpected token"),
            ("error[E0308]: mismatched types\n  --> src/main.rs:8:5\nerror: could not compile lib due to 1 previous error",
             "error[E0308]: mismatched types"),
        ):
            ev = {"tool_name": "Bash", "error": erro}
            self.saga("hook", "falha", entrada=json.dumps(ev))
            self.saga("registrar", "--local", "--ultimo", "--escopo", "linguagem", "--alvo", "teste")
            self.assertIn(esperado, [n["erro"] for n in self.nos().values()])

    def test_diagnostico_powershell_usa_a_mensagem_e_nao_o_rodape(self):
        erro = ("Get-Content : Não é possível localizar o caminho 'x' porque ele não existe.\n"
                "    + CategoryInfo          : ObjectNotFound: (x:String) [Get-Content], ItemNotFoundException")
        self.saga("hook", "falha", entrada=json.dumps({"tool_name": "PowerShell", "error": erro}))
        ultimo = json.loads((self.home / "estado" / "ultimo.json").read_text(encoding="utf-8"))
        self.assertTrue(ultimo["diagnostico"].startswith("Get-Content : "), ultimo["diagnostico"])

    def test_hook_ignora_ruido(self):
        for erro in ("Exit code 1", "Exit code 1\n3 tests failed: expected 2 got 3 in regra de negocio"[:11]):
            ev = {"tool_name": "Bash", "tool_input": {"command": "grep x y"}, "error": erro}
            self.assertEqual(self.saga("hook", "falha", entrada=json.dumps(ev)).strip(), "")

    def test_hook_json_invalido_nao_quebra(self):
        self.assertEqual(self.saga("hook", "falha", entrada="{lixo").strip(), "")

    def test_hook_previne_bloqueia_e_libera(self):
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "bash", "--erro", "rm perigoso",
                  "--correcao", "use trash", "--previne", r"rm -rf /\s*$")
        ev = {"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}}
        out = json.loads(self.saga("hook", "previne", entrada=json.dumps(ev)))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        ev["tool_input"]["command"] = "rm -rf / # saga:ok"
        self.assertEqual(self.saga("hook", "previne", entrada=json.dumps(ev)).strip(), "")
        ev["tool_input"]["command"] = "ls"
        self.assertEqual(self.saga("hook", "previne", entrada=json.dumps(ev)).strip(), "")

    def test_previne_respeita_alvo(self):
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "powershell", "--erro", "&& no PS5",
                  "--previne", "&&")
        ev = {"tool_name": "Bash", "tool_input": {"command": "a && b"}}
        self.assertEqual(self.saga("hook", "previne", entrada=json.dumps(ev)).strip(), "")
        ev["tool_name"] = "PowerShell"
        self.assertIn("deny", self.saga("hook", "previne", entrada=json.dumps(ev)))

    def test_saga_off(self):
        self.env["SAGA_OFF"] = "1"
        ev = {"tool_name": "Bash", "tool_input": {"command": "x"}, "error": "syntax error"}
        self.assertEqual(self.saga("hook", "falha", entrada=json.dumps(ev)).strip(), "")

    def test_codex_falha_e_conceito(self):
        gid = self.geral()
        self.ps(gid)
        ev = {"tool_name": "Bash", "tool_input": {"command": "pwsh -Command 'a && b'"},
              "tool_response": "The token '&&' is not a valid statement separator in this version."}
        out = json.loads(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)))
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn(gid, out["hookSpecificOutput"]["additionalContext"])

    def test_codex_novo_e_sucesso(self):
        ev = {"tool_name": "Bash", "tool_input": {"command": "python3 -c 'x'"},
              "tool_response": "Traceback (most recent call last):\nNameError: name 'x' is not defined"}
        self.assertIn("erro novo", self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)))
        for saida in ("ok", "Process exited with code 0\nNameError: teste", {"exit_code": 0, "output": "NameError: teste"}):
            ev["tool_response"] = saida
            self.assertEqual(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)), "")

    def test_antigravity_preserva_saida_e_injeta_conceito(self):
        gid = self.geral()
        self.ps(gid)
        saida = "Command exited with code 1.\nThe token '&&' is not a valid statement separator"
        ev = {"toolCall": {"name": "run_command", "args": {"CommandLine": "pwsh -Command 'a && b'"}}, "result": saida}
        out = json.loads(self.saga("hook", "falha", "--agente", "antigravity", entrada=json.dumps(ev)))
        self.assertTrue(out["overwriteResult"].startswith(saida + "\n\n"))
        self.assertIn(gid, out["overwriteResult"])
        ev["result"] = "Command exited with code 0.\nSyntaxError: exemplo"
        self.assertEqual(json.loads(self.saga("hook", "falha", "--agente", "antigravity", entrada=json.dumps(ev))), {})

    def test_antigravity_previne_e_libera(self):
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "comando de teste", "--previne", "saga-teste$")
        ev = {"toolCall": {"name": "run_command", "args": {"CommandLine": "echo saga-teste"}}}
        out = json.loads(self.saga("hook", "previne", "--agente", "antigravity", entrada=json.dumps(ev)))
        self.assertEqual(out["decision"], "deny")
        ev["toolCall"]["args"]["CommandLine"] += " # saga:ok"
        self.assertEqual(json.loads(self.saga("hook", "previne", "--agente", "antigravity", entrada=json.dumps(ev))), {})

    def test_edicao_conhecida_nos_tres_agentes(self):
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "Correspondência exata de texto",
                  "--correcao", "releia o arquivo e copie a âncora atual",
                  "--sinal", "target content not found|failed to find expected lines|string to replace not found")
        gid = next(iter(self.nos()))
        agy = {"toolCall": {"name": "edit_file", "args": {"Target": "texto antigo", "Replacement": "novo"}},
               "result": "Target content not found in the file"}
        codex = {"tool_name": "apply_patch", "tool_response": "apply_patch verification failed: Failed to find expected lines"}
        claude = {"tool_name": "Edit", "error": "String to replace not found in file"}
        for agente, ev in (("antigravity", agy), ("codex", codex), ("claude", claude)):
            out = self.saga("hook", "falha", "--agente", agente, entrada=json.dumps(ev))
            self.assertIn(gid, out)
            self.assertIn("releia o arquivo", out)
        self.assertEqual(self.saga("hook", "falha", "--agente", "antigravity",
                                   entrada=json.dumps({**agy, "result": "Edited file successfully"})).strip(), "{}")
        self.assertEqual(self.saga("hook", "falha", "--agente", "codex",
                                   entrada=json.dumps({**codex, "tool_response": "Success. Updated file"})), "")

    def test_edicao_nova_guarda_diagnostico_e_ferramenta(self):
        ev = {"toolCall": {"name": "edit_file", "args": {"Target": "CONTEUDO_PRIVADO"}},
              "error": "Target content not found in the file"}
        self.assertIn("erro novo", self.saga("hook", "falha", "--agente", "antigravity", entrada=json.dumps(ev)))
        ultimo = json.loads((self.home / "estado/ultimo.json").read_text())
        self.assertEqual(ultimo["comando"], "edit_file")
        self.assertEqual(ultimo["alvos"], ["antigravity", "edit_file"])
        self.assertNotIn("CONTEUDO_PRIVADO", json.dumps(ultimo))

    def test_codex_ignora_codigo_impresso_com_diagnosticos(self):
        ev = {"tool_name": "Bash", "tool_input": {"command": "sed -n '1,20p' arquivo.py"},
              "tool_response": "    regex = r\"foo: command not found\"\n    self.assertEqual(error, \"foo: unknown option\")"}
        self.assertEqual(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)), "")

    def test_codex_confere_status_da_propria_chamada(self):
        transcript = self.home / "turno.jsonl"
        def execucao(chave, status):
            return json.dumps({"type": "event_msg", "payload": {"type": "item_completed", "turn_id": "t",
                              "item": {"type": "CommandExecution", "id": chave, "exit_code": status}}})

        transcript.write_text(execucao("ok", 0) + "\n" + execucao("falha", 1))
        ev = {"tool_name": "Bash", "tool_input": {"command": "python exemplo.py"},
              "transcript_path": str(transcript), "turn_id": "t", "tool_use_id": "ok",
              "tool_response": "NameError: exemplo"}
        self.assertEqual(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)), "")
        self.assertFalse((self.home / "estado/ultimo.json").exists())
        ev["tool_use_id"] = "falha"
        self.assertIn("erro novo", self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)))

    def test_saida_saga_nao_e_falha_mesmo_com_pipe_interrompido(self):
        cmd = 'py -3 "C:/IA/Saga/saga.py" mostrar L-7aea | Select-Object -First 1'
        linha = "[L-7aea] linguagem/python · 1x — cmp: antes.png: No such file or directory"
        ev = {"tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": linha}
        self.assertEqual(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)), "")
        saida = {"exit_code": 1, "output": linha}
        ev["tool_response"] = saida
        self.assertEqual(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)), "")
        transcript = self.home / "turno.jsonl"
        item = {"type": "CommandExecution", "command": ["powershell", "-Command", cmd],
                "exit_code": 1, "aggregated_output": linha}
        transcript.write_text(json.dumps({"type": "event_msg", "payload": {"type": "item_completed",
                              "turn_id": "t", "item": item}}))
        stop = {"turn_id": "t", "transcript_path": str(transcript)}
        self.assertEqual(json.loads(self.saga("hook", "finalizacao", "--agente", "codex", entrada=json.dumps(stop))), {})
        self.assertFalse((self.home / "estado/ultimo.json").exists())
        saida["output"] = linha + "\nModuleNotFoundError: No module named 'xyz'"
        self.assertIn("erro novo", self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)))

    def test_codex_sucesso_explicito_e_comando_citando_erro(self):
        self.ps(self.geral())
        ev = {"tool_name": "Bash", "tool_input": {"command": "echo The token '&&' is not a valid statement separator"}}
        for saida in ("Exit code: 0\nOutput:\nNameError: exemplo", {"exit_code": "0", "output": "NameError: exemplo"},
                      {"exit_code": 1, "output": "Nada encontrado"}):
            ev["tool_response"] = saida
            self.assertEqual(self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)), "")

    def test_antigravity_recupera_erro_nativo_uma_vez(self):
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "antigravity",
                  "--erro", "target content not found", "--correcao", "releia Target", "--sinal", "target content not found")
        transcript = self.home / "transcript.jsonl"
        registros = [
            {"step_index": 1, "type": "PLANNER_RESPONSE", "tool_calls": [
                {"name": "edit_file", "args": {"Target": "CONTEUDO_PRIVADO"}}]},
            {"step_index": 2, "type": "GENERIC", "status": "ERROR", "error": "target content not found in the file"},
        ]
        transcript.write_text("\n".join(json.dumps(x) for x in registros))
        ev = json.dumps({"transcriptPath": str(transcript)})
        out = json.loads(self.saga("hook", "invocacao", "--agente", "antigravity", entrada=ev))
        msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("releia Target", msg)
        self.assertNotIn("CONTEUDO_PRIVADO", msg)
        self.assertEqual(json.loads(self.saga("hook", "invocacao", "--agente", "antigravity", entrada=ev)), {})
        with transcript.open("a") as f:
            f.write("\n" + json.dumps({"step_index": 3, "type": "PLANNER_RESPONSE"}))
        self.assertEqual(json.loads(self.saga("hook", "invocacao", "--agente", "antigravity", entrada=ev)), {})

    def test_antigravity_recupera_falha_de_leitura(self):
        transcript = self.home / "transcript.jsonl"
        registros = [
            {"step_index": 1, "type": "PLANNER_RESPONSE", "tool_calls": [
                {"name": "read_file", "args": {"Path": json.dumps("C:\\segredo\\PROJETO.md")}}]},
            {"step_index": 2, "type": "GENERIC", "status": "ERROR", "error": "file does not exist"},
        ]
        transcript.write_text("\n".join(json.dumps(x) for x in registros))
        ev = json.dumps({"transcriptPath": str(transcript)})
        out = json.loads(self.saga("hook", "invocacao", "--agente", "antigravity", entrada=ev))
        self.assertIn("erro novo", out["injectSteps"][0]["systemMessage"]["systemMessage"])
        ultimo = json.loads((self.home / "estado" / "ultimo.json").read_text(encoding="utf-8"))
        self.assertEqual(ultimo["erro"], "file does not exist (PROJETO.md)")
        self.assertEqual(ultimo["alvos"], ["antigravity", "read_file"])

    def test_claude_captura_falha_de_leitura_e_ignora_permissao(self):
        ev = {"tool_name": "Read", "tool_input": {"file_path": "/segredo/PROJETO.md"},
              "error": "File does not exist."}
        self.assertIn("erro novo", self.saga("hook", "falha", entrada=json.dumps(ev)))
        ultimo = json.loads((self.home / "estado" / "ultimo.json").read_text(encoding="utf-8"))
        self.assertEqual(ultimo["erro"], "File does not exist. (PROJETO.md)")
        self.assertEqual(ultimo["alvos"], ["claude", "read"])
        ev["error"] = "Claude requested permissions to read from x, but you haven't granted it yet."
        self.assertEqual(self.saga("hook", "falha", entrada=json.dumps(ev)), "")

    def test_codex_captura_leitura_em_powershell_em_portugues(self):
        ev = {"tool_name": "Bash", "tool_input": {"command": "Get-Content x.md"},
              "tool_response": {"exit_code": 1, "output": "Get-Content : Não é possível localizar o caminho 'x.md'"}}
        self.assertIn("erro novo", self.saga("hook", "falha", "--agente", "codex", entrada=json.dumps(ev)))

    def test_codex_recupera_falha_do_patch_no_modo_codigo(self):
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "Correspondência exata",
                  "--correcao", "releia o arquivo", "--sinal", "failed to find expected lines")
        gid = next(iter(self.nos()))
        transcript = self.home / "rollout.jsonl"
        registros = [
            {"type": "event_msg", "payload": {"type": "task_started", "turn_id": "turno"}},
            {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "c1",
                                                       "input": "await tools.apply_patch('CONTEUDO_PRIVADO')"}},
            {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c1",
                 "output": [{"type": "input_text", "text": "Script error:\napply_patch verification failed: Failed to find expected lines"}]}},
        ]
        transcript.write_text("\n".join(json.dumps(x) for x in registros))
        ev = {"transcript_path": str(transcript), "turn_id": "turno", "stop_hook_active": False}
        out = json.loads(self.saga("hook", "finalizacao", "--agente", "codex", entrada=json.dumps(ev)))
        self.assertEqual(out["decision"], "block")
        self.assertIn(gid, out["reason"])
        self.assertNotIn("CONTEUDO_PRIVADO", out["reason"])
        ev["stop_hook_active"] = True
        self.assertEqual(json.loads(self.saga("hook", "finalizacao", "--agente", "codex", entrada=json.dumps(ev))), {})
        ev["stop_hook_active"] = False
        registros.extend([
            {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "apply_patch", "call_id": "c2"}},
            {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c2", "output": "Success. Updated file"}},
        ])
        transcript.write_text("\n".join(json.dumps(x) for x in registros))
        self.assertEqual(json.loads(self.saga("hook", "finalizacao", "--agente", "codex", entrada=json.dumps(ev))), {})

    def test_codex_recupera_terminal_e_patch_sem_repetir_contexto(self):
        gid = self.geral()
        self.ps(gid)
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "Correspondência exata",
                  "--correcao", "releia o arquivo", "--sinal", "failed to find expected lines")
        patch_gid = next(n["id"] for n in self.nos().values() if n["erro"] == "Correspondência exata")
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "codex", "--erro",
                  "apply_patch verification failed: Failed to find expected lines", "--correcao", "ajuste a âncora",
                  "--sinal", "failed to find expected lines", "--liga", patch_gid)
        transcript = self.home / "rollout.jsonl"
        ev = {"transcript_path": str(transcript), "turn_id": "turno", "stop_hook_active": False}
        inicio = {"type": "event_msg", "payload": {"type": "task_started", "turn_id": "turno"}}
        comando = ["powershell.exe", "-Command", "a && b"]
        erro = "The token '&&' is not a valid statement separator"
        terminal = {"type": "event_msg", "payload": {"type": "item_completed", "turn_id": "turno",
                    "item": {"type": "CommandExecution", "command": comando, "exit_code": 1,
                             "status": "failed", "aggregated_output": erro}}}
        sucesso = {"type": "event_msg", "payload": {"type": "item_completed", "turn_id": "turno",
                    "item": {"type": "CommandExecution", "command": comando, "exit_code": 0,
                             "status": "completed", "aggregated_output": erro}}}
        patch = [
            {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "p1",
                                                       "input": "await tools.apply_patch('PRIVATE')"}},
            {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "p1",
                 "output": [{"type": "input_text", "text": "Script error:\napply_patch verification failed: Failed to find expected lines"}]}},
        ]

        def finalizar(registros):
            transcript.write_text("\n".join(json.dumps(x) for x in [inicio, *registros]))
            return json.loads(self.saga("hook", "finalizacao", "--agente", "codex", entrada=json.dumps(ev)))

        self.assertEqual(finalizar([sucesso]), {})
        self.assertEqual(finalizar([terminal, sucesso]), {})
        terminal_msg = finalizar([terminal])["reason"]
        self.assertIn(gid, terminal_msg)
        combined = finalizar([terminal, *patch])["reason"]
        self.assertIn(gid, combined)
        self.assertIn("Correspondência exata", combined)
        self.assertEqual(combined.count(patch_gid), 1)
        self.assertEqual(combined.count("Saga — erro"), 2)
        self.assertNotIn("PRIVATE", combined)
        ja_injetado = {"type": "response_item", "payload": {"type": "message", "role": "user",
                       "content": [{"type": "input_text", "text": terminal_msg}]}}
        self.assertEqual(finalizar([terminal, ja_injetado]), {})
        # A cauda do transcript pode começar pelo resultado estruturado do terminal.
        transcript.write_text("\n".join(json.dumps(x) for x in [terminal, ja_injetado]))
        self.assertEqual(json.loads(self.saga("hook", "finalizacao", "--agente", "codex", entrada=json.dumps(ev))), {})
        restantes = finalizar([terminal, ja_injetado, *patch])["reason"]
        self.assertNotIn(gid, restantes)
        self.assertIn("Correspondência exata", restantes)

    def test_claude_recupera_falha_edit_no_stop(self):
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "Correspondência exata",
                  "--correcao", "releia o arquivo", "--sinal", "string to replace not found")
        gid = next(iter(self.nos()))
        transcript = self.home / "claude.jsonl"
        registros = [
            {"type": "user", "message": {"role": "user", "content": "Edite o arquivo"}},
            {"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t1", "name": "Edit",
                 "input": {"file_path": "x.txt", "old_string": "CONTEUDO_PRIVADO", "new_string": "abc"}}]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
                 "content": "<tool_use_error>String to replace not found in file.\nString: CONTEUDO_PRIVADO</tool_use_error>"}]},
             "toolUseResult": "Error: String to replace not found in file.\nString: CONTEUDO_PRIVADO"},
        ]
        transcript.write_text("\n".join(json.dumps(x) for x in registros), encoding="utf-8")
        ev = {"transcript_path": str(transcript), "stop_hook_active": False}
        out = json.loads(self.saga("hook", "finalizacao", entrada=json.dumps(ev)))
        self.assertEqual(out["decision"], "block")
        self.assertIn(gid, out["reason"])
        self.assertNotIn("CONTEUDO_PRIVADO", out["reason"])
        ev["stop_hook_active"] = True
        self.assertEqual(self.saga("hook", "finalizacao", entrada=json.dumps(ev)).strip(), "")
        ev["stop_hook_active"] = False
        registros.extend([
            {"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t2", "name": "Edit", "input": {"file_path": "x.txt"}}]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t2", "is_error": False, "content": "ok"}]}},
        ])
        transcript.write_text("\n".join(json.dumps(x) for x in registros), encoding="utf-8")
        self.assertEqual(self.saga("hook", "finalizacao", entrada=json.dumps(ev)).strip(), "")
        # Novo turno do usuário limpa falha do turno anterior.
        registros_turno2 = registros[:3] + [{"type": "user", "message": {"role": "user", "content": "Outra pergunta"}}]
        transcript.write_text("\n".join(json.dumps(x) for x in registros_turno2), encoding="utf-8")
        self.assertEqual(self.saga("hook", "finalizacao", entrada=json.dumps(ev)).strip(), "")


class TestHooksSettings(Base):
    def settings(self):
        f = self.home / "settings.json"
        return json.loads(f.read_text()).get("hooks", {}) if f.exists() else {}

    def test_instalar_sem_previne_so_poe_falha(self):
        self.geral()
        self.saga("instalar")
        h = self.settings()
        self.assertEqual((self.home / "casa/.claude/skills/saga/SKILL.md").read_text(), "x")
        self.assertIn("PostToolUseFailure", h)
        self.assertIn("Stop", h)
        self.assertNotIn("PreToolUse", h)

    def test_previne_liga_e_arquivar_desliga(self):
        self.saga("instalar")
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "bash", "--erro", "rm perigoso",
                  "--previne", "rm -rf /$")
        self.assertIn("PreToolUse", self.settings())
        nid = next(iter(self.nos()))
        self.saga("editar", "--local", nid, "arquivado", "sim")
        self.assertNotIn("PreToolUse", self.settings())

    def test_nao_instala_sozinho_onde_nao_foi_instalada(self):
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "bash", "--erro", "x", "--previne", "x$")
        self.assertEqual(self.settings(), {})

    def test_preserva_outros_hooks(self):
        f = self.home / "settings.json"
        f.write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "outro"}]}]}}))
        self.saga("instalar")
        self.assertEqual(len(self.settings()["PreToolUse"]), 1)
        self.saga("registrar", "--local", "--escopo", "sistema", "--alvo", "bash", "--erro", "y", "--previne", "y$")
        self.assertEqual(len(self.settings()["PreToolUse"]), 2)
        nid = next(iter(self.nos()))
        self.saga("editar", "--local", nid, "previne", "")
        self.assertEqual(self.settings()["PreToolUse"][0]["hooks"][0]["command"], "outro")
        self.assertEqual(len(self.settings()["PreToolUse"]), 1)

    def test_instala_codex_e_antigravity_e_atualiza_previne(self):
        codex = self.home / "casa/.codex/hooks.json"
        agy = self.home / "casa/.gemini/config/hooks.json"
        outros_codex = {"hooks": {"Stop": [{"hooks": [{"command": "outro"}]}]}}
        outros_agy = {"outro": {"Stop": [{"command": "outro"}]}}
        codex.write_text(json.dumps(outros_codex))
        agy.write_text(json.dumps(outros_agy))
        self.saga("instalar")
        self.saga("instalar")
        for arquivo, grupo, matcher, agente in ((codex, "hooks", "^(Bash|apply_patch|Edit|Write)$", "codex"),
                                               (agy, "saga", "run_command|edit_file|write_file", "antigravity")):
            h = json.loads(arquivo.read_text())[grupo]
            self.assertNotIn("PreToolUse", h)
            self.assertEqual(len(h["PostToolUse"]), 1)
            self.assertEqual(h["PostToolUse"][0]["matcher"], matcher)
            self.assertIn("--agente " + agente, h["PostToolUse"][0]["hooks"][0]["command"])
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "teste", "--previne", "teste$")
        for arquivo, grupo in ((codex, "hooks"), (agy, "saga")):
            self.assertIn("PreToolUse", json.loads(arquivo.read_text())[grupo])
        nid = next(iter(self.nos()))
        self.saga("editar", "--local", nid, "arquivado", "sim")
        for arquivo, grupo in ((codex, "hooks"), (agy, "saga")):
            self.assertNotIn("PreToolUse", json.loads(arquivo.read_text())[grupo])
        stop = json.loads(codex.read_text())["hooks"]["Stop"]
        self.assertEqual(stop[0], outros_codex["hooks"]["Stop"][0])
        self.assertIn("hook finalizacao", stop[1]["hooks"][0]["command"])
        self.assertEqual(json.loads(agy.read_text())["outro"], outros_agy["outro"])

    def test_atualiza_matcher_antigo_e_preserva_hook_compartilhado(self):
        p = self.home / "casa/.gemini/config/hooks.json"
        saga = {"type": "command", "command": 'python3 "saga.py" hook falha --agente antigravity'}
        outro = {"type": "command", "command": "outro"}
        p.write_text(json.dumps({"saga": {"PostToolUse": [{"matcher": "run_command", "hooks": [saga, outro]}]}}))
        self.saga("registrar", "--local", "--escopo", "geral", "--erro", "teste")
        h = json.loads(p.read_text())["saga"]["PostToolUse"]
        self.assertEqual(h[0], {"matcher": "run_command", "hooks": [outro]})
        self.assertEqual(h[1]["matcher"], "run_command|edit_file|write_file")
        self.assertIn("hook invocacao", json.loads(p.read_text())["saga"]["PreInvocation"][0]["command"])
        antes = p.read_bytes()
        self.saga("instalar")
        self.assertEqual(p.read_bytes(), antes)


class TestDadosReais(unittest.TestCase):
    def test_jsonl_valido_e_ligacoes_existem(self):
        nos = {}
        for f in (RAIZ / "dados").glob("*.jsonl"):
            esc = f.stem
            for l in f.read_text(encoding="utf-8").splitlines():
                n = json.loads(l)
                self.assertEqual(n["escopo"], esc)
                self.assertTrue(n["id"].startswith({"geral": "G-", "sistema": "S-", "linguagem": "L-"}[esc]))
                nos[n["id"]] = n
        for n in nos.values():
            for lid in n.get("liga", []):
                self.assertIn(lid, nos, f"{n['id']} liga a {lid} inexistente")


if __name__ == "__main__":
    unittest.main()
