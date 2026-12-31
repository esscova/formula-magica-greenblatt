# FÓRMULA MÁGICA (B3)

Aplicação em linha de comando (CLI) que ranqueia as ações líquidas da B3 pela Fórmula Mágica de Joel Greenblatt, combinando *earnings yield* e ROIC sobre dados fundamentalistas coletados do Fundamentus e armazenados localmente em SQLite.

## COMO INSTALAR

Faça o clone do repositório:

```bash
git clone https://github.com/esscova/formula-magica-greenblatt.git
cd formula-magica-greenblatt
```

Ou simplesmente baixe o arquivo compactado e extraia em uma pasta.

Você precisa do [uv](https://docs.astral.sh/uv/) instalado. Ele cuida do Python e das dependências. Depois, dentro da pasta raiz do projeto:

```bash
uv sync
```

## COMO USAR

Para o ranqueamento padrão (Top 20 ações com liquidez mínima de R$ 1 milhão/dia), execute:

```bash
uv run magic-formula run
```

> **Dica no Windows:** se o comando acima retornar erro de *trampoline* ao executar o `.exe` (`Failed to canonicalize script path`), execute via módulo Python:
> `uv run python -m magic_formula.interfaces.cli run`

### EXEMPLOS DE USO

```bash
# Personalizar quantidade de ações (Top 10) e liquidez mínima (R$ 5 milhões/dia)
uv run magic-formula run --top 10 --min-liq 5000000

# Ignorar o cache do dia e forçar nova coleta no Fundamentus
uv run magic-formula run --refresh

# Exibir todo o universo elegível e exportar para CSV ou JSON
uv run magic-formula run --full --export output/ranking.csv

# Reprocessar um snapshot já salvo em data anterior
uv run magic-formula run --date 2026-12-30

# Apenas coletar e salvar o snapshot do dia no banco SQLite (ideal para agendamento)
uv run magic-formula collect

# Listar todos os snapshots históricos salvos localmente
uv run magic-formula history
```

Por padrão, os snapshots são salvos em `data/magic_formula.db`. Na primeira execução do dia a aplicação coleta os dados do Fundamentus; nas seguintes, reutiliza o snapshot salvo localmente (a menos que `--refresh` seja informado).

## COMO INTERPRETAR O RESULTADO

<p align='center'><img src='assets/cli.png'><p>

A saída no terminal é dividida em três blocos:

1. **Funil de Elegibilidade:** exibe quantos papéis sobrevivem a cada etapa de filtragem até chegar ao total de empresas únicas elegíveis.
2. **Medianas (Universo vs. Top N):** compara o *earnings yield* e o ROIC medianos do universo elegível com os da carteira selecionada no topo.
3. **Tabela de Ranking:**
   - **#:** posição final na Fórmula Mágica.
   - **Papel:** código da ação negociada na B3 (mantendo apenas o papel mais líquido por empresa).
   - **Cotação:** preço de referência do papel no momento da coleta.
   - **EV/EBIT:** múltiplo que relaciona o valor da firma (*Enterprise Value*) ao lucro operacional (EBIT).
   - **Earnings Yield:** inverso do EV/EBIT (`1 / EV/EBIT`), representando o retorno operacional em relação ao preço pago pela empresa.
   - **ROIC:** retorno sobre o capital investido divulgado pelo Fundamentus.
   - **Score:** soma da posição em *earnings yield* com a posição em ROIC (`rank_ey + rank_roic`). **Quanto menor a pontuação, melhor a classificação.**
   - **P/L:** exibido apenas para referência; a estratégia avalia o resultado operacional antes das despesas financeiras, portanto empresas com prejuízo líquido (P/L negativo) podem aparecer no topo se tiverem EBIT elevado.
   - **Liq. 2m (R$ M):** volume financeiro médio diário dos últimos 2 meses, em milhões de reais.

## REGRAS UTILIZADAS

1. **Exclusão setorial:** remoção de empresas dos setores de água e saneamento, energia elétrica, gás, holdings diversificadas, intermediários financeiros, previdência e seguros, securitizadoras e serviços financeiros diversos.
2. **Liquidez e cotação:** filtro de liquidez média diária mínima (`>= R$ 1.000.000` por padrão) e cotação positiva (`> 0`).
3. **Indicadores válidos:** manutenção apenas de papéis com `EV/EBIT > 0`, `ROIC > 0` e `Patrimônio Líquido > 0`.
4. **Uma ação por empresa:** agrupamento pelo prefixo de 4 letras do ticker (ex.: `PETR`), preservando apenas o papel mais líquido.
5. **Definição de ROIC e Earnings Yield:** *earnings yield* calculado como `1 / EV/EBIT`. Para eficiência operacional, Greenblatt define o capital empregado como *capital de giro líquido + ativo fixo líquido*, mas esta aplicação utiliza diretamente o ROIC publicado pelo Fundamentus (`EBIT / (Ativos - Fornecedores - Caixa)`).
6. **Ranqueamento e desempate:** ordenação pela menor soma das posições (`rank_ey + rank_roic`); em caso de empate no score, vence a empresa com maior ROIC.

## AVISOS

- Os números dependem da qualidade e da disponibilidade dos dados do Fundamentus.
- Confira os termos de uso do Fundamentus antes de automatizar a coleta.
- Este projeto é um exercício de estudo e não constitui recomendação de investimento.

## ORIGEM AO PROJETO

O raciocínio completo, passo a passo (coleta, inspeção dos dados, filtragem, ranqueamento, matriz de correlação e limitações), está documentado em um notebook narrativo no repositório [data-pecunia](https://github.com/esscova/data-pecunia), que reúne meus estudos de finanças e contabilidade com Python:

- [Fórmula Mágica de Joel Greenblatt aplicada à B3](https://github.com/esscova/data-pecunia/tree/main/Formula%20Magica%20de%20Greenblatt)

Este repositório é a versão em aplicativo desse estudo: as mesmas regras, organizadas em Arquitetura Hexagonal (*Ports & Adapters*) para que a fonte de dados e a forma de exibição possam ser trocadas sem alterar as regras de negócio.

## REFERÊNCIAS

- GREENBLATT, Joel. *The Little Book That Still Beats the Market*. Wiley, 2010.
- Documentação da biblioteca [fundamentus](https://pypi.org/project/fundamentus/).
- Portal [Fundamentus](https://www.fundamentus.com.br/).

## PARA QUEM QUISER MEXER NO CÓDIGO

O projeto segue o layout `src/` separado em camadas:

- `src/magic_formula/domain/`: regras puras da Fórmula Mágica, limpeza numérica e modelos canônicos (sem dependência de rede ou banco).
- `src/magic_formula/ports/`: contratos (`Protocol`) para provedores de dados e repositórios de snapshots.
- `src/magic_formula/infrastructure/`: adaptador do Fundamentus (`FundamentusAdapter`), persistência em SQLite (`SqliteSnapshotRepository`) e exportadores CSV/JSON.
- `src/magic_formula/application/`: serviço de orquestração (`ScreeningService`).
- `src/magic_formula/interfaces/`: interface CLI em Typer + Rich (`cli.py`).

Para rodar os testes e a verificação de código:

```bash
uv run python -m pytest
uv run ruff check src tests
```

## Licença

MIT. Veja o arquivo [LICENSE](LICENSE).

## Autor

**Wellington M. Santos**, Cientista de Dados

[LinkedIn](https://www.linkedin.com/in/wellington-moreira-santos) · [GitHub](https://github.com/esscova) · [Contato](mailto:wsantos08@hotmail.com)

---

> Projeto desenvolvido para estudos e composição de portfólio, a partir do estudo publicado no
> repositório [data-pecunia](https://github.com/esscova/data-pecunia)