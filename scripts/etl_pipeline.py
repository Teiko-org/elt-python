# =====================================================
# etl_pipeline.py — Pipeline ETL Principal
# Confeitaria Carambolo | Banco teiko
# =====================================================
# Extrai dados de arquivos .xlsx/.csv, transforma
# (limpeza, padronização, validação) e carrega no MySQL
# =====================================================

import re
import sys
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
from sqlalchemy import text

# Adiciona diretório raiz ao path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config

logger = config.setup_logging('etl')


# =====================================================
# PHASE 1 — EXTRACT (Extração)
# =====================================================

def extract() -> dict:
    """
    Lê todos os arquivos de data/raw/.
    Retorna dicionário {nome: DataFrame}.
    """
    logger.info('=' * 60)
    logger.info('FASE 1 — EXTRAÇÃO')
    logger.info('=' * 60)

    raw_path = config.DATA_RAW_PATH

    if not raw_path.exists():
        logger.error(f'Diretório de dados não encontrado: {raw_path}')
        raise FileNotFoundError(f'Diretório não encontrado: {raw_path}')

    arquivos_csv = {
        'massas': 'massas.csv',
        'coberturas': 'coberturas.csv',
        'recheios_unitarios': 'recheios_unitarios.csv',
        'produtos_fornada': 'produtos_fornada.csv',
        'enderecos': 'enderecos.csv',
    }

    arquivos_xlsx = {
        'usuarios': 'usuarios.xlsx',
        'pedidos_bolo': 'pedidos_bolo.xlsx',
        'pedidos_fornada': 'pedidos_fornada.xlsx',
    }

    dados = {}

    # Leitura de CSVs
    for nome, arquivo in arquivos_csv.items():
        caminho = raw_path / arquivo
        if not caminho.exists():
            logger.warning(f'Arquivo não encontrado: {caminho}')
            continue
        df = pd.read_csv(
            caminho,
            sep=config.CSV_SEPARATOR,
            encoding=config.CSV_ENCODING
        )
        dados[nome] = df
        logger.info(f'  ✓ {arquivo}: {df.shape[0]} linhas x {df.shape[1]} colunas')

    # Leitura de XLSXs
    for nome, arquivo in arquivos_xlsx.items():
        caminho = raw_path / arquivo
        if not caminho.exists():
            logger.warning(f'Arquivo não encontrado: {caminho}')
            continue
        df = pd.read_excel(caminho, engine='openpyxl')
        dados[nome] = df
        logger.info(f'  ✓ {arquivo}: {df.shape[0]} linhas x {df.shape[1]} colunas')

    logger.info(f'\nTotal de fontes extraídas: {len(dados)}')
    return dados


# =====================================================
# PHASE 2 — TRANSFORM (Transformação)
# =====================================================

def limpar_telefone(telefone: str) -> str:
    """
    Padroniza telefone para formato VARCHAR(14): 5511999999999
    Remove formatação e garante 13 dígitos (55 + DDD + 9 dígitos).
    """
    if pd.isna(telefone):
        return None
    digitos = re.sub(r'\D', '', str(telefone))
    # Remover prefixo 55 se existir para normalizar
    if len(digitos) >= 13 and digitos[:2] == '55':
        digitos = digitos[2:]
    # Agora temos DDD + número (11 dígitos)
    if len(digitos) == 11:
        return f'55{digitos}'
    elif len(digitos) == 10:
        # Celular sem o 9 extra
        return f'55{digitos[:2]}9{digitos[2:]}'
    elif len(digitos) >= 13:
        return digitos[:13]
    return f'55{digitos}'.ljust(13, '0')[:13]


def limpar_valor(valor) -> float:
    """
    Limpa valor monetário: remove R$, converte vírgula, retorna float.
    """
    if pd.isna(valor):
        return 0.0
    texto = str(valor).strip()
    texto = texto.replace('R$', '').replace('R$ ', '').strip()
    # Se tem vírgula e ponto, assume vírgula como decimal
    if ',' in texto and '.' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    elif ',' in texto:
        texto = texto.replace(',', '.')
    try:
        return round(float(texto), 2)
    except ValueError:
        return 0.0


def limpar_data(data_str) -> datetime:
    """
    Converte string de data em datetime, tentando múltiplos formatos.
    """
    if pd.isna(data_str):
        return None
    if isinstance(data_str, datetime):
        return data_str

    texto = str(data_str).strip()

    # Mapeamento de meses em português
    meses_pt = {
        'Jan': '01', 'Fev': '02', 'Mar': '03', 'Abr': '04',
        'Mai': '05', 'Jun': '06', 'Jul': '07', 'Ago': '08',
        'Set': '09', 'Out': '10', 'Nov': '11', 'Dez': '12',
    }

    # Tentar formato dd-Mmm-yyyy (01-Mar-2026)
    for mes_nome, mes_num in meses_pt.items():
        if mes_nome in texto:
            texto = texto.replace(mes_nome, mes_num)
            break

    formatos = [
        '%Y-%m-%d',        # 2026-03-01
        '%Y-%m-%d %H:%M:%S',  # 2026-03-01 10:30:00
        '%d/%m/%Y',        # 01/03/2026
        '%d-%m-%Y',        # 01-03-2026
        '%d-%m-%Y',        # 01-03-2026 (após substituição de mês)
    ]

    for fmt in formatos:
        try:
            return datetime.strptime(texto, fmt)
        except ValueError:
            continue

    # Último recurso: pandas
    try:
        return pd.to_datetime(texto, dayfirst=True).to_pydatetime()
    except Exception:
        return None


def limpar_status(status: str) -> str:
    """Padroniza status para uppercase e sem espaços."""
    if pd.isna(status):
        return 'PENDENTE'
    limpo = str(status).strip().upper()
    # Validar contra valores permitidos
    validos = {'PENDENTE', 'PAGO', 'CONCLUIDO', 'CANCELADO'}
    if limpo in validos:
        return limpo
    # Tentativa de mapeamento fuzzy
    if 'PEND' in limpo:
        return 'PENDENTE'
    if 'PAG' in limpo:
        return 'PAGO'
    if 'CONCL' in limpo:
        return 'CONCLUIDO'
    if 'CANCEL' in limpo:
        return 'CANCELADO'
    return 'PENDENTE'


def limpar_tipo_entrega(tipo: str) -> str:
    """Padroniza tipo de entrega para uppercase."""
    if pd.isna(tipo):
        return 'ENTREGA'
    limpo = str(tipo).strip().upper()
    if 'RETIR' in limpo:
        return 'RETIRADA'
    return 'ENTREGA'


def limpar_cep(cep: str) -> str:
    """Remove formatação do CEP, mantém 8 dígitos."""
    if pd.isna(cep):
        return '00000000'
    return re.sub(r'\D', '', str(cep)).zfill(8)[:8]


def limpar_nome(nome: str) -> str:
    """Padroniza nome: strip + title case."""
    if pd.isna(nome):
        return ''
    return str(nome).strip().title()


def transform(raw: dict) -> dict:
    """
    Aplica transformações em todos os DataFrames.
    Retorna dicionário com DataFrames prontos para carga.
    """
    logger.info('\n' + '=' * 60)
    logger.info('FASE 2 — TRANSFORMAÇÃO')
    logger.info('=' * 60)

    result = {}

    # ----- 1. Catálogos -----
    logger.info('\n--- Transformando catálogos ---')

    # Massas
    if 'massas' in raw:
        df = raw['massas'].copy()
        df.columns = df.columns.str.strip().str.lower()
        df['valor'] = df['valor'].apply(limpar_valor)
        df['is_ativo'] = df['is_ativo'].fillna(1).astype(int)
        df = df.drop_duplicates(subset=['sabor'])
        result['massa'] = df[['sabor', 'valor', 'is_ativo']]
        logger.info(f'  ✓ massa: {len(df)} registros limpos')

    # Coberturas
    if 'coberturas' in raw:
        df = raw['coberturas'].copy()
        df.columns = df.columns.str.strip().str.lower()
        df['is_ativo'] = df['is_ativo'].fillna(1).astype(int)
        df = df.drop_duplicates(subset=['cor'])
        result['cobertura'] = df[['cor', 'descricao', 'is_ativo']]
        logger.info(f'  ✓ cobertura: {len(df)} registros limpos')

    # Recheios unitários
    if 'recheios_unitarios' in raw:
        df = raw['recheios_unitarios'].copy()
        df.columns = df.columns.str.strip().str.lower()
        df['valor'] = df['valor'].apply(limpar_valor)
        df['is_ativo'] = df['is_ativo'].fillna(1).astype(int)
        df = df.drop_duplicates(subset=['sabor'])
        result['recheio_unitario'] = df[['sabor', 'descricao', 'valor', 'is_ativo']]
        logger.info(f'  ✓ recheio_unitario: {len(df)} registros limpos')

    # Produtos fornada
    if 'produtos_fornada' in raw:
        df = raw['produtos_fornada'].copy()
        df.columns = df.columns.str.strip().str.lower()
        df['valor'] = df['valor'].apply(limpar_valor)
        df['is_ativo'] = df['is_ativo'].fillna(1).astype(int)
        df = df.drop_duplicates(subset=['produto'])
        result['produto_fornada'] = df[['produto', 'descricao', 'valor', 'categoria', 'is_ativo']]
        logger.info(f'  ✓ produto_fornada: {len(df)} registros limpos')

    # ----- 2. Decorações, Adicionais (dados fixos do config) -----
    logger.info('\n--- Gerando dados fixos (decoração, adicionais, recheios exclusivos) ---')

    # Decorações
    deco_data = []
    for obs, nome, cat in config.DECORACOES:
        deco_data.append({
            'observacao': obs, 'nome': nome,
            'categoria': cat, 'is_ativo': 1
        })
    result['decoracao'] = pd.DataFrame(deco_data)
    logger.info(f'  ✓ decoracao: {len(result["decoracao"])} registros')

    # Adicionais
    adic_data = [{'descricao': d, 'is_ativo': 1} for d in config.ADICIONAIS]
    result['adicional'] = pd.DataFrame(adic_data)
    logger.info(f'  ✓ adicional: {len(result["adicional"])} registros')

    # Adicional-Decoração (relação N:N)
    ad_rel = []
    for deco_idx, adic_indices in config.ADICIONAL_DECORACAO_MAP.items():
        for adic_idx in adic_indices:
            ad_rel.append({
                'decoracao_id': deco_idx + 1,  # 1-indexed no BD
                'adicional_id': adic_idx + 1,
            })
    result['adicional_decoracao'] = pd.DataFrame(ad_rel)
    logger.info(f'  ✓ adicional_decoracao: {len(result["adicional_decoracao"])} registros')

    # Recheios exclusivos
    re_data = []
    for idx1, idx2, nome in config.RECHEIOS_EXCLUSIVOS:
        re_data.append({
            'recheio_unitario_id1': idx1 + 1,
            'recheio_unitario_id2': idx2 + 1,
            'nome': nome,
            'is_ativo': 1,
        })
    result['recheio_exclusivo'] = pd.DataFrame(re_data)
    logger.info(f'  ✓ recheio_exclusivo: {len(result["recheio_exclusivo"])} registros')

    # Imagens decoração
    img_deco = []
    seeds = ['nature1', 'festajunina1', 'infantil1']
    for i in range(len(config.DECORACOES)):
        if i < len(seeds):
            url = f'{config.IMAGEM_BASE_URL}/{seeds[i]}/320/320'
        else:
            url = 'https://images.unsplash.com/photo-1519225421980-715cb0215aed?w=320&h=320&fit=crop&crop=center'
        img_deco.append({'decoracao_id': i + 1, 'url': url})
    result['imagem_decoracao'] = pd.DataFrame(img_deco)
    logger.info(f'  ✓ imagem_decoracao: {len(result["imagem_decoracao"])} registros')

    # Imagens produto_fornada
    img_prod = []
    prod_seeds = ['paoqueijo1', 'paofrances1', 'croissant1', 'brioche1',
                  'empada1', 'coxinha1', 'bolocenoura1', 'enroladinho1']
    n_prods = len(config.PRODUTOS_FORNADA)
    for i in range(n_prods):
        seed = prod_seeds[i] if i < len(prod_seeds) else f'produto{i}'
        img_prod.append({
            'produto_fornada_id': i + 1,
            'url': f'{config.IMAGEM_BASE_URL}/{seed}/320/320'
        })
    result['imagem_produto_fornada'] = pd.DataFrame(img_prod)
    logger.info(f'  ✓ imagem_produto_fornada: {len(result["imagem_produto_fornada"])} registros')

    # ----- 3. Usuários -----
    logger.info('\n--- Transformando usuários ---')

    if 'usuarios' in raw:
        df = raw['usuarios'].copy()
        df.columns = df.columns.str.strip().str.lower()

        # Limpeza
        df['nome'] = df['nome'].apply(limpar_nome)
        df['contato'] = df['contato'].apply(limpar_telefone)
        df['data_nascimento'] = df['data_nascimento'].apply(limpar_data)
        df['sys_admin'] = df['sys_admin'].fillna(0).astype(int)
        df['is_ativo'] = df['is_ativo'].fillna(1).astype(int)

        # Remover duplicatas por nome + contato
        antes = len(df)
        df = df.drop_duplicates(subset=['nome', 'contato'], keep='first')
        removidos = antes - len(df)
        if removidos > 0:
            logger.info(f'  ⚠ {removidos} duplicatas removidas de usuarios')

        # Remover registros sem nome
        df = df[df['nome'].str.len() > 0]

        result['usuario'] = df.reset_index(drop=True)
        logger.info(f'  ✓ usuario: {len(df)} registros limpos')

    # ----- 4. Endereços -----
    logger.info('\n--- Transformando endereços ---')

    if 'enderecos' in raw:
        df = raw['enderecos'].copy()
        df.columns = df.columns.str.strip().str.lower()

        df['cep'] = df['cep'].apply(limpar_cep)
        df['estado'] = df['estado'].str.strip().str.upper()
        df['cidade'] = df['cidade'].apply(limpar_nome)
        df['bairro'] = df['bairro'].apply(limpar_nome)
        df['logradouro'] = df['logradouro'].apply(limpar_nome)
        df['numero'] = df['numero'].astype(str).str.strip()
        df['is_ativo'] = df['is_ativo'].fillna(1).astype(int)

        # Validar usuario_id (deve existir em usuario)
        if 'usuario' in result:
            max_usuario = len(result['usuario'])
            df['usuario_id'] = df['usuario_id'].clip(upper=max_usuario)

        result['endereco'] = df.reset_index(drop=True)
        logger.info(f'  ✓ endereco: {len(df)} registros limpos')

    # ----- 5. Pedidos de Bolo (decomposição) -----
    logger.info('\n--- Transformando e decompondo pedidos de bolo ---')

    if 'pedidos_bolo' in raw:
        df = raw['pedidos_bolo'].copy()
        df.columns = df.columns.str.strip().str.lower()

        # Limpeza geral
        df['nome_cliente'] = df['nome_cliente'].apply(limpar_nome)
        df['telefone_cliente'] = df['telefone_cliente'].apply(limpar_telefone)
        df['status'] = df['status'].apply(limpar_status)
        df['tipo_entrega'] = df['tipo_entrega'].apply(limpar_tipo_entrega)
        df['valor'] = df['valor'].apply(limpar_valor)
        df['data_pedido'] = df['data_pedido'].apply(limpar_data)
        df['data_previsao_entrega'] = df['data_previsao_entrega'].apply(limpar_data)
        df['data_entrega'] = df['data_entrega'].apply(limpar_data)
        df['data_ultima_atualizacao'] = df['data_ultima_atualizacao'].apply(limpar_data)

        # Remover duplicatas
        antes = len(df)
        df = df.drop_duplicates(
            subset=['nome_cliente', 'telefone_cliente', 'sabor_massa',
                    'sabor_recheio_1', 'data_pedido'],
            keep='first'
        )
        removidos = antes - len(df)
        if removidos > 0:
            logger.info(f'  ⚠ {removidos} duplicatas removidas de pedidos_bolo')

        df = df.reset_index(drop=True)

        # Validar valores
        df = df[df['valor'] > 0]
        df = df.reset_index(drop=True)

        # Mapear sabor da massa para massa_id
        if 'massa' in result:
            massa_map = {row['sabor']: i + 1
                         for i, row in result['massa'].iterrows()}
        else:
            massa_map = {}

        # Mapear recheio para id
        if 'recheio_unitario' in result:
            recheio_map = {row['sabor']: i + 1
                           for i, row in result['recheio_unitario'].iterrows()}
        else:
            recheio_map = {}

        # Mapear cobertura por cor
        if 'cobertura' in result:
            cobertura_map = {row['cor']: i + 1
                             for i, row in result['cobertura'].iterrows()}
        else:
            cobertura_map = {}

        # Mapear decoração por nome
        if 'decoracao' in result:
            decoracao_map = {row['nome']: i + 1
                             for i, row in result['decoracao'].iterrows()}
        else:
            decoracao_map = {}

        # ----- Decomposição -----

        # A) recheio_pedido
        recheio_pedido_rows = []
        for _, row in df.iterrows():
            r1_id = recheio_map.get(row.get('sabor_recheio_1'), None)
            r2_id = recheio_map.get(row.get('sabor_recheio_2'), None)
            recheio_pedido_rows.append({
                'recheio_unitario_id1': r1_id,
                'recheio_unitario_id2': r2_id,
                'recheio_exclusivo': None,
                'is_ativo': 1,
            })
        result['recheio_pedido'] = pd.DataFrame(recheio_pedido_rows)
        logger.info(f'  ✓ recheio_pedido: {len(result["recheio_pedido"])} registros')

        # B) bolo
        bolo_rows = []
        for i, row in df.iterrows():
            bolo_rows.append({
                'recheio_pedido_id': i + 1,  # sequencial
                'massa_id': massa_map.get(row.get('sabor_massa'), 1),
                'cobertura_id': cobertura_map.get(row.get('cor_cobertura'), 1),
                'decoracao_id': decoracao_map.get(row.get('nome_decoracao'), None),
                'formato': str(row.get('formato', 'CIRCULO')).strip().upper(),
                'tamanho': str(row.get('tamanho', 'TAMANHO_12')).strip().upper(),
                'categoria': str(row.get('categoria', 'Carambolo')).strip(),
                'is_ativo': 1,
            })
        result['bolo'] = pd.DataFrame(bolo_rows)
        logger.info(f'  ✓ bolo: {len(result["bolo"])} registros')

        # C) pedido_bolo
        pedido_bolo_rows = []
        n_enderecos = len(result.get('endereco', pd.DataFrame()))
        n_usuarios = len(result.get('usuario', pd.DataFrame()))

        for i, row in df.iterrows():
            end_id = row.get('endereco_id')
            if pd.notna(end_id) and n_enderecos > 0:
                end_id = int(min(end_id, n_enderecos))
            else:
                end_id = None

            usr_id = row.get('usuario_id')
            if pd.notna(usr_id) and n_usuarios > 0:
                usr_id = int(min(usr_id, n_usuarios))
            else:
                usr_id = None

            pedido_bolo_rows.append({
                'endereco_id': end_id,
                'bolo_id': i + 1,
                'usuario_id': usr_id,
                'observacao': row.get('observacao') if pd.notna(row.get('observacao')) else None,
                'data_previsao_entrega': row['data_previsao_entrega'],
                'data_ultima_atualizacao': row.get('data_ultima_atualizacao', datetime.now()),
                'tipo_entrega': row['tipo_entrega'],
                'nome_cliente': row['nome_cliente'],
                'telefone_cliente': row['telefone_cliente'],
                'is_ativo': 1,
            })
        result['pedido_bolo'] = pd.DataFrame(pedido_bolo_rows)
        logger.info(f'  ✓ pedido_bolo: {len(result["pedido_bolo"])} registros')

        # Guardar dados de resumo dos bolos para depois
        result['_resumo_bolo'] = df[['status', 'valor', 'data_pedido', 'data_entrega']].copy()

    # ----- 6. Pedidos de Fornada (decomposição) -----
    logger.info('\n--- Transformando e decompondo pedidos de fornada ---')

    if 'pedidos_fornada' in raw:
        df = raw['pedidos_fornada'].copy()
        df.columns = df.columns.str.strip().str.lower()

        # Limpeza geral
        df['nome_cliente'] = df['nome_cliente'].apply(limpar_nome)
        df['telefone_cliente'] = df['telefone_cliente'].apply(limpar_telefone)
        df['status'] = df['status'].apply(limpar_status)
        df['tipo_entrega'] = df['tipo_entrega'].apply(limpar_tipo_entrega)
        df['valor'] = df['valor'].apply(limpar_valor)
        df['data_pedido'] = df['data_pedido'].apply(limpar_data)
        df['data_previsao_entrega'] = df['data_previsao_entrega'].apply(limpar_data)
        df['data_entrega'] = df['data_entrega'].apply(limpar_data)
        df['fornada_data_inicio'] = df['fornada_data_inicio'].apply(limpar_data)
        df['fornada_data_fim'] = df['fornada_data_fim'].apply(limpar_data)

        # Remover duplicatas
        antes = len(df)
        df = df.drop_duplicates(
            subset=['nome_cliente', 'telefone_cliente', 'nome_produto', 'data_pedido'],
            keep='first'
        )
        removidos = antes - len(df)
        if removidos > 0:
            logger.info(f'  ⚠ {removidos} duplicatas removidas de pedidos_fornada')

        df = df[df['valor'] > 0].reset_index(drop=True)

        # Mapear produto para id
        if 'produto_fornada' in result:
            prod_map = {row['produto']: i + 1
                        for i, row in result['produto_fornada'].iterrows()}
        else:
            prod_map = {}

        # A) fornada — períodos únicos
        fornada_periodos = df[['fornada_data_inicio', 'fornada_data_fim']].drop_duplicates()
        fornada_periodos = fornada_periodos.dropna().reset_index(drop=True)
        fornada_rows = []
        for _, row in fornada_periodos.iterrows():
            fornada_rows.append({
                'data_inicio': row['fornada_data_inicio'],
                'data_fim': row['fornada_data_fim'],
                'is_ativo': 1,
            })
        result['fornada'] = pd.DataFrame(fornada_rows)
        logger.info(f'  ✓ fornada: {len(result["fornada"])} períodos')

        # Mapa de período → fornada_id
        fornada_map = {}
        for i, row in result['fornada'].iterrows():
            chave = (row['data_inicio'], row['data_fim'])
            fornada_map[chave] = i + 1

        # B) fornada_da_vez — combinação produto x fornada
        fdv_combos = set()
        fdv_rows = []
        for _, row in df.iterrows():
            prod_id = prod_map.get(row.get('nome_produto'), 1)
            chave_fornada = (row.get('fornada_data_inicio'), row.get('fornada_data_fim'))
            fornada_id = fornada_map.get(chave_fornada, 1)
            combo = (prod_id, fornada_id)
            if combo not in fdv_combos:
                fdv_combos.add(combo)
                fdv_rows.append({
                    'produto_fornada_id': prod_id,
                    'fornada_id': fornada_id,
                    'quantidade': 100,  # quantidade disponível na fornada
                    'is_ativo': 1,
                })
        result['fornada_da_vez'] = pd.DataFrame(fdv_rows)
        logger.info(f'  ✓ fornada_da_vez: {len(result["fornada_da_vez"])} combinações')

        # Mapa combo → fornada_da_vez_id
        fdv_map = {}
        for i, row in result['fornada_da_vez'].iterrows():
            combo = (row['produto_fornada_id'], row['fornada_id'])
            fdv_map[combo] = i + 1

        # C) pedido_fornada
        n_enderecos = len(result.get('endereco', pd.DataFrame()))
        n_usuarios = len(result.get('usuario', pd.DataFrame()))

        pedido_fornada_rows = []
        for _, row in df.iterrows():
            prod_id = prod_map.get(row.get('nome_produto'), 1)
            chave_fornada = (row.get('fornada_data_inicio'), row.get('fornada_data_fim'))
            fornada_id = fornada_map.get(chave_fornada, 1)
            fdv_id = fdv_map.get((prod_id, fornada_id), 1)

            end_id = row.get('endereco_id')
            if pd.notna(end_id) and n_enderecos > 0:
                end_id = int(min(end_id, n_enderecos))
            else:
                end_id = None

            usr_id = row.get('usuario_id')
            if pd.notna(usr_id) and n_usuarios > 0:
                usr_id = int(min(usr_id, n_usuarios))
            else:
                usr_id = None

            pedido_fornada_rows.append({
                'fornada_da_vez_id': fdv_id,
                'endereco_id': end_id,
                'usuario_id': usr_id,
                'quantidade': int(row.get('quantidade', 1)),
                'data_previsao_entrega': row['data_previsao_entrega'],
                'is_ativo': 1,
                'tipo_entrega': row['tipo_entrega'],
                'nome_cliente': row['nome_cliente'],
                'telefone_cliente': row['telefone_cliente'],
                'horario_retirada': row.get('horario_retirada') if pd.notna(row.get('horario_retirada')) else None,
                'observacoes': row.get('observacoes') if pd.notna(row.get('observacoes')) else None,
            })
        result['pedido_fornada'] = pd.DataFrame(pedido_fornada_rows)
        logger.info(f'  ✓ pedido_fornada: {len(result["pedido_fornada"])} registros')

        # Guardar dados de resumo fornada
        result['_resumo_fornada'] = df[['status', 'valor', 'data_pedido', 'data_entrega']].copy()

    # ----- 7. Resumo de Pedidos (unifica bolos + fornada) -----
    logger.info('\n--- Gerando resumo de pedidos ---')

    resumo_rows = []

    # Resumo dos bolos
    if '_resumo_bolo' in result:
        for i, row in result['_resumo_bolo'].iterrows():
            resumo_rows.append({
                'status': row['status'],
                'valor': row['valor'],
                'data_pedido': row['data_pedido'],
                'data_entrega': row['data_entrega'],
                'pedido_fornada_id': None,
                'pedido_bolo_id': i + 1,
                'is_ativo': 1,
            })
        del result['_resumo_bolo']

    # Resumo das fornadas
    if '_resumo_fornada' in result:
        n_bolos = len([r for r in resumo_rows])  # offset para pedido_fornada_id
        for i, row in result['_resumo_fornada'].iterrows():
            resumo_rows.append({
                'status': row['status'],
                'valor': row['valor'],
                'data_pedido': row['data_pedido'],
                'data_entrega': row['data_entrega'],
                'pedido_fornada_id': i + 1,
                'pedido_bolo_id': None,
                'is_ativo': 1,
            })
        del result['_resumo_fornada']

    result['resumo_pedido'] = pd.DataFrame(resumo_rows)
    logger.info(f'  ✓ resumo_pedido: {len(result["resumo_pedido"])} registros')

    # ----- Resumo da transformação -----
    logger.info('\n--- Resumo da transformação ---')
    total = sum(len(df) for df in result.values() if isinstance(df, pd.DataFrame))
    logger.info(f'Total de registros transformados: {total}')

    return result


# =====================================================
# PHASE 3 — LOAD (Carga)
# =====================================================

# Ordem de carga respeitando dependências de FK
ORDEM_CARGA = [
    'usuario',
    'endereco',
    'massa',
    'cobertura',
    'decoracao',
    'adicional',
    'adicional_decoracao',
    'recheio_unitario',
    'recheio_exclusivo',
    'produto_fornada',
    'imagem_produto_fornada',
    'imagem_decoracao',
    'fornada',
    'fornada_da_vez',
    'recheio_pedido',
    'bolo',
    'pedido_bolo',
    'pedido_fornada',
    'resumo_pedido',
]

def load(transformed: dict, engine) -> None:
    """
    Carrega todos os DataFrames no MySQL respeitando
    a ordem de dependência.
    Usa TRUNCATE + append para preservar a estrutura
    original das tabelas (PKs, FKs, AUTO_INCREMENT).
    """
    logger.info('\n' + '=' * 60)
    logger.info('FASE 3 — CARGA (MySQL)')
    logger.info('=' * 60)

    with engine.connect() as conn:
        # Desabilitar verificação de FK temporariamente
        conn.execute(text('SET FOREIGN_KEY_CHECKS = 0'))
        conn.commit()

        try:
            # 1) TRUNCATE todas as tabelas na ordem reversa (dependências)
            logger.info('\n--- Limpando tabelas (TRUNCATE) ---')
            for tabela in reversed(ORDEM_CARGA):
                if tabela not in transformed:
                    continue
                try:
                    conn.execute(text(f'TRUNCATE TABLE `{tabela}`'))
                    conn.commit()
                    logger.info(f'  ✓ TRUNCATE {tabela}')
                except Exception as e:
                    logger.warning(f'  ⚠ Erro ao truncar {tabela}: {e}')
                    conn.rollback()

            # 2) INSERT dados na ordem correta de dependência
            logger.info('\n--- Inserindo dados ---')
            for tabela in ORDEM_CARGA:
                if tabela not in transformed:
                    logger.warning(f'  ⚠ Tabela {tabela} não encontrada nos dados transformados')
                    continue

                df = transformed[tabela]
                if df.empty:
                    logger.warning(f'  ⚠ Tabela {tabela} vazia — pulando')
                    continue

                # Tratar NaN para compatibilidade MySQL
                df = df.where(pd.notna(df), None)

                df.to_sql(
                    name=tabela,
                    con=conn,
                    if_exists='append',
                    index=False,
                    method='multi',
                    chunksize=500,
                )
                conn.commit()
                logger.info(f'  ✓ {tabela}: {len(df)} registros carregados')

        finally:
            # Reabilitar verificação de FK
            conn.execute(text('SET FOREIGN_KEY_CHECKS = 1'))
            conn.commit()
            logger.info('\n  ✓ Foreign key checks reabilitados')

    logger.info('\n✅ Carga concluída com sucesso!')


# =====================================================
# VALIDAÇÃO PÓS-CARGA
# =====================================================

def validar(engine) -> bool:
    """Executa queries de validação pós-carga."""
    logger.info('\n' + '=' * 60)
    logger.info('VALIDAÇÃO PÓS-CARGA')
    logger.info('=' * 60)

    sucesso = True

    with engine.connect() as conn:
        # Contagem por tabela
        for tabela in ORDEM_CARGA:
            try:
                result = conn.execute(text(f'SELECT COUNT(*) FROM {tabela}'))
                count = result.scalar()
                logger.info(f'  {tabela}: {count} registros')
            except Exception as e:
                logger.error(f'  ✗ Erro ao contar {tabela}: {e}')
                sucesso = False

        # Validação de KPIs da dashboard
        logger.info('\n--- Validação de KPIs ---')

        # Pedidos pendentes por massa
        try:
            query = text("""
                SELECT m.sabor, COUNT(*) as total
                FROM resumo_pedido rp
                JOIN pedido_bolo pb ON rp.pedido_bolo_id = pb.id
                JOIN bolo b ON pb.bolo_id = b.id
                JOIN massa m ON b.massa_id = m.id
                WHERE rp.status = 'PENDENTE'
                GROUP BY m.sabor
                ORDER BY total DESC
                LIMIT 5
            """)
            result = conn.execute(query)
            rows = result.fetchall()
            logger.info('  Pedidos Pendentes - Top 5 Massas:')
            for row in rows:
                logger.info(f'    {row[0]}: {row[1]} pedidos')
        except Exception as e:
            logger.error(f'  ✗ Erro na validação de massas: {e}')
            sucesso = False

        # Top clientes
        try:
            query = text("""
                SELECT pb.nome_cliente, COUNT(*) as total
                FROM resumo_pedido rp
                JOIN pedido_bolo pb ON rp.pedido_bolo_id = pb.id
                GROUP BY pb.nome_cliente
                ORDER BY total DESC
                LIMIT 5
            """)
            result = conn.execute(query)
            rows = result.fetchall()
            logger.info('  Principais Clientes:')
            for row in rows:
                logger.info(f'    {row[0]}: {row[1]} pedidos')
        except Exception as e:
            logger.error(f'  ✗ Erro na validação de clientes: {e}')
            sucesso = False

    return sucesso


# =====================================================
# EXECUÇÃO PRINCIPAL
# =====================================================

def run_etl():
    """Executa o pipeline ETL completo."""
    inicio = datetime.now()

    logger.info('╔' + '═' * 58 + '╗')
    logger.info('║   ETL PIPELINE — Confeitaria Carambolo | Banco teiko      ║')
    logger.info('╚' + '═' * 58 + '╝')
    logger.info(f'Início: {inicio.strftime("%Y-%m-%d %H:%M:%S")}')
    logger.info(f'Database: {config.MYSQL_DATABASE}@{config.MYSQL_HOST}:{config.MYSQL_PORT}')

    try:
        # Phase 1: Extract
        raw_data = extract()

        # Phase 2: Transform
        transformed = transform(raw_data)

        # Phase 3: Load
        engine = config.get_engine()
        load(transformed, engine)

        # Validação
        validar(engine)

        fim = datetime.now()
        duracao = (fim - inicio).total_seconds()

        logger.info('\n' + '=' * 60)
        logger.info(f'✅ ETL CONCLUÍDO COM SUCESSO em {duracao:.1f}s')
        logger.info('=' * 60)

    except FileNotFoundError as e:
        logger.error(f'\n✗ Arquivo não encontrado: {e}')
        logger.error('Execute primeiro: python scripts/gerar_dados.py')
        sys.exit(1)

    except Exception as e:
        logger.error(f'\n✗ Erro durante ETL: {e}')
        logger.exception('Detalhes do erro:')
        sys.exit(1)


def run_etl_api() -> dict:
    """
    Executa o pipeline ETL e retorna resultado como dicionário.
    Versão para uso programático (chamada via API), sem sys.exit().
    """
    inicio = datetime.now()

    logger.info('╔' + '═' * 58 + '╗')
    logger.info('║   ETL PIPELINE (API) — Confeitaria Carambolo              ║')
    logger.info('╚' + '═' * 58 + '╝')
    logger.info(f'Início: {inicio.strftime("%Y-%m-%d %H:%M:%S")}')
    logger.info(f'Database: {config.MYSQL_DATABASE}@{config.MYSQL_HOST}:{config.MYSQL_PORT}')

    try:
        # Phase 1: Extract
        raw_data = extract()

        # Phase 2: Transform
        transformed = transform(raw_data)

        # Phase 3: Load
        engine = config.get_engine()
        load(transformed, engine)

        # Validação
        validar(engine)

        fim = datetime.now()
        duracao = (fim - inicio).total_seconds()

        # Coletar contagens por tabela
        tabelas_resultado = {}
        for tabela in ORDEM_CARGA:
            if tabela in transformed:
                tabelas_resultado[tabela] = len(transformed[tabela])

        total_registros = sum(tabelas_resultado.values())

        logger.info('\n' + '=' * 60)
        logger.info(f'✅ ETL CONCLUÍDO COM SUCESSO em {duracao:.1f}s')
        logger.info('=' * 60)

        return {
            "sucesso": True,
            "mensagem": f"ETL concluído com sucesso em {duracao:.1f}s",
            "duracao_segundos": round(duracao, 1),
            "total_registros": total_registros,
            "tabelas": tabelas_resultado,
            "fontes_extraidas": list(raw_data.keys()),
            "inicio": inicio.isoformat(),
            "fim": fim.isoformat(),
        }

    except FileNotFoundError as e:
        logger.error(f'\n✗ Arquivo não encontrado: {e}')
        return {
            "sucesso": False,
            "mensagem": f"Arquivo não encontrado: {str(e)}",
            "erro": str(e),
        }

    except Exception as e:
        logger.error(f'\n✗ Erro durante ETL: {e}')
        logger.exception('Detalhes do erro:')
        return {
            "sucesso": False,
            "mensagem": f"Erro durante ETL: {str(e)}",
            "erro": str(e),
        }


if __name__ == '__main__':
    run_etl()
