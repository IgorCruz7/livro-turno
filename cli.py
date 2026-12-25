"""Interface de linha de comandos do Livro de Turno Verificável (abordagem A).

  python cli.py registar "Serviço de catálogo sem resposta"
  python cli.py selar            # fim de turno: guarda n.º de entradas + último hash
  python cli.py verificar        # turno seguinte: verifica registo e selo
  python cli.py recuperar        # após um corte: recupera a última linha incompleta

Ficheiros por omissão: livro.jsonl e livro.selo.json (opções --registo, --selo).
"""
import argparse
import json
import os
import sys
from datetime import datetime

import livro_turno as A
import recuperacao as R


def _ler_selo(caminho):
    if not os.path.exists(caminho):
        return None
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    p = argparse.ArgumentParser(description="Livro de turno verificável")
    p.add_argument("--registo", default="livro.jsonl")
    p.add_argument("--selo", default="livro.selo.json")
    sub = p.add_subparsers(dest="comando", required=True)
    r = sub.add_parser("registar", help="acrescenta uma entrada")
    r.add_argument("texto")
    r.add_argument("--hora", default=None, help="HH:MM (por omissão, a hora atual)")
    sub.add_parser("selar", help="selo de passagem de turno")
    sub.add_parser("verificar", help="verifica o registo (e o selo, se existir)")
    sub.add_parser("recuperar", help="recupera uma última linha incompleta")
    a = p.parse_args(argv)

    if a.comando == "registar":
        linhas = A.ler_linhas(a.registo)
        if linhas:
            ok, msg = A.verificar(a.registo)
            if not ok:  # não acrescentar sobre um registo danificado
                print(f"Registo não aceita novas entradas: {msg}. "
                      f"Corra 'recuperar' ou investigue antes de continuar.")
                return 1
        hora = a.hora or datetime.now().strftime("%H:%M")
        e = A.acrescentar(a.registo, hora, a.texto)
        print(f"Entrada {e['indice']} registada ({e['hash'][:12]}…)")
        return 0
    if a.comando == "selar":
        try:
            selo = A.selar(a.registo, a.selo)
        except (ValueError, json.JSONDecodeError, KeyError) as exc:
            print(f"Não foi possível selar: {exc}")
            return 1
        print(f"Selo criado: {selo['entradas']} entradas, último hash {selo['ultimo_hash'][:12]}…")
        return 0
    if a.comando == "verificar":
        if not os.path.exists(a.registo):
            print("Registo inexistente")
            return 1
        selo = _ler_selo(a.selo)
        ok, msg = A.verificar(a.registo, selo)
        aviso = "" if selo else " (sem selo: a truncagem não pode ser detetada)"
        print(("OK: " if ok else "FALHA: ") + msg + aviso)
        return 0 if ok else 1
    ok, msg = R.recuperar(a.registo)
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())