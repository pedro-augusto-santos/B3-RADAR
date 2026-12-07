import yfinance as yf
import pandas as pd
import sqlite3
from database import salvar_precos_mercado
from datetime import datetime


def buscar_historico(ativo, periodo="6mo"):
    ticker = yf.Ticker(f"{ativo}.SA")
    historico = ticker.history(period=periodo)

    if historico.empty:
        print(f"{ativo}: nao encontrado na API.")
        return None

    df = historico.reset_index()[["Date", "Close", "Volume"]]
    df.columns = ["Data", "Preco", "Volume"]
    df["Ativo"] = ativo
    df["Data"] = df["Data"].dt.strftime("%Y-%m-%d")

    return df


def filtrar_novos_registros(df, ativo):
    conn = sqlite3.connect("mercado.db")
    datas_existentes = pd.read_sql(
        "SELECT Data FROM precos_mercado WHERE Ativo = ?",
        conn,
        params=(ativo,)
    )["Data"].tolist()
    conn.close()
    return df[~df["Data"].isin(datas_existentes)]


def atualizar_precos(ativos):
    for ativo in ativos:
        print(f"Buscando {ativo}...")
        df = buscar_historico(ativo)

        if df is not None:
            df = filtrar_novos_registros(df, ativo)
            if df.empty:
                print(f"{ativo}: nenhum registro novo.")
            else:
                salvar_precos_mercado(df)
                print(f"{ativo}: {len(df)} registros novos salvos.")

def buscar_ibov(data_inicial, data_final):
    ticker = "^BVSP"

    try:
        ibov = yf.Ticker(ticker)
        historico = ibov.history(start=data_inicial, end=data_final)
    except Exception as e:
        print(f"{ticker}: erro ao consultar a API ({e}).")
        return None

    if historico.empty:
        print(f"{ticker}: nao encontrado na API.")
        return None

    df_ibov = historico.reset_index()[["Date", "Close", "Volume"]]
    df_ibov.columns = ["Data", "Preco", "Volume"]
    df_ibov["Ativo"] = ticker
    df_ibov["Data"] = df_ibov["Data"].dt.strftime("%Y-%m-%d")

    return df_ibov