import os
import time
import tempfile

from livro_turno import acrescentar, selar, verificar, nova_entrada, GENESIS
import json

TAMANHOS = [1_000, 10_000, 100_000]
REPETICOES = 3


def gerar(caminho, n):
    """Gera n entradas encadeadas de uma só vez (muito mais rápido que
    chamar acrescentar() n vezes, que relê o ficheiro a cada entrada)."""
    anterior = GENESIS
    with open(caminho, "w", encoding="utf-8") as f:
        for i in range(1, n + 1):
            e = nova_entrada(i, f"18:{i % 60:02d}", f"Evento fictício {i}", anterior)
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
            anterior = e["hash"]


def medir(n):
    with tempfile.TemporaryDirectory() as pasta:
        ficheiro = os.path.join(pasta, "registo.jsonl")
        selo_f = os.path.join(pasta, "registo.selo.json")
        gerar(ficheiro, n)
        selo = selar(ficheiro, selo_f)

        tempos = []
        for _ in range(REPETICOES):
            t0 = time.perf_counter()
            ok, _msg = verificar(ficheiro, selo)
            tempos.append(time.perf_counter() - t0)
            assert ok, "O registo gerado devia ser íntegro"

        tamanho = os.path.getsize(ficheiro) + os.path.getsize(selo_f)
        return min(tempos), tamanho


if __name__ == "__main__":
    print("Abordagem A: encadeamento de hashes + selo")
    print(f"{'Entradas':>10} | {'Verificação (s)':>16} | {'Espaço (KB)':>12}")
    print("-" * 45)
    for n in TAMANHOS:
        t, b = medir(n)
        print(f"{n:>10} | {t:>16.4f} | {b / 1024:>12.1f}")