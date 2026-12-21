"""Compara A (cadeia + selo) e B (lotes + HMAC): tempo de verificação e espaço."""
import json
import os
import tempfile
import time

import livro_lotes as B
from livro_turno import GENESIS, nova_entrada, selar, verificar as verificar_a

TAMANHOS = [1_000, 10_000, 100_000]
TAMANHO_LOTE = 100
REPETICOES = 3


def gerar_a(caminho, n):
    anterior = GENESIS
    with open(caminho, "w", encoding="utf-8") as f:
        for i in range(1, n + 1):
            e = nova_entrada(i, f"18:{i % 60:02d}", f"Evento fictício {i}", anterior)
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
            anterior = e["hash"]


def melhor_tempo(fn):
    tempos = []
    for _ in range(REPETICOES):
        t0 = time.perf_counter()
        ok, _ = fn()
        tempos.append(time.perf_counter() - t0)
        assert ok, "O registo gerado devia ser íntegro"
    return min(tempos)


def medir(n):
    chave = B.CHAVE_DEMO
    with tempfile.TemporaryDirectory() as pasta:
        fa, sa = os.path.join(pasta, "a.jsonl"), os.path.join(pasta, "a.selo.json")
        fb = os.path.join(pasta, "b.jsonl")
        gerar_a(fa, n)
        selo = selar(fa, sa)
        ancora = B.gerar(fb, chave, n, TAMANHO_LOTE)
        ta = melhor_tempo(lambda: verificar_a(fa, selo))
        tb = melhor_tempo(lambda: B.verificar(fb, chave, ancora))
        ea = os.path.getsize(fa) + os.path.getsize(sa)
        eb = os.path.getsize(fb)
        return ta, ea, tb, eb


if __name__ == "__main__":
    print(f"A: cadeia + selo | B: lotes de {TAMANHO_LOTE} + HMAC-SHA256")
    print(f"{'Entradas':>9} | {'A tempo (s)':>11} | {'B tempo (s)':>11} | "
          f"{'A KB':>9} | {'B KB':>9}")
    print("-" * 62)
    for n in TAMANHOS:
        ta, ea, tb, eb = medir(n)
        print(f"{n:>9} | {ta:>11.4f} | {tb:>11.4f} | {ea/1024:>9.1f} | {eb/1024:>9.1f}")