"""B3 Radar — interface web em Streamlit.

Este arquivo só cuida da tela. Toda a regra de negócio vem dos módulos do
projeto (database, analise, yfinance_api e main), os mesmos que o terminal usa.

Para rodar:  streamlit run app.py
"""
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from analise import (
    calcular_resumo,
    formatar_reais,
    gerar_recomendacoes,
    montar_relatorio,
    normalizar,
    plotar_grafico,
)
from database import (
    buscar_operacoes,
    consultar_ativo,
    criar_banco,
    operacoes_vazias,
    precos_vazios,
    salvar_operacoes,
)
from main import limpar_operacoes, preparar_dados, validar_colunas
from yfinance_api import atualizar_precos


st.set_page_config(page_title="B3 Radar", page_icon="📊", layout="wide")


# ---------------------------------------------------------------------------
# Funções de apoio (só apresentação)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=3600, show_spinner="Calculando a carteira...")
def carregar_dados():
    """Guarda o resultado do preparar_dados() em cache por 1 hora.

    Sem cache, o Streamlit rodaria o preparar_dados() (e consultaria a API do
    IBOV) a cada clique na tela. O cache é limpo quando os preços são atualizados.
    """
    return preparar_dados()


def atualizar_e_recarregar():
    ativos = buscar_operacoes()["Ativo"].unique()
    atualizar_precos(ativos)
    carregar_dados.clear()


def pct(valor):
    """12.345 -> '12,35%'"""
    return f"{valor:.2f}%".replace(".", ",")


def pontos(valor):
    """3.2 -> '+3,20 p.p.'"""
    numero = f"{valor:+.2f}".replace(".", ",")
    return f"{numero} p.p."


# ---------------------------------------------------------------------------
# Tela de importação (aparece só quando o banco está vazio, igual ao terminal)
# ---------------------------------------------------------------------------

def tela_importacao():
    st.info(
        "Nenhuma operação cadastrada ainda. Envie um CSV com as colunas "
        "**Data, Ativo, Preco, Tipo_Ordem, Quantidade** para começar."
    )

    arquivo = st.file_uploader("CSV de operações", type="csv")
    if arquivo is None:
        return

    try:
        df = pd.read_csv(arquivo, sep=",")
    except pd.errors.EmptyDataError:
        st.error("O arquivo está vazio.")
        return
    except pd.errors.ParserError:
        st.error("Problemas na estrutura do CSV.")
        return

    erros = validar_colunas(df)
    if erros:
        for erro in erros:
            st.error(erro)
        return

    df, linhas_removidas = limpar_operacoes(df)
    if df.empty:
        st.error("Nenhuma operação válida encontrada após remover dados inválidos.")
        return
    if linhas_removidas > 0:
        st.warning(f"{linhas_removidas} operações com dados inválidos serão descartadas.")

    st.write(f"**{len(df)} operações** prontas para importar:")
    st.dataframe(df, hide_index=True, height=250)

    if st.button("Importar operações", type="primary"):
        salvar_operacoes(df)
        st.rerun()


# ---------------------------------------------------------------------------
# Abas
# ---------------------------------------------------------------------------

def aba_carteira(carteira):
    if carteira.empty:
        st.info("Nenhuma posição aberta na carteira.")
        return

    st.dataframe(
        carteira,
        hide_index=True,
        column_config={
            "Quantidade": st.column_config.NumberColumn(format="%d"),
            "Preco_medio": st.column_config.NumberColumn("Preço médio", format="R$ %.2f"),
            "Preco_atual": st.column_config.NumberColumn("Preço atual", format="R$ %.2f"),
            "Total_investido": st.column_config.NumberColumn("Total investido", format="R$ %.2f"),
            "Valor_atual": st.column_config.NumberColumn("Valor atual", format="R$ %.2f"),
            "Lucro_prejuizo": st.column_config.NumberColumn("Lucro/prejuízo", format="R$ %.2f"),
            "Retorno_percentual": st.column_config.NumberColumn("Retorno", format="%.2f%%"),
        },
    )


def aba_benchmark(dados):
    alpha = dados["alpha"]

    if alpha is None:
        st.warning(
            "IBOVESPA indisponível, benchmark não calculado. "
            "Tente **Atualizar preços** na barra lateral."
        )
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Retorno da carteira", pct(dados["retorno_total_carteira"]))
    col2.metric("Retorno do IBOVESPA", pct(dados["retorno_benchmark"]))
    col3.metric("Alpha", pontos(alpha))

    if alpha > 0:
        st.success("Sua carteira **superou** o índice no período.")
    elif alpha == 0:
        st.info("Sua carteira **empatou** com o índice no período.")
    else:
        st.error("Sua carteira ficou **abaixo** do índice no período.")

    df_historico, df_ibov_norm = normalizar(dados["df_precos"], dados["df_operacoes"], dados["df_ibov"])
    if df_historico is None:
        st.info("Não foi possível gerar o gráfico.")
        return

    fig = plotar_grafico(df_historico, df_ibov_norm)
    st.pyplot(fig)
    plt.close(fig)
    st.caption(
        "Valores normalizados (base 100). A linha da carteira mostra o valor das "
        "posições, então compras e vendas também movem a curva."
    )


def aba_ativos(dados):
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Volatilidade")
        volatilidade = (
            dados["metricas"]["volatilidade"]
            .rename("Desvio padrão do preço")
            .reset_index()
        )
        st.dataframe(
            volatilidade,
            hide_index=True,
            column_config={
                "Desvio padrão do preço": st.column_config.NumberColumn(format="R$ %.2f"),
            },
        )

    with col2:
        st.subheader("Recomendações")
        recomendacoes = gerar_recomendacoes(dados["df_precos"])
        if recomendacoes.empty:
            st.info("Histórico insuficiente para gerar recomendações.")
        else:
            st.dataframe(
                recomendacoes,
                hide_index=True,
                column_config={
                    "Variacao": st.column_config.NumberColumn("Variação", format="%.2f%%"),
                    "Recomendacao": "Recomendação",
                },
            )
            st.caption("Baseado na variação entre o primeiro e o último preço do histórico.")


def aba_consultar(dados):
    ativos = sorted(dados["df_precos"]["Ativo"].unique())
    if not ativos:
        st.info("Nenhum preço salvo ainda.")
        return

    ativo = st.selectbox("Ativo", ativos)
    historico = consultar_ativo(ativo)
    historico = historico.drop(columns=["id"], errors="ignore").sort_values("Data", ascending=False)

    st.dataframe(
        historico,
        hide_index=True,
        column_config={"Preco": st.column_config.NumberColumn("Preço", format="R$ %.2f")},
    )


def aba_relatorio(dados):
    carteira = dados["carteira"]
    if carteira.empty:
        st.info("Nenhuma posição aberta para gerar o relatório.")
        return

    texto = montar_relatorio(
        carteira,
        dados["retorno_total_carteira"],
        dados["retorno_benchmark"],
        dados["alpha"],
    )

    st.download_button(
        "Baixar relatório (.txt)",
        data=texto,
        file_name=datetime.now().strftime("relatorio_%d%m%Y.txt"),
        mime="text/plain",
        type="primary",
    )
    st.code(texto, language=None)


# ---------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------

def montar_pagina():
    criar_banco()

    st.title("📊 B3 Radar")
    st.caption("Sua carteira de ações da B3 comparada com o IBOVESPA.")

    if operacoes_vazias():
        tela_importacao()
        return

    if precos_vazios():
        with st.spinner("Buscando preços reais da B3..."):
            atualizar_e_recarregar()

    with st.sidebar:
        st.header("Dados")
        if st.button("🔄 Atualizar preços", width="stretch"):
            with st.spinner("Buscando preços e IBOVESPA..."):
                atualizar_e_recarregar()
            st.toast("Preços e benchmark atualizados!")

    dados = carregar_dados()

    with st.sidebar:
        st.caption(f"{len(dados['df_operacoes'])} operações importadas")
        if not dados["df_precos"].empty:
            st.caption(f"Preços até {dados['df_precos']['Data'].max()}")

    for aviso in dados["avisos"]:
        st.warning(aviso)

    carteira = dados["carteira"]
    if not carteira.empty:
        resumo = calcular_resumo(carteira)
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total investido", formatar_reais(resumo["total_investido"]))
        col2.metric("Valor atual", formatar_reais(resumo["valor_atual"]), delta=pct(resumo["retorno_total"]))
        col3.metric("Lucro/prejuízo", formatar_reais(resumo["lucro"]))
        col4.metric("Ativos em carteira", resumo["qtd_ativos"])

    abas = st.tabs(["Carteira", "Benchmark", "Ativos", "Consultar ativo", "Relatório"])
    with abas[0]:
        aba_carteira(carteira)
    with abas[1]:
        aba_benchmark(dados)
    with abas[2]:
        aba_ativos(dados)
    with abas[3]:
        aba_consultar(dados)
    with abas[4]:
        aba_relatorio(dados)


montar_pagina()