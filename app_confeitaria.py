import streamlit as st
import pandas as pd
import csv
import os
from datetime import datetime

# --- CONFIGURAÇÕES ---
ARQUIVO_BANCO = "vendas_mamae.csv"
ARQUIVO_LOGO = "logo_adriana.jpg"

# --- FUNÇÕES ---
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

# --- INICIALIZAÇÃO DE ESTADO (MEMÓRIA TEMPORÁRIA) ---
if 'vendas' not in st.session_state:
    st.session_state['vendas'] = carregar_dados()

if 'carrinho' not in st.session_state:
    st.session_state['carrinho'] = [] # Lista para guardar os itens do pedido atual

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
    
    with st.container(border=True):
        col_prod, col_val, col_btn = st.columns([3, 2, 1])
        
        # Inputs temporários para adicionar ao carrinho
        nome_item = col_prod.text_input("Item (Ex: Bolo)", key="temp_item")
        valor_item = col_val.number_input("Valor (R$)", min_value=0.0, step=0.01, format="%.2f", value=None, placeholder="0.00", key="temp_valor")
        
        # Botão que adiciona na lista temporária
        if col_btn.button("➕ Adicionar", use_container_width=True):
            if nome_item and valor_item is not None:
                st.session_state['carrinho'].append({"item": nome_item, "valor": valor_item})
                st.success(f"'{nome_item}' adicionado!")
                # Truque para limpar os campos: recarregar
                st.rerun()
            else:
                st.warning("Preencha nome e valor do item.")

    # --- PARTE B: VER CARRINHO ---
    if len(st.session_state['carrinho']) > 0:
        st.write("---")
        st.markdown("### 🛒 Itens no Pedido Atual:")
        
        total_carrinho = 0
        texto_produtos = []
        
        # Mostra lista bonita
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
                # Junta todos os nomes num texto só. Ex: "Bolo (50) + Coxinha (30)"
                descricao_completa = " + ".join(texto_produtos)
                
                nova_venda = {
                    "cliente": cliente,
                    "produto": descricao_completa, # Salva a lista como texto
                    "valor_doce": total_carrinho,
                    "taxa_entrega": taxa,
                    "total": valor_final,
                    "data": data_entrega.strftime("%d/%m/%Y"),
                    "endereco": endereco
                }
                
                st.session_state['vendas'].append(nova_venda)
                salvar_dados(st.session_state['vendas'])
                
                # Limpa tudo para o próximo
                st.session_state['carrinho'] = []
                st.success("Pedido salvo com todos os itens!")
                st.balloons()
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
        
        st.info("Obs: Se quiser mudar os itens, escreva eles manualmente no campo Produto.")
        
        with st.form("form_edit"):
            c1, c2 = st.columns(2)
            n_cli = c1.text_input("Cliente", value=item['cliente'])
            # Aqui vai aparecer "Bolo + Docinhos" para editar em texto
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
            st.success(f"Pedido de {removido['cliente']} apagado!")
            st.rerun()
    else:
        st.info("Lista vazia.")