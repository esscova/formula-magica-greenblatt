# Fórmula Mágica (B3)

Gera o ranking da **Fórmula Mágica de Joel Greenblatt** para ações da B3. A fórmula classifica
as empresas por dois indicadores ao mesmo tempo:

- **ROIC** (retorno sobre o capital empregado): quanto a empresa rende com o capital que usa.
- **Earnings yield** (EBIT / valor da firma): quanto ela rende em relação ao que custa.

Cada empresa recebe uma posição em cada indicador, as duas posições são somadas, e as de
**menor soma** ficam no topo do ranking. Os dados vêm do site Fundamentus.

## Instalar

Você precisa do [uv](https://docs.astral.sh/uv/) instalado. Ele cuida do Python e das
dependências. Depois, dentro da pasta do projeto:

```bash
uv sync
```

## Usar

Escolha um setor (a lista está mais abaixo) e rode:

```bash
uv run formula-magica --setor 21
```

O ranking aparece no terminal. Alguns exemplos:

```bash
# os 10 melhores do setor de Construção Civil
uv run formula-magica --setor 10 --top 10

# guardar a coleta do dia e gerar também uma página HTML
uv run formula-magica --setor 21 --salvar --html ranking.html

# refazer o ranking de uma coleta guardada, sem acessar o site
# (o arquivo é criado pela opção --salvar)
uv run formula-magica --snapshot dados/snapshots/snapshot_2026-12-23.csv
```

Não quer esperar a coleta? Baixe o
[snapshot de exemplo](https://github.com/esscova/data-pecunia/blob/main/Formula%20Magica%20de%20Greenblatt/dados/snapshots/snapshot_2026-12-23.csv)
(setor Madeira e Papel, coletado em 23/12/2026) para a pasta `dados/snapshots/` e use a opção
`--snapshot`, como no último exemplo acima.

| Opção | O que faz |
|---|---|
| `--setor N` | número do setor (padrão 21, Madeira e Papel) |
| `--top N` | quantas empresas mostrar (padrão 20) |
| `--salvar` | guarda a coleta em `dados/snapshots`, um arquivo por data |
| `--html ARQUIVO` | também gera uma página HTML com o ranking |
| `--snapshot ARQUIVO` | usa uma coleta guardada em vez de buscar no site |
| `--sem-filtro-liquidez` | inclui também papéis com pouca negociação |

A coleta pausa um pouco entre um papel e outro para não sobrecarregar o site, então setores
com muitas empresas levam mais tempo.

## Como ler o resultado

| Coluna | Significado |
|---|---|
| `papel`, `empresa` | código de negociação e nome |
| `roic` | retorno sobre o capital empregado |
| `earnings_yield` | EBIT dividido pelo valor da firma |
| `pos_roic`, `pos_ey` | posição da empresa em cada indicador (1 = melhor) |
| `pontuacao` | soma das duas posições: **quanto menor, melhor** |

Em caso de empate na pontuação, fica na frente a empresa com maior ROIC.

## Setores

Use o número da coluna `id` na opção `--setor`.

| id | Setor |
|---:|---|
| 1 | Agropecuária |
| 2 | Água e Saneamento |
| 3 | Alimentos Processados |
| 5 | Automóveis e Motocicletas |
| 6 | Bebidas |
| 7 | Comércio |
| 8 | Comércio e Distribuição |
| 9 | Computadores e Equipamentos |
| 10 | Construção Civil |
| 11 | Construção e Engenharia |
| 12 | Diversos |
| 13 | Embalagens |
| 14 | Energia Elétrica |
| 15 | Equipamentos |
| 16 | Exploração de Imóveis |
| 17 | Gás |
| 18 | Holdings Diversificadas |
| 19 | Hoteis e Restaurantes |
| 20 | Intermediários Financeiros |
| 21 | Madeira e Papel |
| 22 | Máquinas e Equipamentos |
| 23 | Materiais Diversos |
| 24 | Material de Transporte |
| 25 | Medicamentos e Outros Produtos |
| 26 | Mídia |
| 27 | Mineração |
| 28 | Outros |
| 29 | Outros Títulos |
| 30 | Petróleo, Gás e Biocombustíveis |
| 31 | Previdência e Seguros |
| 32 | Produtos de Uso Pessoal e de Limpeza |
| 33 | Programas e Serviços |
| 34 | Químicos |
| 35 | Securitizadoras de Recebíveis |
| 4 | Serv.Méd.Hospit. Análises e Diagnósticos |
| 36 | Serviços Diversos |
| 37 | Serviços Financeiros Diversos |
| 38 | Siderurgia e Metalurgia |
| 39 | Tecidos, Vestuário e Calçados |
| 40 | Telecomunicações |
| 41 | Transporte |
| 42 | Utilidades Domésticas |
| 43 | Viagens e Lazer |

Essa mesma lista aparece na biblioteca com `fundamentus.print_setores()`.

## Regras usadas

- Capital empregado como Greenblatt define: capital de giro líquido (sem o caixa) + ativo fixo líquido.
- Como o Fundamentus não traz o balanço completo, o passivo circulante é estimado
  (`ativo circulante / liquidez corrente`) e o ativo fixo é `ativo total - ativo circulante`.
- Empresas com várias classes de ação (ON, PN, UNT) entram uma vez só, pela mais negociada.
- Ficam de fora setores cujo nome contém "Financeiro" ou "Utilidade Pública".
- Ficam de fora papéis com volume médio abaixo de R$ 1 milhão por dia (use
  `--sem-filtro-liquidez` para incluí-los). Essa regra é uma escolha deste projeto,
  não de Greenblatt.

## Avisos

- Os números dependem da qualidade dos dados do Fundamentus.
- Confira os termos de uso do Fundamentus antes de automatizar a coleta.
- Este projeto é um exercício de estudo e não é recomendação de investimento.

## Estudo que deu origem ao projeto

O raciocínio completo, passo a passo (coleta, verificação das contas, capital empregado pela
definição de Greenblatt, ranking e comparação do ROIC calculado com o da fonte), está em um
notebook narrativo do repositório [data-pecunia](https://github.com/esscova/data-pecunia),
que reúne meus estudos de finanças e contabilidade com Python:

- [Fórmula Mágica de Joel Greenblatt aplicada à B3](https://github.com/esscova/data-pecunia/tree/main/Formula%20Magica%20de%20Greenblatt)

Este repositório é a versão em aplicativo desse estudo: as mesmas regras, organizadas para
que a fonte de dados e a forma de exibição possam ser trocadas.

## Referências

- GREENBLATT, Joel. *The Little Book That Still Beats the Market*. Wiley, 2010.
- Projeto de referência [formulaMagicaDeJoelComPython](https://github.com/GabrielCasemiro/formulaMagicaDeJoelComPython), de Gabriel Casemiro.
- Documentação da biblioteca [fundamentus](https://pypi.org/project/fundamentus/).

## Para quem quiser mexer no código

O projeto separa as regras (`core/`) de onde os dados vêm (`fontes/`) e de como o resultado
é mostrado (`saidas/`), de modo que dá para trocar uma fonte ou criar uma saída nova sem
alterar as regras. O arquivo `main.py` é o único que liga essas peças. Os testes rodam com
`uv run pytest`.

## Licença

MIT. Veja o arquivo [LICENSE](LICENSE).

## Autor

**Wellington M. Santos**, Cientista de Dados

[LinkedIn](https://www.linkedin.com/in/wellington-moreira-santos) · [GitHub](https://github.com/esscova) · [Contato](mailto:wsantos08@hotmail.com)

---

> Projeto desenvolvido para estudos e composição de portfólio, a partir do estudo publicado no
> repositório [data-pecunia](https://github.com/esscova/data-pecunia);
> com auxílio do Claude Anthropic para revisões e estruturação.