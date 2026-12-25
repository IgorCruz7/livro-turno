"""Abordagem B: lotes de N entradas, cada lote selado com HMAC-SHA256.

Ficheiro JSONL com dois tipos de linha:
  {"tipo": "entrada", "indice": ..., "hora": ..., "texto": ...}
  {"tipo": "selo", "lote": k, "primeiro": i, "ultimo": j, "hmac": "..."}
O selo de um lote cobre o número do lote, o intervalo de índices e o
conteúdo exato das linhas das entradas. As entradas do lote em curso
(ainda sem selo) não estão protegidas.
"""
import hashlib
import hmac
import json
import os

# Chave de DEMONSTRAÇÃO. Numa utilização real vem do ambiente, nunca do código.
CHAVE_DEMO = b"chave-de-demonstracao"


def obter_chave():
    return os.environ.get("LIVRO_CHAVE", "").encode("utf-8") or CHAVE_DEMO


def _hmac_lote(chave, lote, primeiro, ultimo, linhas):
    corpo = hashlib.sha256("\n".join(linhas).encode("utf-8")).hexdigest()
    msg = f"{lote}|{primeiro}|{ultimo}|{corpo}".encode("utf-8")
    return hmac.new(chave, msg, hashlib.sha256).hexdigest()


def gerar(caminho, chave, n, tamanho_lote=100):
    """Gera n entradas fictícias e sela cada lote completo."""
    lote, pendentes = 1, []
    with open(caminho, "w", encoding="utf-8") as f:
        for i in range(1, n + 1):
            e = {"tipo": "entrada", "indice": i,
                 "hora": f"18:{i % 60:02d}", "texto": f"Evento fictício {i}"}
            linha = json.dumps(e, ensure_ascii=False)
            f.write(linha + "\n")
            pendentes.append(linha)
            if len(pendentes) == tamanho_lote:
                selo = {"tipo": "selo", "lote": lote,
                        "primeiro": i - tamanho_lote + 1, "ultimo": i,
                        "hmac": _hmac_lote(chave, lote, i - tamanho_lote + 1, i, pendentes)}
                f.write(json.dumps(selo) + "\n")
                lote, pendentes = lote + 1, []
    return {"lotes": lote - 1, "entradas": n}


def ler_linhas(caminho):
    with open(caminho, encoding="utf-8") as f:
        return [l for l in f.read().splitlines() if l.strip()]


def verificar(caminho, chave, ancora=None):
    """Devolve (ok, mensagem). Aponta o primeiro lote alterado."""
    lote_esperado, pendentes, total_entradas, ultimo_indice = 1, [], 0, 0
    for i, linha in enumerate(ler_linhas(caminho), start=1):
        try:
            r = json.loads(linha)
        except json.JSONDecodeError:
            return False, f"Linha {i} ilegível ou incompleta"
        if not isinstance(r, dict):
            return False, f"Linha {i} inválida (não é um registo)"
        if r.get("tipo") == "entrada":
            pendentes.append(linha)
            total_entradas += 1
        elif r.get("tipo") == "selo":
            if not pendentes:
                return False, f"Lote {r.get('lote')} sem entradas (linha {i})"
            try:
                ok_numero = r["lote"] == lote_esperado
                ok_hmac = hmac.compare_digest(
                    r["hmac"], _hmac_lote(chave, r["lote"], r["primeiro"], r["ultimo"], pendentes))
            except (KeyError, TypeError):  # selo com campos em falta
                return False, f"Selo na linha {i} inválido (campos em falta)"
            if not ok_numero or not ok_hmac:
                return False, (f"Lote {lote_lido(r, lote_esperado)} alterado ou fora de sequência "
                               f"(entradas {r['primeiro']} a {r['ultimo']})")
            lote_esperado, pendentes = lote_esperado + 1, []
        else:
            return False, f"Linha {i} com tipo desconhecido"
    if ancora is not None:
        if lote_esperado - 1 != ancora["lotes"] or total_entradas != ancora["entradas"]:
            return False, (f"Truncagem ou divergência: a âncora indica {ancora['lotes']} lotes e "
                           f"{ancora['entradas']} entradas, o ficheiro tem {lote_esperado - 1} lotes "
                           f"e {total_entradas} entradas")
    aviso = (f"; ATENÇÃO: {len(pendentes)} entradas finais sem selo (não protegidas)"
             if pendentes else "")
    return True, f"Íntegro ({lote_esperado - 1} lotes, {total_entradas} entradas{aviso})"


def lote_lido(r, esperado):
    return r["lote"] if r["lote"] == esperado else f"{esperado} (selo traz o n.º {r['lote']})"


if __name__ == "__main__":
    chave, ficheiro = obter_chave(), "demo_lotes.jsonl"

    def preparar():
        return gerar(ficheiro, chave, 200, tamanho_lote=50)

    ancora = preparar()
    print("1. Normal:", verificar(ficheiro, chave, ancora))

    linhas = ler_linhas(ficheiro)
    idx = next(k for k, l in enumerate(linhas) if '"indice": 57,' in l)
    e = json.loads(linhas[idx])
    e["texto"] = "TEXTO ALTERADO"
    linhas[idx] = json.dumps(e, ensure_ascii=False)
    with open(ficheiro, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print("2. Alteração entrada 57:", verificar(ficheiro, chave, ancora))

    ancora = preparar()
    restantes = ler_linhas(ficheiro)[:-5]
    with open(ficheiro, "w", encoding="utf-8") as f:
        f.write("\n".join(restantes) + "\n")
    print("3a. Truncagem (5 linhas) sem âncora:", verificar(ficheiro, chave))
    print("3b. Truncagem (5 linhas) com âncora:", verificar(ficheiro, chave, ancora))

    ancora = preparar()
    restantes = ler_linhas(ficheiro)[:-51]
    with open(ficheiro, "w", encoding="utf-8") as f:
        f.write("\n".join(restantes) + "\n")
    print("4a. Último lote apagado sem âncora:", verificar(ficheiro, chave))
    print("4b. Último lote apagado com âncora:", verificar(ficheiro, chave, ancora))

    ancora = preparar()
    print("5. Chave errada:", verificar(ficheiro, b"outra-chave", ancora))