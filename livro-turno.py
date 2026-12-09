import hashlib
import json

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

if __name__ == "__main__":
    e1 = nova_entrada(1, "18:00", "Serviço de catálogo sem resposta", "0" * 64)
    e2 = nova_entrada(2, "18:10", "Serviço reposto", e1["hash"])
    print(json.dumps(e1, indent=2, ensure_ascii=False))
    print(json.dumps(e2, indent=2, ensure_ascii=False))

    # alterar a primeira entrada muda o hash que a segunda deveria ter
    e1_alterada = nova_entrada(1, "18:00", "Texto alterado", "0" * 64)
    print("Cadeia quebrada:", e1_alterada["hash"] != e2["hash_anterior"])