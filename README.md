# Livro de Turno Verificável

Registo de incidentes de rede e eventos de autenticação com deteção de adulteração e de truncagem.

Projeto individual M2 · Redes e Cibersegurança.

## Problema

Num laboratório, a técnica de turno regista incidentes e o turno seguinte precisa de confiar nesse registo. Um ficheiro editável não mostra se uma linha foi alterada ou se as últimas foram apagadas.

## Ideia

Cada entrada inclui o hash da anterior (encadeamento de hashes). Alterar uma linha quebra a cadeia a partir dela. No fim do turno é gerado um selo de passagem com o número de entradas e o último hash, que permite detetar a truncagem.

## Decisão em estudo

| Abordagem | Descrição |
|-----------|-----------|
| A | Encadeamento de hashes com selo de passagem de turno |
| B | Lotes de N entradas selados com assinatura ou HMAC |

Critérios de comparação: localização da alteração, deteção de truncagem, tempo de verificação e espaço em disco, esforço de operação.

## Estado atual

- [x] Formato da entrada e hash encadeado
- [ ] Armazenamento em JSONL
- [ ] Comando de verificação
- [ ] Selo de passagem de turno
- [ ] Abordagem B (versão mínima)
- [ ] Testes e medições

## Como correr

Requer Python 3.

```
python livro_turno.py
```

O programa cria duas entradas encadeadas e mostra que alterar a primeira quebra a cadeia.

## Limites conhecidos

O protótipo deteta adulteração, não a impede. Fica fora do âmbito a proteção contra um administrador que reescreva o registo e o selo (melhoria futura: enviar o selo por um canal independente).

## Dados

Todos os dados são fictícios.