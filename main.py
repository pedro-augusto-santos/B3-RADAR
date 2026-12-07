import pandas as pd
from time import sleep
from database import criar_banco, salvar_operacoes, operacoes_vazias, precos_vazios, buscar_operacoes, buscar_precos_mercado, consultar_ativo
from analise import calcular_metricas_mercado, gerar_recomendacoes,calcular_carteira,calcular_retorno_carteira,calcular_alpha,calcular_retorno_benchmark,normalizar,plotar_grafico, gerar_relatorio, calcular_retornos, calcular_resumo
from yfinance_api import atualizar_precos, buscar_ibov
from datetime import datetime
import matplotlib.pyplot as plt



texto = "B3 RADAR"


def carregar_dados():
    arquivo = input("Nome do arquivo CSV (ex: vendas_acoes_maior.csv): ").strip()
    print()

    df = None

    try:
        df = pd.read_csv(arquivo, sep=",")
        print("Carregando dados...")
        sleep(1)
        print("Dados carregados com sucesso!")
        sleep(0.5)
        print()

    except FileNotFoundError:
        print("Erro: Arquivo não encontrado. Verifique o nome ou o caminho")
    except pd.errors.EmptyDataError:
        print("Erro: O arquivo está vazio")
    except pd.errors.ParserError:
        print("Erro: Problemas na estrutura do CSV")
    except Exception as e:
        print(f"Erro inesperado: {e}")

    return df


def validar_colunas(df):
    """Devolve uma lista de erros. Lista vazia = CSV válido."""
    colunas_esperadas = {"Data", "Ativo", "Preco", "Tipo_Ordem", "Quantidade"}
    colunas_faltando = colunas_esperadas - set(df.columns)

    if colunas_faltando:
        return [f"CSV inválido. Colunas faltando: {colunas_faltando}"]

    valores_encontrados = df["Tipo_Ordem"].unique() #Unique devolve um array com cada valor encontrado sem repetir
    valores_validos = {"Compra", "Venda"}
    valores_invalidos = set(valores_encontrados) - valores_validos

    if valores_invalidos:
        return [f"valores inválidos encontrados em Tipo_Ordem: {valores_invalidos}"]

    return []


def limpar_operacoes(df):
    """Remove operações sem Preco/Quantidade e calcula o Valor_total.
    Devolve (df_limpo, linhas_removidas)."""
    total_antes = len(df)
    df = df.dropna(subset=["Preco", "Quantidade"])
    linhas_removidas = total_antes - len(df)
    df["Valor_total"] = df["Quantidade"] * df["Preco"]
    return df, linhas_removidas


def menu():
    print()
    print("[1] Visão geral da carteira")
    print("[2] Lucro por ativo")
    print("[3] Retorno percentual")
    print("[4] Posições abertas")
    print("[5] Volatilidade dos ativos")
    print("[6] Consultar ativo específico")
    print("[7] Atualizar preços via API")
    print("[8] Recomendações automáticas")
    print("[9] Ver carteira completa")
    print("[10] Benchmark vs IBOVESPA")
    print("[11] Gráfico opção [10]")
    print("[12] Gerar Relatório")
    print("[0] Sair")
    print()

    while True:
        opcao = input("Por favor escolha uma opção: ").strip()

        if opcao in ["0", "1", "2", "3", "4", "5", "6", "7", "8","9","10","11","12"]:
            return opcao
        else:
            print("Opção inválida. Digite um número entre 0 e 12.")


def gerar_insights(opcao, dados):
    carteira = dados["carteira"]
    metricas = dados["metricas"]
    df_precos = dados["df_precos"]
    df_operacoes = dados["df_operacoes"]
    df_ibov = dados["df_ibov"]
    retorno_total_carteira = dados["retorno_total_carteira"]
    retorno_benchmark = dados["retorno_benchmark"]
    alpha = dados["alpha"]

    print("-" * 30)

    if carteira.empty and opcao in ["1","2","3","4","9","12"]: 
        print("Nenhuma posição aberta na carteira. Nada para exibir.")
        return

    if opcao == "1":
        resumo = calcular_resumo(carteira)

        print(f"Total investido: R$ {resumo['total_investido']:.2f}")
        print(f"Valor atual:     R$ {resumo['valor_atual']:.2f}")
        print(f"Lucro/prejuízo:  R$ {resumo['lucro']:.2f}")
        print(f"Retorno total:   {resumo['retorno_total']:.2f}%")
        print(f"Ativos:          {resumo['qtd_ativos']}")


    elif opcao == "2":
        print(f"Lucro por ativo:\n{carteira.set_index('Ativo')['Lucro_prejuizo'].to_string()}")

    elif opcao == "3":
        print(
        carteira.set_index("Ativo")["Retorno_percentual"]
        .map(lambda x: f"{x:.2f}%")
        .to_string()
        )

    elif opcao == "4":
        print(f"Posições abertas:\n{carteira.set_index('Ativo')['Quantidade'].to_string()}")

    elif opcao == "5":
        print("Volatilidade por ativo:\n")
        print(metricas["volatilidade"].to_string())

    elif opcao == "8":
        recomendacoes = gerar_recomendacoes(df_precos)
        for _, linha in recomendacoes.iterrows():
            print(f"{linha['Ativo']}: variacao de {linha['Variacao']:.2f}% — Recomendacao: {linha['Recomendacao']}")

    elif opcao == "9":
            print("\nCARTEIRA CALCULADA:")
            print(carteira.to_string(index=False))

    elif opcao == "10":

        print("\n--- BENCHMARK VS IBOVESPA ---")

        print(f"Retorno carteira: {retorno_total_carteira:.2f}%")

        if alpha is None:
            print("IBOVESPA indisponível, benchmark não calculado. Tente atualizar os preços (Opção 7).")
            return

        print(f"Retorno IBOV:     {retorno_benchmark:.2f}%")
        print(f"Alpha:            {alpha:.2f} p.p.")

        if alpha > 0:
            resultado = "Sua carteira SUPEROU o índice"
        elif alpha == 0:
            resultado = "Sua carteira EMPATOU com o índice"
        else:
            resultado = "Sua carteira ficou INFERIOR ao índice"

        print(f"Resultado: {resultado}")

    elif opcao == "11":
 
            if df_precos is None or df_operacoes is None or df_ibov is None:
                print("Erro: Dados insuficientes para gerar o gráfico. Tente atualizar os preços (Opção 7) primeiro.")
            else:
                df_historico, df_ibov_norm = normalizar(df_precos, df_operacoes, df_ibov)
                if df_historico is not None:
                    fig = plotar_grafico(df_historico, df_ibov_norm)
                    fig.savefig("carteira_vs_ibov.png")
                    plt.close(fig)
                    print("Gráfico salvo: carteira_vs_ibov.png")
                else:
                    print("Não foi possível gerar o gráfico.")

    elif opcao == "12": 
            if carteira is None:
                print("Erro: Nenhuma carteira processada para gerar o relatório.")
            else:
                nome_arquivo = gerar_relatorio(carteira, retorno_total_carteira, retorno_benchmark, alpha)
                print(f"Relatório salvo: {nome_arquivo}")
                print("Relatório gerado com sucesso!")


def preparar_dados():
    """Busca tudo no banco e na API e devolve os dados prontos (não imprime nada)."""
    df_operacoes = buscar_operacoes()
    df_precos = buscar_precos_mercado()

    data_inicial = df_operacoes["Data"].min()
    data_final = datetime.now().strftime("%Y-%m-%d")
    df_ibov = buscar_ibov(data_inicial, data_final)

    metricas = calcular_metricas_mercado(df_precos)
    carteira, avisos = calcular_carteira(df_operacoes, metricas["preco_atual"].to_dict())
    retorno_total_carteira, retorno_benchmark, alpha = calcular_retornos(carteira, df_ibov)

    if df_ibov is None:
        avisos.append("IBOVESPA indisponível, benchmark não calculado.")

    return {
        "df_operacoes": df_operacoes,
        "df_precos": df_precos,
        "df_ibov": df_ibov,
        "metricas": metricas,
        "carteira": carteira,
        "avisos": avisos,
        "retorno_total_carteira": retorno_total_carteira,
        "retorno_benchmark": retorno_benchmark,
        "alpha": alpha,
    }


def main():
    criar_banco()

    if operacoes_vazias():
        df = carregar_dados()
        if df is not None:
            
            erros = validar_colunas(df)
            if erros:
                for erro in erros:
                    print(f"Erro: {erro}")
                print("Corrija o CSV e tente novamente.")
                return
            
            df, linhas_removidas = limpar_operacoes(df)

            if df.empty:
                print("Erro: nenhuma operação válida encontrada após remover dados inválidos.")
                return
            elif linhas_removidas > 0:
                print(f"Aviso: foram descartadas {linhas_removidas} operações com dados inválidos.")

            salvar_operacoes(df)
                
        else:   
            print("Não foi possível carregar o arquivo. Encerrando.")
            return

    df_operacoes = buscar_operacoes()   

    if precos_vazios():
        print("Buscando dados reais da B3...")
        sleep(1)
        atualizar_precos(df_operacoes["Ativo"].unique())

    dados = preparar_dados()
    for aviso in dados["avisos"]:
        print(f"Aviso: {aviso}")

    while True:
        opcao = menu()

        if opcao == "0":
            print("Encerrando...")
            sleep(2)
            break

        elif opcao == "6":
            ativo = input("Digite o ticker do ativo: ").strip().upper()
            resultado = consultar_ativo(ativo)
            if resultado.empty:
                print("Ativo não encontrado no banco")
            else:
                print(resultado)

        elif opcao == "7":

            print("Buscando preços atualizados...")

            df_operacoes = buscar_operacoes()
            atualizar_precos(df_operacoes["Ativo"].unique())

            dados = preparar_dados()
            for aviso in dados["avisos"]:
                print(f"Aviso: {aviso}")

            print("Preços e benchmark atualizados com sucesso!")

        else:
            gerar_insights(opcao, dados)


if __name__ == "__main__":
    print()
    print("=" * 50)
    print(f"{texto.center(50)}")
    print("=" * 50)
    print()
    main()