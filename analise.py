import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime


def calcular_posicoes(df):
    compras = df[df["Tipo_Ordem"] == "Compra"].groupby("Ativo")["Quantidade"].sum()
    vendas = df[df["Tipo_Ordem"] == "Venda"].groupby("Ativo")["Quantidade"].sum()
    posicoes = (compras - vendas.reindex(compras.index, fill_value=0))
    posicoes = posicoes[posicoes > 0]
    return posicoes.to_dict()


def gerar_recomendacoes(df):
    recomendacoes = []

    for ativo in df["Ativo"].unique():
        historico = df[df["Ativo"] == ativo].sort_values("Data")

        if len(historico) < 2:
            continue

        preco_inicial = historico["Preco"].iloc[0]
        preco_atual = historico["Preco"].iloc[-1]
        variacao = ((preco_atual - preco_inicial) / preco_inicial) * 100

        if variacao > 5:
            recomendacao = "Manter"
        elif variacao < -5:
            recomendacao = "Atencao — queda relevante"
        else:
            recomendacao = "Neutro"

        recomendacoes.append({
            "Ativo": ativo,
            "Variacao": round(variacao, 2),
            "Recomendacao": recomendacao,
        })

    return pd.DataFrame(recomendacoes, columns=["Ativo", "Variacao", "Recomendacao"])


def calcular_metricas_mercado(df):

    """Calcula metricas baseadas em precos de mercado via yfinance."""

    volatilidade = df.groupby("Ativo")["Preco"].std().fillna(0)
    qty_ativos = df["Ativo"].nunique()
    total_registros = len(df)

    preco_atual = df.sort_values("Data").groupby("Ativo")["Preco"].last()
    preco_inicial = df.sort_values("Data").groupby("Ativo")["Preco"].first()
    variacao = ((preco_atual - preco_inicial) / preco_inicial * 100).round(2)

    return {
        "qty_ativos": qty_ativos,
        "total_registros": total_registros,
        "volatilidade": volatilidade,
        "preco_atual": preco_atual,
        "variacao": variacao,
    }


def calcular_carteira(df_operacoes, precos_atuais):
    posicoes = calcular_posicoes(df_operacoes)

    resultados = []
    avisos = []

    for ativo in posicoes:
        operacoes_ativo = df_operacoes[
            df_operacoes["Ativo"] == ativo
        ].sort_values("Data")

        quantidade = 0
        custo_total = 0

        for _, operacao in operacoes_ativo.iterrows():
            tipo = str(operacao["Tipo_Ordem"]).strip().lower()
            preco = operacao["Preco"]
            quantidade_operacao = operacao["Quantidade"]

            if tipo == "compra":
                custo_total += preco * quantidade_operacao
                quantidade += quantidade_operacao

            elif tipo == "venda":
                if quantidade > 0:
                    preco_medio_atual = custo_total / quantidade
                    quantidade_vendida = min(quantidade_operacao, quantidade)

                    custo_total -= preco_medio_atual * quantidade_vendida
                    quantidade -= quantidade_vendida

        if quantidade == 0:
            continue

        p_atual = precos_atuais.get(ativo)

        if p_atual is None:
            avisos.append(f"{ativo} sem preço disponível, ignorando do cálculo.")
            continue

        pm = custo_total / quantidade

        valor_atual = quantidade * p_atual
        total_investido = quantidade * pm
        lucro_prejuizo = valor_atual - total_investido
        retorno_per = (lucro_prejuizo / total_investido) * 100

        resultados.append({
            "Ativo": ativo,
            "Quantidade": quantidade,
            "Preco_medio": round(pm, 2),
            "Preco_atual": round(p_atual, 2),
            "Total_investido": round(total_investido, 2),
            "Valor_atual": round(valor_atual, 2),
            "Lucro_prejuizo": round(lucro_prejuizo, 2),
            "Retorno_percentual": round(retorno_per, 2)
        })
    
    if not resultados:
        avisos.append("nenhuma posição aberta encontrada na carteira.")

    return pd.DataFrame(resultados), avisos


def calcular_retorno_benchmark(df_ibov):
   primeiro_preco =  df_ibov["Preco"].iloc[0]
   ultimo_preco = df_ibov["Preco"].iloc[-1]

   variacao  = ultimo_preco - primeiro_preco
   retorno_benchmark = ( variacao  / primeiro_preco) * 100 

   return retorno_benchmark


def calcular_retorno_carteira(carteira):

    total_investido = carteira['Total_investido'].sum()
    valor_atual = carteira['Valor_atual'].sum()

    retorno_total_carteira = ((valor_atual - total_investido) / total_investido) * 100

    return retorno_total_carteira


def calcular_resumo(carteira):
    """Totais da carteira, usados na visão geral e no relatório."""
    return {
        "total_investido": carteira["Total_investido"].sum(),
        "valor_atual": carteira["Valor_atual"].sum(),
        "lucro": carteira["Lucro_prejuizo"].sum(),
        "retorno_total": calcular_retorno_carteira(carteira),
        "qtd_ativos": len(carteira),
    }


def calcular_alpha(retorno_total_carteira,retorno_benchmark):

    alpha = retorno_total_carteira - retorno_benchmark

    return alpha


def calcular_retornos(carteira, df_ibov):
    """Devolve (retorno_carteira, retorno_benchmark, alpha).
    Sem IBOV disponível, benchmark e alpha voltam como None."""
    if carteira.empty:
        return 0.0, 0.0, 0.0

    retorno_total_carteira = calcular_retorno_carteira(carteira)

    if df_ibov is None or df_ibov.empty:
        return retorno_total_carteira, None, None

    retorno_benchmark = calcular_retorno_benchmark(df_ibov)
    alpha = calcular_alpha(retorno_total_carteira, retorno_benchmark)
    return retorno_total_carteira, retorno_benchmark, alpha


def normalizar(df_precos, df_operacoes, df_ibov):

    historico_carteira = []

    for data in df_precos["Data"].unique():

        operacoes_ate_hoje = df_operacoes[df_operacoes["Data"] <= data]

        posicoes = calcular_posicoes(operacoes_ate_hoje)

        valor_dia = 0

        for ativo, quantidade in posicoes.items():

            linha = df_precos[
                (df_precos["Ativo"] == ativo) &
                (df_precos["Data"] == data)
            ]

            if linha.empty:
                continue

            preco_dia = linha["Preco"].iloc[0]
            valor_dia += quantidade * preco_dia

        historico_carteira.append({
            "Data": data,
            "Valor_carteira": valor_dia
        })

    df_historico = pd.DataFrame(historico_carteira)

    primeiros_valores = df_historico[df_historico["Valor_carteira"] > 0]

    if primeiros_valores.empty:
        return None, None

    primeiro_valor = primeiros_valores["Valor_carteira"].iloc[0]

    df_historico["Carteira_normalizada"] = (
        df_historico["Valor_carteira"] / primeiro_valor
    ) * 100

    
    df_historico = df_historico[df_historico["Valor_carteira"] > 0]

    
    data_inicio = df_historico["Data"].iloc[0]

    df_ibov = df_ibov[df_ibov["Data"] >= data_inicio].copy()

    primeiro_ibov = df_ibov["Preco"].iloc[0]

    df_ibov["IBOV_normalizado"] = (
        df_ibov["Preco"] / primeiro_ibov
    ) * 100

    return df_historico, df_ibov


def plotar_grafico(df_historico, df_ibov):

    fig, ax = plt.subplots(figsize=(12, 6))  
    ax.plot(df_historico["Data"], df_historico["Carteira_normalizada"], label="CARTEIRA")
    ax.plot(df_ibov["Data"], df_ibov["IBOV_normalizado"], label="IBOVESPA")

    ax.set_title("Carteira vs IBOVESPA")
    ax.legend()
    ax.xaxis.set_major_locator(plt.MaxNLocator(10))
    ax.tick_params(axis="x", labelrotation=45, labelsize=8)
    fig.tight_layout()

    return fig   # entrega a figura pronta pra quem chamou


def formatar_reais(valor):
    """Formata no padrão brasileiro: 1234.5 -> 'R$ 1.234,50'."""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def montar_relatorio(carteira, retorno_total_carteira, retorno_benchmark, alpha):
    """Monta o texto do relatório e devolve como string (não salva nada)."""
    resumo = calcular_resumo(carteira)
    data = datetime.now().strftime("%d/%m/%Y")

    linhas = [
        "B3 RADAR — Relatório de Carteira",
        f"Data: {data}",
        "",
        "--- RESUMO ---",
        f"Total investido: {formatar_reais(resumo['total_investido'])}",
        f"Valor atual:     {formatar_reais(resumo['valor_atual'])}",
        f"Lucro/prejuízo:  {formatar_reais(resumo['lucro'])}",
        f"Retorno total:   {retorno_total_carteira:.2f}%",
        f"Ativos em carteira: {resumo['qtd_ativos']}",
        "",
        "--- CARTEIRA ---",
        carteira.to_string(index=False),
        "",
        "--- BENCHMARK ---",
        f"Retorno carteira: {retorno_total_carteira:.2f}%",
    ]

    if alpha is None:
        linhas.append("IBOVESPA indisponível, benchmark não calculado.")
    else:
        linhas.append(f"Retorno IBOV:     {retorno_benchmark:.2f}%")
        linhas.append(f"Alpha:            {alpha:.2f} p.p.")

    linhas.append("")
    linhas.append("Gráfico salvo em: carteira_vs_ibov.png")

    return "\n".join(linhas) + "\n"


def gerar_relatorio(carteira, retorno_total_carteira, retorno_benchmark, alpha):
    """Salva o relatório em .txt e devolve o nome do arquivo criado."""
    nome_arquivo = datetime.now().strftime("relatorio_%d%m%Y.txt")
    texto = montar_relatorio(carteira, retorno_total_carteira, retorno_benchmark, alpha)

    with open(nome_arquivo, "w", encoding="utf-8") as arquivo:
        arquivo.write(texto)

    return nome_arquivo