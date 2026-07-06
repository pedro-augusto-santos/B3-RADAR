## 📊 B3 Radar

Sistema em Python que lê uma carteira com operações pessoais de ações via CSV, salva em um banco de dados SQLite, busca preços reais via API da yfinance, calcula a posição atual da carteira e compara o desempenho do usuário com o IBOVESPA e gera uma saída no terminal, com relatório exportável.

## RESUMO 

Sistema que lê operações de um investidor e compara seu desempenho com o IBOVESPA, servindo como um benchmark e gerando uma melhor visualização das operações feitas.

## 🚀 Objetivo

Cruzar operações pessoais de compra e venda com preços reais do mercado, gerando insights automáticos via terminal sobre desempenho da carteira.

## Dentro Do Escopo/Fora Do Escopo

Este projeto inclui:

- CSV de operações
- SQLite
- Preço atual via yfinance
- Preço médio
- Posição aberta
- Lucro/prejuízo
- Benchmark com IBOV
- Gráfico simples
- Relatório exportável
- README final

Este projeto não inclui:

- Interface web
- Login
- Integração automática com corretoras
- Cálculo de imposto de renda
- Estratégias complexas de day trade
- Dividendos
- O alpha calculado representa o retorno excedente da carteira em relação ao   IBOVESPA no mesmo período, não o alpha estimado pelo modelo CAPM.

## 📂 Estrutura do Projeto

```text
B3-Radar/
│
├── main.py                  # controla o fluxo do programa
├── database.py              # funções relacionadas ao SQLite
├── analise.py               # funções de cálculo com Pandas
├── yfinance_api.py          # integração com a API do Yahoo Finance
├── vendas_acoes_maior.csv   # exemplo de arquivo de operações pessoais
├── mercado.db               # banco SQLite local gerado pelo projeto
├── README.md                # documentação do projeto
├── .gitignore               # arquivos ignorados pelo Git
└── LICENSE                  # licença do projeto
```

## 📥 Estrutura do CSV de Operações

| Coluna     | Tipo    | Exemplo         |
| ---------- | ------- | --------------- |
| Data       | TEXT    | 2026-01-02      |
| Ativo      | TEXT    | PETR4           |
| Preco      | REAL    | 30.00           |
| Quantidade | INTEGER | 100             |
| Tipo_Ordem | TEXT    | Compra ou Venda |

## ⚙️ Funcionalidades

### 📌 Inicialização Inteligente
- Primeira execução: solicita CSV de operações e busca histórico de preços via API
- Execuções seguintes: vai direto ao menu sem pedir nada

### 📌 Banco de Dados (SQLite) — duas tabelas
- `operacoes` — operações pessoais do usuário importadas via CSV
- `precos_mercado` — histórico de preços reais da B3 via yfinance
- Evita reinserção do CSV quando já existem operações no banco
- Atualiza preços de mercado sem duplicar datas já salvas para cada ativo


### 📌 Integração com yfinance
- Busca 6 meses de histórico de preços reais da B3
- Atualização via menu sem duplicar registros existentes

### 📌 Menu Interativo

O menu permanece ativo até o usuário escolher sair.

```text
[1] Visão geral da carteira
[2] Lucro por ativo
[3] Retorno percentual
[4] Posições abertas
[5] Volatilidade dos ativos
[6] Consultar ativo específico
[7] Atualizar preços via API
[8] Recomendações automáticas
[0] Sair
```

### 📌 Métricas e Análises
- Preço atual e variação percentual por ativo
- Volatilidade por ativo
- Recomendações automáticas baseadas em variação histórica
- Consulta de histórico por ativo específico

## 🧠 Tecnologias Utilizadas

- **Python** — lógica, funções, tratamento de erros
- **Pandas** — processamento e cálculo de métricas
- **SQLite3** — persistência de dados local
- **yfinance** — preços reais da B3 via Yahoo Finance
- **SQL** — CREATE TABLE, INSERT, SELECT, WHERE

## 💻 Como Executar

1. Instale as dependências: 

- pip install pandas yfinance

2. Execute o programa:

- python main.py

3. Na primeira execução informe seu arquivo CSV de operações quando solicitado

## 🔮 Próximos Passos

- Cruzamento de operações pessoais com preço atual de mercado ← já feito
- Cálculo de posição aberta por ativo ← já feito
- Cálculo de preço médio por ativo ← já feito
- Cálculo de lucro/prejuízo real por ativo ← já feito
- Benchmark da carteira contra o IBOVESPA ← já feito
- Gráfico de evolução com matplotlib ← já feito
- Exportar relatório em .txt ← já feito

## 🚧 Status

- Projeto em desenvolvimento ativo.

- Stack atual: Python | Pandas | SQLite | yfinance

## 📌 Observações

- Este projeto faz parte do meu processo de aprendizado em Python para análise de dados e engenharia de dados. Continuamente melhorado conforme avanço nos estudos.

## Meu depoimento

Escolhi esse nicho dado meu interesse no mercado financeiro e as necessidades da minha stack, que são os conhecimentos em Python com Pandas, SQL, entendimento de fluxo de dados e etc. Logo, com um único projeto eu resolvo ambas as situações: o meu interesse na área e minha necessidade de aprendizado.

O propósito inicial foi e é evoluir ainda mais para solucionar problemas de economistas, talvez integrando visualização, previsões mais fortes entre outras funcionalidades futuras.

## 👨‍💻 Autor

- Pedro Augusto Silva Santos

