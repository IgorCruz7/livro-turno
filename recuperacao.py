"""Caso de recuperação da abordagem A: última linha incompleta (corte de energia).

Regra de segurança: só se recupera se o dano estiver na ÚLTIMA linha e tudo o
que a precede verificar. O fragmento nunca é apagado em silêncio: é guardado
num ficheiro .incompleta para que fique registo do que aconteceu.
Se o dano estiver a meio do ficheiro, não se recupera (pode ser adulteração).
"""
import json
import os

from livro_turno import GENESIS, acrescentar, hash_entrada, selar, verificar


def _linhas_brutas(caminho):
    with open(caminho, "rb") as f:
        return f.read().decode("utf-8", errors="replace").split("\n")


def recuperar(caminho):
    """Devolve (recuperado, mensagem). Só mexe no ficheiro se for seguro."""
    partes = _linhas_brutas(caminho)
    termina_em_newline = partes[-1] == ""
    linhas = [l for l in partes if l.strip()]
    if not linhas:
        return False, "Ficheiro vazio: nada a recuperar"

    ok_resto, msg_resto = _verificar_linhas(linhas[:-1])
    if not ok_resto:
        return False, f"Não recuperável: o dano não está só na última linha ({msg_resto})"

    ultima_ok = _linha_valida(linhas[-1], linhas[:-1])
    if ultima_ok and termina_em_newline:
        return False, "Nada a recuperar: o registo termina corretamente"
    if ultima_ok:  # entrada completa, faltou só o fim de linha
        with open(caminho, "a", encoding="utf-8") as f:
            f.write("\n")
        return True, "Última entrada completa; acrescentado o fim de linha em falta"

    with open(caminho + ".incompleta", "w", encoding="utf-8") as f:
        f.write(linhas[-1] + "\n")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("".join(l + "\n" for l in linhas[:-1]))
    return True, (f"Linha {len(linhas)} incompleta guardada em "
                  f"{os.path.basename(caminho)}.incompleta; registo retomado com "
                  f"{len(linhas) - 1} entradas")


def _linha_valida(linha, anteriores):
    try:
        e = json.loads(linha)
        anterior = json.loads(anteriores[-1])["hash"] if anteriores else GENESIS
        return (e["indice"] == len(anteriores) + 1 and e["hash_anterior"] == anterior
                and e["hash"] == hash_entrada(e["indice"], e["hora"], e["texto"], anterior))
    except (json.JSONDecodeError, KeyError, TypeError):
        return False


def _verificar_linhas(linhas):
    anteriores = []
    for i, l in enumerate(linhas, start=1):
        if not _linha_valida(l, anteriores):
            return False, f"linha {i}"
        anteriores.append(l)
    return True, "ok"


if __name__ == "__main__":
    f, selo_f = "demo_recuperacao.jsonl", "demo_recuperacao.selo.json"

    def limpar():
        for x in (f, f + ".incompleta", selo_f):
            if os.path.exists(x):
                os.remove(x)

    def preparar(n=200):
        limpar()
        for k in range(1, n + 1):
            acrescentar(f, f"18:{k % 60:02d}", f"Evento fictício {k}")

    # 1. Corte de energia a meio da entrada 201
    preparar()
    with open(f, "a", encoding="utf-8") as fh:
        fh.write('{"indice": 201, "hora": "19:01", "texto": "Evento fic')
    print("1a. Antes de recuperar:", verificar(f))
    print("1b. Recuperação:", recuperar(f))
    print("1c. Depois de recuperar:", verificar(f))
    acrescentar(f, "19:02", "Registo retomado após o corte")
    print("1d. Após retomar o registo:", verificar(f))
    selo = selar(f, selo_f)
    print("1e. Com selo de turno:", verificar(f, selo))

    # 2. Entrada completa a que faltou só o fim de linha
    preparar()
    with open(f, "rb+") as fh:
        fh.seek(-1, os.SEEK_END)
        fh.truncate()
    print("2a. Recuperação (falta só o \\n):", recuperar(f))
    print("2b. Depois:", verificar(f))

    # 3. Limite: dano a meio do ficheiro -> NÃO se recupera
    preparar()
    with open(f, encoding="utf-8") as fh:
        linhas = fh.read().splitlines()
    linhas[99] = linhas[99][:40]
    with open(f, "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas) + "\n")
    print("3a. Dano na linha 100:", verificar(f))
    print("3b. Recuperação recusada:", recuperar(f))
    print("3c. Ficheiro ficou intacto (sem .incompleta):", not os.path.exists(f + ".incompleta"))

    # 4. Ficheiro já íntegro
    preparar()
    print("4. Nada a recuperar:", recuperar(f))
    limpar()