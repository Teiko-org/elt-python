# =====================================================
# config.py — Configurações centralizadas do ETL
# Confeitaria Carambolo | Banco teiko
# =====================================================

import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine

# Carrega variáveis do .env
load_dotenv()

# =====================================================
# CAMINHOS
# =====================================================
BASE_DIR = Path(__file__).resolve().parent
DATA_RAW_PATH = Path(os.getenv('DATA_RAW_PATH', str(BASE_DIR / 'data' / 'raw')))
LOG_DIR = BASE_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# =====================================================
# CONEXÃO MYSQL
# =====================================================
MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
MYSQL_PORT = int(os.getenv('MYSQL_PORT', '3306'))
MYSQL_USER = os.getenv('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'Gust4v04Lo3261220')
MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'teiko')

DATABASE_URL = (
    f"mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}"
    f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
)


def get_engine():
    """Retorna engine SQLAlchemy para conexão com MySQL."""
    return create_engine(
        DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=3600
    )


# =====================================================
# LOGGING
# =====================================================
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()


def setup_logging(name: str = 'etl') -> logging.Logger:
    """Configura e retorna logger com output em arquivo e console."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Formato
    fmt = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler console
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # Handler arquivo
    fh = logging.FileHandler(LOG_DIR / f'{name}.log', encoding='utf-8')
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    return logger


# =====================================================
# CONSTANTES DE DOMÍNIO
# =====================================================

# Hash bcrypt padrão para senha de teste (mesmo do script-bd.sql)
HASH_SENHA_PADRAO = '$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iKTVEFDi'

# Massas (sabor, valor)
MASSAS = [
    ('cacau', 5.00),
    ('cacau_expresso', 5.00),
    ('baunilha', 5.00),
    ('red_velvet', 5.00),
    ('cenoura', 5.00),
    ('limao_siciliano', 6.00),
    ('coco', 5.50),
    ('morango', 6.00),
    ('avela', 7.00),
    ('churros', 6.50),
]

# Coberturas (cor, descricao)
COBERTURAS = [
    ('Branco', 'Cobertura cremosa de baunilha'),
    ('Preto', 'Cobertura de chocolate meio amargo'),
    ('Rosa', 'Cobertura de morango com brilho'),
    ('Azul', 'Cobertura suave de blueberry'),
    ('Dourado', 'Cobertura metalizada premium'),
    ('Vermelho', 'Cobertura de frutas vermelhas'),
]

# Recheios unitários (sabor, descricao, valor) — do script-bd.sql
RECHEIOS_UNITARIOS = [
    ('creamcheese_frosting', 'Creamcheese Frosting', 10.00),
    ('devil_s_cake_ganache_meio_amargo', "Devil's Cake (Ganache meio-amargo)", 10.00),
    ('zanza_ganache_meio_amargo_e_reducao_de_frutas_vermelhas', 'Zanza (Ganache meio-amargo e redução de frutas vermelhas)', 10.00),
    ('brunna_brigadeiro_de_limao_siciliano', 'Brunna (Brigadeiro de limão siciliano)', 10.00),
    ('marilia_brigadeiro_meio_amargo', 'Marilia (Brigadeiro meio-amargo)', 10.00),
    ('hugo_brigadeiro_meio_amargo_e_brigadeiro_de_ninho', 'Hugo (Brigadeiro meio-amargo e Brigadeiro de ninho)', 10.00),
    ('bia_benego_cocada_cremosa_de_coco_queimado', 'Bia Benego (Cocada cremosa de coco queimado)', 10.00),
    ('duda_brigadeiro_de_doce_de_leite', 'Duda (Brigadeiro de Doce de leite)', 10.00),
    ('giovanna_brigadeiro_de_pistache', 'Giovanna (Brigadeiro de Pistache)', 10.00),
    ('juliana_creme_4_leites_e_reducao_de_frutas_vermelhas', 'Juliana (Creme 4 leites e redução de frutas vermelhas)', 10.00),
    ('ana_brigadeiro_de_limao_siciliano_e_reducao_de_frutas_vermelhas', 'Ana (Brigadeiro de limão siciliano e redução de frutas vermelhas)', 10.00),
    ('stefan_brigadeiro_de_pistache_e_brigadeiro_de_limao_siciliano', 'Stefan (Brigadeiro de pistache e Brigadeiro de limão siciliano)', 10.00),
    ('dora_brigadeiro_de_ninho_e_reducao_de_frutas_vermelhas', 'Dora (Brigadeiro de ninho e redução de frutas vermelhas)', 10.00),
    ('gislaine_brigadeiro_meio_amargo_e_reducao_de_morango', 'Gislaine (Brigadeiro meio-amargo e redução de morango)', 10.00),
    ('nancy_cocada_cremosa_e_compota_de_abacaxi', 'Nancy (Cocada cremosa e compota de abacaxi)', 10.00),
    ('priscila_ganache_caramelo_salgado_e_amendoim_tostado', 'Priscila (Ganache, caramelo salgado e amendoim tostado)', 10.00),
    ('sara_brigadeiro_de_maracuja_e_ganache_meio_amargo', 'Sara (Brigadeiro de maracujá e Ganache meio-amargo)', 10.00),
    ('tiramissu_creamcheese_frosting_e_nuvem_de_cacau', 'Tiramissu (Creamcheese frosting e nuvem de cacau)', 10.00),
    ('joao_donato_ganache_meio_amargo_e_cupuacu', 'João Donato (Ganache meio-amargo e cupuaçu)', 10.00),
]

# Recheios exclusivos (recheio_idx1, recheio_idx2, nome) — índices 0-based nos RECHEIOS_UNITARIOS
RECHEIOS_EXCLUSIVOS = [
    (0, 1, "Creamcheese Frosting com Devil's Cake (Ganache meio-amargo)"),
    (0, 2, 'Creamcheese Frosting com Zanza (Ganache meio-amargo e redução de frutas vermelhas)'),
    (2, 1, "Zanza (Ganache meio-amargo e redução de frutas vermelhas) com Devil's Cake (Ganache meio-amargo)"),
]

# Decorações (observacao, nome, categoria)
DECORACOES = [
    ('Decoração com tema de festa junina', 'Flores Silvestres', 'Vintage'),
    ('Decoração com flores naturais', 'Festa Junina', 'Floral'),
    ('Decoração com tema de aniversário infantil', 'Aniversário Infantil', 'My Carambolo'),
    ('Decoração elegante para casamento', 'Casamento Elegante', 'Shag Cake'),
]

# Adicionais (descricao)
ADICIONAIS = [
    'Disco ball',
    'Desenho',
    'Pérolas na finalização',
    'Metalizado (Prata ou Dourado)',
    'Glitter',
    'Cereja (Com ou sem glitter)',
    'Laços',
    'Escrita',
    'Borda (Topo e Base)',
    'Lacinhos',
]

# Mapeamento adicional_decoracao (decoracao_idx 0-based -> lista de adicional_idx 0-based)
ADICIONAL_DECORACAO_MAP = {
    0: [0, 1, 2, 3, 4, 5, 6, 7],       # Vintage
    1: [0, 2, 4, 7, 8],                  # Floral
    2: [8, 9],                            # My Carambolo
    3: [4],                               # Shag Cake
}

# Produtos Fornada (produto, descricao, valor, categoria)
PRODUTOS_FORNADA = [
    ('Pão de Queijo', 'Pão de queijo artesanal', 8.00, 'Salgados'),
    ('Pão Francês', 'Pão francês crocante', 5.00, 'Padaria'),
    ('Croissant', 'Croissant de manteiga', 12.00, 'Salgados'),
    ('Brioche', 'Brioche doce', 10.00, 'Doces'),
    ('Empada de Frango', 'Empada recheada de frango desfiado', 9.00, 'Salgados'),
    ('Coxinha Gourmet', 'Coxinha cremosa com catupiry', 10.00, 'Salgados'),
    ('Bolo de Cenoura c/ Chocolate', 'Bolo caseiro com cobertura de chocolate', 15.00, 'Doces'),
    ('Enroladinho de Salsicha', 'Enroladinho crocante artesanal', 7.00, 'Salgados'),
]

# Formatos de bolo
FORMATOS_BOLO = ['CIRCULO', 'CORACAO', 'QUADRADO', 'RETANGULAR']

# Tamanhos de bolo
TAMANHOS_BOLO = ['TAMANHO_5', 'TAMANHO_7', 'TAMANHO_12', 'TAMANHO_15', 'TAMANHO_20']

# Preço base por tamanho (para cálculo do valor do pedido)
PRECO_BASE_TAMANHO = {
    'TAMANHO_5': 60.00,
    'TAMANHO_7': 85.00,
    'TAMANHO_12': 120.00,
    'TAMANHO_15': 160.00,
    'TAMANHO_20': 220.00,
}

# Categorias de bolo
CATEGORIAS_BOLO = ['Carambolo', 'Casamento', 'Aniversário', 'Corporativo', 'Infantil']

# Status do pedido
STATUS_PEDIDO = ['PENDENTE', 'PAGO', 'CONCLUIDO', 'CANCELADO']

# Tipos de entrega
TIPOS_ENTREGA = ['ENTREGA', 'RETIRADA']

# URLs de imagens placeholder
IMAGEM_BASE_URL = 'https://picsum.photos/seed'

# Separador CSV padrão
CSV_SEPARATOR = ';'
CSV_ENCODING = 'utf-8'
