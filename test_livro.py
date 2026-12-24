"""Testes automáticos. Correr com:  python -m unittest -v"""
import json
import os
import tempfile
import unittest

import livro_lotes as B
import livro_turno as A
import recuperacao as R


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def escrever(caminho, linhas):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


class Base(unittest.TestCase):
    def setUp(self):
        self._pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self._pasta.cleanup)
        self.f = os.path.join(self._pasta.name, "registo.jsonl")
        self.selo_f = os.path.join(self._pasta.name, "registo.selo.json")


class TestAbordagemA(Base):
    def preparar(self, n=200):
        for k in range(1, n + 1):
            A.acrescentar(self.f, f"18:{k % 60:02d}", f"Evento {k}")
        return A.selar(self.f, self.selo_f)

    def test_normal_registo_integro(self):
        selo = self.preparar()
        ok, msg = A.verificar(self.f, selo)
        self.assertTrue(ok, msg)
        self.assertIn("200", msg)

    def test_alteracao_aponta_linha_57(self):
        selo = self.preparar()
        linhas = A.ler_linhas(self.f)
        e = json.loads(linhas[56])
        e["texto"] = "ALTERADO"
        linhas[56] = json.dumps(e, ensure_ascii=False)
        escrever(self.f, linhas)
        ok, msg = A.verificar(self.f, selo)
        self.assertFalse(ok)
        self.assertIn("57", msg)

    def test_truncagem_so_detetada_com_selo(self):
        selo = self.preparar()
        escrever(self.f, A.ler_linhas(self.f)[:-5])
        self.assertTrue(A.verificar(self.f)[0])          # sem selo passa (limite)
        ok, msg = A.verificar(self.f, selo)               # com selo é detetada
        self.assertFalse(ok)
        self.assertIn("200", msg)

    def test_linha_incompleta_e_sinalizada(self):
        self.preparar(10)
        with open(self.f, "a", encoding="utf-8") as fh:
            fh.write('{"indice": 11, "hora": "19:0')
        ok, msg = A.verificar(self.f)
        self.assertFalse(ok)
        self.assertIn("incompleta", msg)

    def test_cadeia_continua_apos_acrescentar(self):
        self.preparar(5)
        A.acrescentar(self.f, "19:00", "mais uma")
        self.assertTrue(A.verificar(self.f)[0])


class TestAbordagemB(Base):
    chave = b"chave-de-teste"

    def preparar(self, n=200, lote=50):
        return B.gerar(self.f, self.chave, n, lote)

    def test_normal_registo_integro(self):
        ancora = self.preparar()
        ok, msg = B.verificar(self.f, self.chave, ancora)
        self.assertTrue(ok, msg)
        self.assertIn("4 lotes", msg)

    def test_alteracao_aponta_o_lote_nao_a_linha(self):
        ancora = self.preparar()
        linhas = B.ler_linhas(self.f)
        idx = next(k for k, l in enumerate(linhas) if '"indice": 57,' in l)
        e = json.loads(linhas[idx])
        e["texto"] = "ALTERADO"
        linhas[idx] = json.dumps(e, ensure_ascii=False)
        escrever(self.f, linhas)
        ok, msg = B.verificar(self.f, self.chave, ancora)
        self.assertFalse(ok)
        self.assertIn("51 a 100", msg)

    def test_chave_errada_falha(self):
        ancora = self.preparar()
        self.assertFalse(B.verificar(self.f, b"outra", ancora)[0])

    def test_ultimo_lote_apagado_so_detetado_com_ancora(self):
        ancora = self.preparar()
        escrever(self.f, B.ler_linhas(self.f)[:-51])
        self.assertTrue(B.verificar(self.f, self.chave)[0])
        self.assertFalse(B.verificar(self.f, self.chave, ancora)[0])

    def test_entradas_sem_selo_geram_aviso(self):
        self.preparar(120, 50)       # 2 lotes selados + 20 entradas abertas
        ok, msg = B.verificar(self.f, self.chave)
        self.assertTrue(ok)
        self.assertIn("20 entradas finais sem selo", msg)


class TestRecuperacao(Base):
    def preparar(self, n=50):
        for k in range(1, n + 1):
            A.acrescentar(self.f, f"18:{k % 60:02d}", f"Evento {k}")

    def test_recupera_ultima_linha_incompleta(self):
        self.preparar()
        with open(self.f, "a", encoding="utf-8") as fh:
            fh.write('{"indice": 51, "hora": "19:01", "texto": "Even')
        recuperado, _ = R.recuperar(self.f)
        self.assertTrue(recuperado)
        self.assertTrue(os.path.exists(self.f + ".incompleta"))
        self.assertIn("50", A.verificar(self.f)[1])
        A.acrescentar(self.f, "19:02", "retomado")
        self.assertTrue(A.verificar(self.f)[0])

    def test_recupera_falta_de_fim_de_linha(self):
        self.preparar()
        with open(self.f, "rb+") as fh:
            fh.seek(-1, os.SEEK_END)
            fh.truncate()
        self.assertTrue(R.recuperar(self.f)[0])
        self.assertTrue(A.verificar(self.f)[0])
        self.assertFalse(os.path.exists(self.f + ".incompleta"))

    def test_recusa_dano_a_meio_e_nao_altera_o_ficheiro(self):
        self.preparar()
        linhas = A.ler_linhas(self.f)
        linhas[19] = linhas[19][:30]
        escrever(self.f, linhas)
        antes = ler_bytes(self.f)
        recuperado, msg = R.recuperar(self.f)
        self.assertFalse(recuperado)
        self.assertIn("Não recuperável", msg)
        self.assertEqual(antes, ler_bytes(self.f))
        self.assertFalse(os.path.exists(self.f + ".incompleta"))

    def test_registo_integro_nada_a_recuperar(self):
        self.preparar()
        recuperado, msg = R.recuperar(self.f)
        self.assertFalse(recuperado)
        self.assertIn("Nada a recuperar", msg)


if __name__ == "__main__":
    unittest.main()