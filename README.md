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
- [x] Armazenamento em JSONL
- [x] Comando de verificação
- [x] Selo de passagem de turno
- [ ] Abordagem B (versão mínima)
- [ ] Medições de tempo e espaço (1 000, 10 000 e 100 000 entradas)
- [ ] Caso de recuperação (última linha incompleta)

## Como correr

Requer Python 3 (sem dependências externas).

```
python livro_turno.py
```

O programa gera 200 entradas fictícias em `demo.jsonl`, cria o selo em `demo.selo.json` e executa três cenários:

1. **Normal:** o registo verifica como íntegro.
2. **Alteração:** a linha 57 é modificada e a verificação aponta a linha 57.
3. **Truncagem:** as últimas 5 linhas são apagadas. Sem o selo, o registo parece íntegro (195 entradas, cadeia válida). Com o selo, a divergência é detetada.

A saída esperada está em `evidencia_demo.txt`.

## Resultado da demo

```
1. Normal: (True, 'Íntegro (200 entradas)')
2. Alteração linha 57: (False, 'Primeira linha alterada: 57')
3a. Truncagem sem selo: (True, 'Íntegro (195 entradas)')
3b. Truncagem com selo: (False, 'Truncagem ou divergência: o selo indica 200 entradas, o ficheiro tem 195')
```

## Limites conhecidos

O protótipo deteta adulteração, não a impede. A cadeia de hashes sozinha não deteta o apagamento das últimas linhas: isso exige o selo. Fica fora do âmbito a proteção contra um administrador que reescreva o registo e o selo (melhoria futura: enviar o selo por um canal independente).

## Dados

Todos os dados são fictícios.