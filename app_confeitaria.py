import streamlit as st
import pandas as pd
import csv
import os
import json # <--- IMPORTANTE PARA LER OS SEGREDOS NA NUVEM
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials

# --- CONFIGURAÇÕES ---
ARQUIVO_BANCO = "vendas_mamae.csv"
ARQUIVO_LOGO = "logo_adriana.jpg"
NOME_DA_PLANILHA_GOOGLE = "cakes"  # <--- CERTIFIQUE-SE QUE O NOME É EXATAMENTE ESSE NO GOOGLE

# --- FUNÇÕES ---

# 1. Conexão Híbrida com Google Sheets (PC e Nuvem)
def conectar_google_sheets():
    scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    
    try:
        # A. Tenta ler dos SEGREDOS do Streamlit (Modo Nuvem)
        if "CREDENCIAIS_CONFEITARIA" in st.secrets:
            # Converte o texto do segredo de volta para um dicionário JSON
            credenciais_dict = json.loads(st.secrets["CREDENCIAIS_CONFEITARIA"])
            credentials = Credentials.from_service_account_info(credenciais_dict, scopes=scopes)
            
        # B. Se não achar segredos, tenta ler o ARQUIVO (Modo Computador)
        else:
            # Verifica se o arquivo existe antes de tentar abrir
            if os.path.exists("credenciais.json"):
                credentials = Credentials.from_service_account_file("credenciais.json", scopes=scopes)
            else:
                st.error("⚠️ Arquivo 'credenciais.json' não encontrado e nenhum Segredo configurado.")
                return None
            
        client = gspread.authorize(credentials)
        return client.open(NOME_DA_PLANILHA_GOOGLE).sheet1
        
    except Exception as e:
        st.error(f"Erro de Conexão com Google Sheets: {e}")
        return None

# 2. Salvar no Google Sheets
def salvar_no_sheets(dados_venda):
    aba = conectar_google_sheets()
    if aba:
        try:
            nova_linha = [
                dados_venda["cliente"],
                dados_venda["produto"],
                dados_venda["valor_doce"],
                dados_venda["taxa_entrega"],
                dados_venda["total"],
                dados_venda["data"],
                dados_venda["endereco"],
                str(datetime.now()) # Data e Hora do sistema
            ]
            aba.append_row(nova_linha)
            return True
        except Exception as e:
            st.error(f"Erro ao salvar linha na planilha: {e}")
            return False
    return False

# 3. Funções do CSV (Banco de Dados Local)
def carregar_dados():
    if not os.path.exists(ARQUIVO_BANCO):
        return []
    with open(ARQUIVO_BANCO, mode="r", encoding="utf-8") as f:
        dados = list(csv.DictReader(f))
        for linha in dados:
            linha["valor_doce"] = float(linha["valor_doce"])
            linha["taxa_entrega"] = float(linha["taxa_entrega"])
            linha["total"] = float(linha["total"])
        return dados

def salvar_dados(lista_vendas):
    with open(ARQUIVO_BANCO, mode="w", newline="", encoding="utf-8") as f:
        colunas = ["cliente", "produto", "valor_doce", "taxa_entrega", "total", "data", "endereco"]
        writer = csv.DictWriter(f, fieldnames=colunas)
        writer.writeheader()
        writer.writerows(lista_vendas)

def gerar_html_impressao(dataframe):
    html = f"""
    <html>
    <head>
        <title>Extrato para Impressão</title>
        <style>
            body {{ font-family: Helvetica, Arial, sans-serif; padding: 40px; }}
            h1 {{ text-align: center; color: #333; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            th, td {{ border: 1px solid #000; padding: 10px; text-align: left; font-size: 14px; }}
            th {{ background-color: #f0f0f0; }}
            .total {{ margin-top: 20px; text-align: right; font-size: 20px; font-weight: bold; }}
        </style>
    </head>
    <body>
        <h1>Adriana Cakes & Cia - Extrato de Vendas</h1>
        <p>Data de Emissão: {datetime.now().strftime('%d/%m/%Y')}</p>
        {dataframe.to_html(index=True)}
        <div class="total">
            Total Geral: R$ {dataframe['Total (R$)'].sum():.2f}
        </div>
        <script>window.print();</script>
    </body>
    </html>
    """
    return html

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Adriana Cakes & Cia", page_icon="🍰", layout="wide")
st.markdown("<style>#MainMenu {visibility: hidden;} footer {visibility: hidden;}</style>", unsafe_allow_html=True)

# --- INICIALIZAÇÃO DE ESTADO ---
if 'vendas' not in st.session_state:
    st.session_state['vendas'] = carregar_dados()

if 'carrinho' not in st.session_state:
    st.session_state['carrinho'] = []

# --- MENU LATERAL ---
with st.sidebar:
    if os.path.exists(ARQUIVO_LOGO):
        st.image(ARQUIVO_LOGO, width=200)
    st.markdown("## Adriana Cakes & Cia (Pedidos) ")
    menu = st.radio("Menu:", ["Nova Encomenda", "Financeiro & Imprimir", "Editar Pedido", "Excluir Pedido"])

# --- TELA 1: NOVA ENCOMENDA (COM CARRINHO) ---
if menu == "Nova Encomenda":
    st.title("📝 Nova Encomenda (Múltiplos Itens)")
    
    # --- PARTE A: ADICIONAR ITENS AO CARRINHO ---
    st.markdown("### 1. O que a cliente pediu?")
    
    # Função Callback que adiciona e LIMPA os campos
    def adicionar_item():
        nome = st.session_state.get("temp_item")
        valor = st.session_state.get("temp_valor")
        
        if nome and valor is not None:
            # Adiciona ao carrinho
            st.session_state['carrinho'].append({"item": nome, "valor": valor})
            # Limpa os campos alterando o Session State
            st.session_state["temp_item"] = ""    
            st.session_state["temp_valor"] = None 
        
    with st.container(border=True):
        col_prod, col_val, col_btn = st.columns([3, 2, 1])
        
        # Inputs controlados pelas chaves (keys)
        col_prod.text_input("Item (Ex: Bolo)", key="temp_item")
        col_val.number_input("Valor (R$)", min_value=0.0, step=0.01, format="%.2f", key="temp_valor", value=None, placeholder="0.00")
        
        # Botão chama a função de adicionar/limpar
        col_btn.button("➕ Adicionar", on_click=adicionar_item, use_container_width=True)

    # --- PARTE B: VER CARRINHO ---
    if len(st.session_state['carrinho']) > 0:
        st.write("---")
        st.markdown("### 🛒 Itens no Pedido Atual:")
        
        total_carrinho = 0
        texto_produtos = []
        
        for i, item in enumerate(st.session_state['carrinho']):
            st.text(f"{i+1}. {item['item']} - R$ {item['valor']:.2f}")
            total_carrinho += item['valor']
            texto_produtos.append(f"{item['item']} (R$ {item['valor']:.0f})")
            
        st.markdown(f"**Subtotal dos Doces: R$ {total_carrinho:.2f}**")
        
        if st.button("🗑️ Limpar Carrinho (Começar do zero)"):
            st.session_state['carrinho'] = []
            st.rerun()
            
        st.write("---")
        
        # --- PARTE C: FECHAR O PEDIDO ---
        st.markdown("### 2. Dados Finais")
        
        col1, col2 = st.columns(2)
        cliente = col1.text_input("Nome do Cliente")
        data_entrega = col2.date_input("Data Entrega", format="DD/MM/YYYY")
        
        usa_entrega = st.checkbox("É Entrega?")
        
        endereco = "Retirada"
        taxa = 0.0
        
        if usa_entrega:
            c_end, c_tax = st.columns([3, 1])
            endereco = c_end.text_input("Endereço")
            taxa_input = c_tax.number_input("Taxa Entrega (R$)", min_value=0.0, step=0.01, format="%.2f", value=None)
            taxa = taxa_input if taxa_input is not None else 0.0
            
        valor_final = total_carrinho + taxa
        
        if st.button("✅ FECHAR E SALVAR PEDIDO", type="primary"):
            if not cliente:
                st.error("Falta o nome do cliente!")
            else:
                descricao_completa = " + ".join(texto_produtos)
                
                nova_venda = {
                    "cliente": cliente,
                    "produto": descricao_completa,
                    "valor_doce": total_carrinho,
                    "taxa_entrega": taxa,
                    "total": valor_final,
                    "data": data_entrega.strftime("%d/%m/%Y"),
                    "endereco": endereco
                }
                
                # 1. Salva na Memória do Site
                st.session_state['vendas'].append(nova_venda)
                
                # 2. Salva no CSV (Computador)
                salvar_dados(st.session_state['vendas'])
                
                # 3. Salva no Google Sheets (Nuvem)
                st.toast("Enviando para o Google Sheets...")
                sucesso_sheets = salvar_no_sheets(nova_venda)
                
                # Feedback Final
                st.session_state['carrinho'] = [] # Limpa carrinho
                
                if sucesso_sheets:
                    st.success("Sucesso! Salvo no Computador e na Nuvem! ☁️")
                else:
                    st.warning("Salvo no computador, mas FALHA ao conectar na nuvem (Google Sheets).")
                    
                st.balloons()
                import time
                time.sleep(2) 
                st.rerun()

    else:
        st.info("👆 Adicione itens acima para começar o pedido.")


# --- TELA 2: FINANCEIRO ---
elif menu == "Financeiro & Imprimir":
    st.title("🖨️ Extrato e Impressão")
    vendas = st.session_state['vendas']
    
    if vendas:
        df = pd.DataFrame(vendas)
        df_bonito = df.rename(columns={
            "cliente": "Cliente", "produto": "Itens do Pedido", 
            "valor_doce": "Valor Itens (R$)", "taxa_entrega": "Taxa (R$)", 
            "total": "Total (R$)", "data": "Data", "endereco": "Endereço"
        })
        df_bonito.index = df_bonito.index + 1
        st.table(df_bonito)
        
        total = df['total'].sum()
        st.metric("FATURAMENTO TOTAL", f"R$ {total:.2f}")
        
        st.divider()
        html = gerar_html_impressao(df_bonito)
        st.download_button("🖨️ Baixar Arquivo de Impressão", data=html, file_name="extrato.html", mime="text/html")
    else:
        st.info("Nenhuma venda registrada.")

# --- TELA 3: EDITAR ---
elif menu == "Editar Pedido":
    st.title("✏️ Editar Pedido")
    vendas = st.session_state['vendas']
    
    if vendas:
        lista = [f"{i+1}. {v['cliente']} | {v['produto']} ({v['total']:.2f})" for i, v in enumerate(vendas)]
        escolha = st.selectbox("Selecione qual editar:", lista)
        idx = int(escolha.split(".")[0]) - 1
        item = vendas[idx]
        
        st.info("Obs: A edição altera apenas o arquivo local, não atualiza o Google Sheets automaticamente.")
        
        with st.form("form_edit"):
            c1, c2 = st.columns(2)
            n_cli = c1.text_input("Cliente", value=item['cliente'])
            n_prod = c2.text_input("Descrição dos Produtos", value=item['produto'])
            
            c3, c4 = st.columns(2)
            n_val = c3.number_input("Valor Total dos Itens (R$)", value=item['valor_doce'], step=0.01, format="%.2f")
            d_obj = datetime.strptime(item['data'], "%d/%m/%Y").date()
            n_data = c4.date_input("Data", value=d_obj, format="DD/MM/YYYY")
            
            c5, c6 = st.columns([3, 1])
            n_end = c5.text_input("Endereço", value=item['endereco'])
            n_taxa = c6.number_input("Taxa (R$)", value=item['taxa_entrega'], step=0.01, format="%.2f")
            
            if st.form_submit_button("🔄 SALVAR ALTERAÇÕES"):
                vendas[idx] = {
                    "cliente": n_cli, "produto": n_prod,
                    "valor_doce": n_val, "taxa_entrega": n_taxa,
                    "total": n_val + n_taxa,
                    "data": n_data.strftime("%d/%m/%Y"),
                    "endereco": n_end
                }
                salvar_dados(vendas)
                st.session_state['vendas'] = carregar_dados()
                st.success("Atualizado!")
                st.rerun()
    else:
        st.warning("Nada para editar.")

# --- TELA 4: EXCLUIR ---
elif menu == "Excluir Pedido":
    st.title("🗑️ Excluir Pedido")
    vendas = st.session_state['vendas']
    
    if vendas:
        lista = [f"{i+1}. {v['cliente']} - {v['produto']} (R$ {v['total']:.2f})" for i, v in enumerate(vendas)]
        escolha = st.selectbox("Selecione para APAGAR:", lista)
        
        if st.button("❌ EXCLUIR DEFINITIVAMENTE", type="primary"):
            idx = int(escolha.split(".")[0]) - 1
            removido = vendas.pop(idx)
            salvar_dados(vendas)
            st.session_state['vendas'] = carregar_dados()
            st.success(f"Pedido de {removido['cliente']} apagado do sistema local!")
            st.rerun()
    else:
        st.info("Lista vazia.")