import hashlib
import json
import os

GENESIS = "0" * 64


def hash_entrada(indice, hora, texto, hash_anterior):
    conteudo = f"{indice}|{hora}|{texto}|{hash_anterior}"
    return hashlib.sha256(conteudo.encode("utf-8")).hexdigest()


def nova_entrada(indice, hora, texto, hash_anterior):
    return {
        "indice": indice,
        "hora": hora,
        "texto": texto,
        "hash_anterior": hash_anterior,
        "hash": hash_entrada(indice, hora, texto, hash_anterior),
    }


def ler_linhas(caminho):
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8") as f:
        return [l for l in f.read().splitlines() if l.strip()]


def acrescentar(caminho, hora, texto):
    """Acrescenta uma entrada ao ficheiro JSONL, encadeada à anterior."""
    linhas = ler_linhas(caminho)
    if linhas:
        ultima = json.loads(linhas[-1])
        indice, anterior = ultima["indice"] + 1, ultima["hash"]
    else:
        indice, anterior = 1, GENESIS
    entrada = nova_entrada(indice, hora, texto, anterior)
    with open(caminho, "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return entrada


def selar(caminho, destino):
    """Selo de passagem de turno: número de entradas e último hash."""
    linhas = ler_linhas(caminho)
    if not linhas:
        raise ValueError("Registo vazio: não há nada para selar")
    selo = {"entradas": len(linhas), "ultimo_hash": json.loads(linhas[-1])["hash"]}
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(selo, f)
    return selo


def verificar(caminho, selo=None):
    """Devolve (ok, mensagem). Aponta a primeira linha alterada."""
    anterior = GENESIS
    n = 0
    for i, linha in enumerate(ler_linhas(caminho), start=1):
        try:
            e = json.loads(linha)
        except json.JSONDecodeError:
            return False, f"Linha {i} ilegível ou incompleta"
        try:
            esperado = hash_entrada(e["indice"], e["hora"], e["texto"], e["hash_anterior"])
            alterada = e["indice"] != i or e["hash_anterior"] != anterior or e["hash"] != esperado
        except (KeyError, TypeError):  # campos em falta ou linha que não é uma entrada
            alterada = True
        if alterada:
            return False, f"Primeira linha alterada: {i}"
        anterior = e["hash"]
        n = i
    if selo is not None:
        if n != selo["entradas"] or anterior != selo["ultimo_hash"]:
            return False, (f"Truncagem ou divergência: o selo indica "
                           f"{selo['entradas']} entradas, o ficheiro tem {n}")
    return True, f"Íntegro ({n} entradas)"


if __name__ == "__main__":
    ficheiro, selo_f = "demo.jsonl", "demo.selo.json"

    def preparar():
        for f in (ficheiro, selo_f):
            if os.path.exists(f):
                os.remove(f)
        for k in range(1, 201):
            acrescentar(ficheiro, f"18:{k % 60:02d}", f"Evento fictício {k}")
        return selar(ficheiro, selo_f)

    selo = preparar()
    print("1. Normal:", verificar(ficheiro, selo))

    # Falha: alterar a linha 57
    linhas = ler_linhas(ficheiro)
    e = json.loads(linhas[56])
    e["texto"] = "TEXTO ALTERADO"
    linhas[56] = json.dumps(e, ensure_ascii=False)
    with open(ficheiro, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print("2. Alteração linha 57:", verificar(ficheiro, selo))

    # Falha: truncagem das últimas 5 linhas
    selo = preparar()
    linhas = ler_linhas(ficheiro)[:-5]
    with open(ficheiro, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print("3a. Truncagem sem selo:", verificar(ficheiro))
    print("3b. Truncagem com selo:", verificar(ficheiro, selo))