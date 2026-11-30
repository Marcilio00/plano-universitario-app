"""Testes funcionais da API (Quadro 10 da monografia).
Rode com:  python testes_api.py
Usa um banco temporário; não altera plano_universitario.db."""
import io, os, sqlite3, tempfile
import app as appmod

appmod.DB_PATH = os.path.join(tempfile.mkdtemp(), "teste.db")
appmod.init_db()
c = appmod.app.test_client()
U = "UEMG — Universidade do Estado de Minas Gerais"
ok = True


def check(nome, cond):
    global ok
    ok &= bool(cond)
    print(("PASSOU  " if cond else "FALHOU  ") + nome)


def cad(inst):
    return c.post("/api/estudantes/cadastro", json={"nome": "Teste", "instituicao": inst, "curso": "EC"}).get_json()["id"]


def ver(i, arquivo=True):
    d = {"comprovante": (io.BytesIO(b"pdf"), "m.pdf")} if arquivo else {}
    return c.post(f"/api/estudantes/{i}/verificar", data=d, content_type="multipart/form-data").get_json()


check("RF01 cadastro sem nome é recusado (400)", c.post("/api/estudantes/cadastro", json={"instituicao": U}).status_code == 400)
a = cad(U)
check("RF01 cadastro válido cria o estudante", a)
check("RF03/RF04 instituição conveniada com arquivo ativa o plano", ver(a)["plano_ativo"] is True)
check("RF03 instituição não conveniada é recusada", ver(cad("Outra"))["plano_ativo"] is False)
check("RF02 envio sem arquivo é recusado", ver(cad(U), arquivo=False)["plano_ativo"] is False)
check("RF06 status do estudante aprovado", c.get(f"/api/estudantes/{a}/status").get_json()["plano_ativo"] is True)
v = c.post("/api/viagens", json={"estudante_id": a, "valor_tarifa": 20}).get_json()
check("RF05 desconto aplicado (6,00) e estudante paga 14,00", v["desconto_aplicado"] == 6.0 and v["valor_pago_pelo_estudante"] == 14.0)
check("RF05 repasse ao motorista permanece integral (20,00)", v["repasse_ao_motorista"] == 20)
semplano = c.post("/api/viagens", json={"estudante_id": cad("Outra"), "valor_tarifa": 20}).get_json()
check("RF05 sem plano a tarifa é integral", semplano["desconto_aplicado"] == 0)
conn = sqlite3.connect(appmod.DB_PATH)
conn.execute("UPDATE estudante SET data_revalidacao='2000-01-01T00:00:00' WHERE id=?", (a,))
conn.commit(); conn.close()
check("RF07 vínculo vencido muda o status para expirado", c.get(f"/api/estudantes/{a}/status").get_json()["status_vinculo"] == "expirado")
check("RF07 viagem após o vencimento sai sem desconto", c.post("/api/viagens", json={"estudante_id": a, "valor_tarifa": 20}).get_json()["desconto_aplicado"] == 0)
check("RNF03 viagem com valor inválido retorna 400", c.post("/api/viagens", json={"estudante_id": a, "valor_tarifa": -5}).status_code == 400)
check("RNF03 estudante inexistente retorna 404", c.get("/api/estudantes/x/status").status_code == 404)
print("\nTODOS OS TESTES PASSARAM" if ok else "\nHÁ TESTES FALHANDO")
