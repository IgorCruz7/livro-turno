# Livro de Turno Verificável

Registo de incidentes de rede e eventos de autenticação com deteção de adulteração e de truncagem.

Projeto individual M2 · Redes e Cibersegurança · Tópicos Avançados de Computação.

## Problema

Num laboratório, o técnico de turno regista incidentes e o turno seguinte precisa de confiar nesse registo. Um ficheiro editável não mostra se uma linha foi alterada ou se as últimas foram apagadas.

## Ideia

Cada entrada inclui o hash da anterior (encadeamento de hashes). Alterar uma linha quebra a cadeia a partir dela. No fim do turno é gerado um selo de passagem com o número de entradas e o último hash, que permite detetar a truncagem.

O protótipo **deteta** adulteração, não a impede.

## Requisitos e instalação

- Python 3 (testado com 3.12).
- Sem dependências externas: só biblioteca padrão (`hashlib`, `hmac`, `json`, `argparse`, `unittest`).
- Não é preciso instalar nada. Basta clonar o repositório e correr os comandos abaixo na pasta do projeto.

## Utilização (interface de linha de comandos)

```
python cli.py registar "Serviço de catálogo sem resposta"   # técnico de turno
python cli.py selar                                          # fim de turno
python cli.py verificar                                      # turno seguinte
python cli.py recuperar                                      # após um corte de energia
```

Por omissão usa `livro.jsonl` e `livro.selo.json` (opções `--registo` e `--selo`). Recusa registar sobre um registo danificado e avisa, quando verifica sem selo, que a truncagem não pode ser detetada.

## Como repetir a demonstração

Todos os dados são fictícios e gerados pelos programas.

| Comando | O que mostra | Evidência |
|---|---|---|
| `python livro_turno.py` | Abordagem A: registo íntegro, alteração da linha 57, truncagem sem e com selo | `evidencia_demo.txt` |
| `python livro_lotes.py` | Abordagem B (lotes + HMAC): alteração, truncagem, chave errada | `evidencia_demo_B.txt` |
| `python recuperacao.py` | Recuperação da última linha incompleta (corte de energia) | `evidencia_recuperacao.txt` |
| `python medir_comparar.py` | Tempo de verificação e espaço, A vs. B (1 000, 10 000 e 100 000 entradas) | `medicoes_AB.txt` |
| `python medir.py` | Medições só da abordagem A | `medicoes_A.txt` |

### Como testar

```
python -m unittest -v
```

Executa 22 testes automáticos (abordagem A, abordagem B, recuperação, robustez e interface). Resultado esperado: `Ran 22 tests` e `OK`. Saída guardada em `evidencia_testes.txt`.

### Resultado da demonstração (abordagem A)

```
1. Normal: (True, 'Íntegro (200 entradas)')
2. Alteração linha 57: (False, 'Primeira linha alterada: 57')
3a. Truncagem sem selo: (True, 'Íntegro (195 entradas)')
3b. Truncagem com selo: (False, 'Truncagem ou divergência: o selo indica 200 entradas, o ficheiro tem 195')
```

## Estrutura do projeto

| Ficheiro | Função |
|---|---|
| `cli.py` | Interface de linha de comandos (abordagem A) |
| `livro_turno.py` | Abordagem A: formato da entrada, `acrescentar`, `selar`, `verificar` |
| `livro_lotes.py` | Abordagem B: lotes de N entradas selados com HMAC-SHA256 |
| `recuperacao.py` | Recuperação da última linha incompleta |
| `medir.py`, `medir_comparar.py` | Medições de tempo e espaço |
| `test_livro.py` | Testes automáticos |
| `relatorio/` | Nota técnica em LaTeX (`main.tex`, `preambulo.tex`, `referencias.bib`, `figuras/`) |

## Decisão técnica

Como provar que o registo está íntegro e completo?

| Critério (100 000 entradas) | A: cadeia + selo | B: lotes + HMAC |
|---|---|---|
| Tempo de verificação | 0,35 s | 0,20 s |
| Espaço em disco | 22,1 MB | 8,7 MB |
| Localização da alteração | Linha exata | Só o lote |
| Entradas protegidas | Logo que escritas | Só após fechar o lote |
| Truncagem | Só com selo | Só com âncora |
| Gestão de chaves | Não precisa | Chave secreta |

Escolhida: **A**. Justificação completa na nota técnica (`relatorio/`).

## Limites conhecidos

- Quem consiga alterar o registo **e** o selo não é detetado. Melhoria futura: enviar o selo por um canal independente do servidor.
- Sem selo (A) ou âncora (B), a truncagem do fim do ficheiro não é detetada.
- A recuperação trata um truncamento deliberado da última linha como um corte normal, mas guarda o fragmento em `.incompleta`.
- `acrescentar()` relê o ficheiro a cada entrada (custo quadrático). Melhoria futura: guardar o último hash em memória.
- A chave da abordagem B usada nas demonstrações é de teste. Numa utilização real vem da variável de ambiente `LIVRO_CHAVE`.
- Medições feitas num só computador.

## Uso de IA

Ferramenta: Claude. Tarefas: estruturar o código, gerar casos de teste e rever a documentação. Exemplos de sugestões corrigidas e descartadas, com a respetiva verificação, na secção 6 da nota técnica.

## Commit final

[PREENCHER: hash do commit entregue]