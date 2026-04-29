# =====================================================
# gerar_dados.py — Geração de dados fictícios
# Confeitaria Carambolo | Banco teiko
# =====================================================
# Gera arquivos .xlsx e .csv com dados realistas e
# "sujeiras" propositais para evidenciar o trabalho do ETL.
# =====================================================

import sys
import random
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker

# Adiciona diretório raiz ao path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config

fake = Faker('pt_BR')
Faker.seed(42)
random.seed(42)
np.random.seed(42)


# =====================================================
# FUNÇÕES AUXILIARES — Introdução de "sujeiras"
# =====================================================

def sujar_telefone(telefone_limpo: str) -> str:
    """Aplica formatações inconsistentes ao telefone."""
    digitos = ''.join(filter(str.isdigit, telefone_limpo))
    if len(digitos) < 11:
        digitos = '11' + digitos
    if len(digitos) == 11:
        ddd = digitos[:2]
        num = digitos[2:]
    elif len(digitos) >= 13:
        ddd = digitos[2:4]
        num = digitos[4:]
    else:
        ddd = digitos[:2]
        num = digitos[2:]

    formatos = [
        f'({ddd}) {num[:5]}-{num[5:]}',          # (11) 99999-9999
        f'{ddd}{num}',                             # 11999999999
        f'+55{ddd}{num}',                          # +5511999999999
        f'+55 ({ddd}) {num[:5]}-{num[5:]}',        # +55 (11) 99999-9999
        f'({ddd}){num[:5]}-{num[5:]}',             # (11)99999-9999
        f'{ddd} {num[:5]} {num[5:]}',              # 11 99999 9999
        f'+55({ddd}){num[:5]}-{num[5:]}',          # +55(11)99999-9999
        f'55{ddd}{num}',                           # 5511999999999
    ]
    return random.choice(formatos)


def sujar_nome(nome: str) -> str:
    """Aplica variações de capitalização ao nome."""
    opcao = random.random()
    if opcao < 0.15:
        return nome.upper()           # MARIA SILVA
    elif opcao < 0.25:
        return nome.lower()           # maria silva
    elif opcao < 0.35:
        return '  ' + nome + '  '     # espaços extras
    elif opcao < 0.40:
        return nome.swapcase()        # mARIA sILVA
    return nome                        # Normal (60%)


def sujar_status(status: str) -> str:
    """Aplica variações ao status do pedido."""
    opcao = random.random()
    if opcao < 0.10:
        return ' ' + status            # espaço antes
    elif opcao < 0.18:
        return status + ' '            # espaço depois
    elif opcao < 0.25:
        return status.lower()          # minúsculo
    elif opcao < 0.30:
        return status.capitalize()     # Pendente
    return status                       # Normal (70%)


def sujar_valor(valor: float) -> str:
    """Aplica formatações inconsistentes ao valor monetário."""
    opcao = random.random()
    if opcao < 0.15:
        return f'R$ {valor:.2f}'.replace('.', ',')    # R$ 99,90
    elif opcao < 0.25:
        return f'R${valor:.2f}'.replace('.', ',')     # R$99,90
    elif opcao < 0.35:
        return str(valor).replace('.', ',')           # 99,9
    return f'{valor:.2f}'                              # 99.90 (65%)


def sujar_data(data: datetime) -> str:
    """Aplica formatações inconsistentes à data."""
    opcao = random.random()
    if opcao < 0.20:
        return data.strftime('%d/%m/%Y')                # 01/03/2026
    elif opcao < 0.30:
        return data.strftime('%d-%m-%Y')                # 01-03-2026
    elif opcao < 0.40:
        meses = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
                 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
        return f'{data.day:02d}-{meses[data.month-1]}-{data.year}'  # 01-Mar-2026
    return data.strftime('%Y-%m-%d')                    # 2026-03-01 (60%)


def sujar_cep(cep: str) -> str:
    """Aplica variações ao formato do CEP."""
    digitos = ''.join(filter(str.isdigit, cep))
    if random.random() < 0.4:
        return f'{digitos[:5]}-{digitos[5:]}'   # 01234-567
    return digitos                               # 01234567


def sujar_tipo_entrega(tipo: str) -> str:
    """Aplica variações ao tipo de entrega."""
    opcao = random.random()
    if opcao < 0.10:
        return tipo.lower()        # entrega / retirada
    elif opcao < 0.18:
        return tipo.capitalize()   # Entrega / Retirada
    elif opcao < 0.23:
        return ' ' + tipo
    return tipo


# =====================================================
# GERAÇÃO DE DADOS DE CATÁLOGO
# =====================================================

def gerar_massas() -> pd.DataFrame:
    """Gera catálogo de massas."""
    dados = []
    for sabor, valor in config.MASSAS:
        dados.append({
            'sabor': sabor,
            'valor': sujar_valor(valor),
            'is_ativo': 1,
        })
    return pd.DataFrame(dados)


def gerar_coberturas() -> pd.DataFrame:
    """Gera catálogo de coberturas."""
    dados = []
    for cor, descricao in config.COBERTURAS:
        dados.append({
            'cor': cor,
            'descricao': descricao,
            'is_ativo': 1,
        })
    return pd.DataFrame(dados)


def gerar_recheios_unitarios() -> pd.DataFrame:
    """Gera catálogo de recheios unitários."""
    dados = []
    for sabor, descricao, valor in config.RECHEIOS_UNITARIOS:
        dados.append({
            'sabor': sabor,
            'descricao': descricao,
            'valor': sujar_valor(valor),
            'is_ativo': 1,
        })
    return pd.DataFrame(dados)


def gerar_produtos_fornada() -> pd.DataFrame:
    """Gera catálogo de produtos da fornada."""
    dados = []
    for produto, descricao, valor, categoria in config.PRODUTOS_FORNADA:
        dados.append({
            'produto': produto,
            'descricao': descricao,
            'valor': sujar_valor(valor),
            'categoria': categoria,
            'is_ativo': 1,
        })
    return pd.DataFrame(dados)


# =====================================================
# GERAÇÃO DE USUÁRIOS E ENDEREÇOS
# =====================================================

def gerar_usuarios(n: int = 120) -> pd.DataFrame:
    """Gera dados de usuários com sujeiras propositais."""
    dados = []
    generos = ['Masculino', 'Feminino', 'Prefiro não informar']

    for i in range(n):
        genero = random.choices(generos, weights=[45, 45, 10])[0]

        if genero == 'Masculino':
            nome = fake.name_male()
        elif genero == 'Feminino':
            nome = fake.name_female()
        else:
            nome = fake.name()

        # Gera telefone celular
        ddd = random.choice(['11', '21', '31', '19', '13', '15'])
        numero = f'9{random.randint(1000, 9999)}{random.randint(1000, 9999)}'
        telefone_limpo = f'{ddd}{numero}'

        # Data de nascimento (1960-2005)
        data_nasc = fake.date_of_birth(minimum_age=21, maximum_age=66)

        is_admin = 1 if i < 2 else 0  # primeiros 2 são admin
        is_ativo = 0 if random.random() < 0.05 else 1

        dados.append({
            'nome': sujar_nome(nome),
            'senha': config.HASH_SENHA_PADRAO,
            'contato': sujar_telefone(telefone_limpo),
            'data_nascimento': sujar_data(datetime.combine(data_nasc, datetime.min.time())),
            'genero': genero,
            'imagem_url': None,
            'sys_admin': is_admin,
            'is_ativo': is_ativo,
        })

    # Introduzir ~5% de duplicatas
    n_duplicatas = max(1, int(n * 0.05))
    indices = random.sample(range(len(dados)), n_duplicatas)
    for idx in indices:
        dados.append(dados[idx].copy())

    random.shuffle(dados)
    return pd.DataFrame(dados)


def gerar_enderecos(n_usuarios: int, n: int = 180) -> pd.DataFrame:
    """Gera endereços associados aos usuários."""
    dados = []
    bairros_sp = [
        'Centro', 'Bela Vista', 'Pinheiros', 'Vila Mariana', 'Mooca',
        'Itaim Bibi', 'Jardim Paulista', 'Santana', 'Lapa', 'Consolação',
        'Liberdade', 'Perdizes', 'Vila Madalena', 'Brooklin', 'Campo Belo',
        'Butantã', 'Tatuapé', 'Vila Prudente', 'Penha', 'São Miguel',
    ]

    nomes_endereco = [None, 'Casa', 'Trabalho', 'Outro']

    for i in range(n):
        usuario_id = random.randint(1, n_usuarios)
        cep = f'{random.randint(1000, 9999):04d}{random.randint(0, 999):03d}0'

        dados.append({
            'nome': random.choice(nomes_endereco),
            'cep': sujar_cep(cep),
            'estado': random.choices(['SP', 'RJ', 'MG'], weights=[80, 12, 8])[0],
            'cidade': random.choices(
                ['São Paulo', 'Campinas', 'Santos', 'Guarulhos', 'Osasco'],
                weights=[60, 15, 10, 10, 5]
            )[0],
            'bairro': random.choice(bairros_sp),
            'logradouro': f'Rua {fake.last_name()}',
            'numero': str(random.randint(1, 5000)),
            'complemento': random.choice([None, None, None, f'Apto {random.randint(1,500)}', 'Bloco A', 'Casa 2']),
            'referencia': random.choice([None, None, 'Perto da praça', 'Próximo ao mercado', 'Em frente à farmácia']),
            'usuario_id': usuario_id,
            'is_ativo': 1,
        })

    return pd.DataFrame(dados)


# =====================================================
# GERAÇÃO DE PEDIDOS DE BOLO (desnormalizado)
# =====================================================

def gerar_pedidos_bolo(
    n: int = 500,
    n_usuarios: int = 120,
    n_enderecos: int = 180,
) -> pd.DataFrame:
    """
    Gera pedidos de bolo desnormalizados.
    Cada linha contém dados que o ETL decomporá em:
    recheio_pedido + bolo + pedido_bolo + resumo_pedido
    """
    dados = []

    # Distribuição temporal (jul/2025 ~ jun/2026)
    data_inicio = datetime(2025, 7, 1)
    data_fim = datetime(2026, 6, 30)
    total_dias = (data_fim - data_inicio).days

    # Pesos por mês (mais pedidos em meses festivos)
    pesos_mes = {
        7: 1.0, 8: 1.0, 9: 1.0, 10: 1.3,    # Out: dia das crianças
        11: 1.0, 12: 2.0,                      # Dez: natal/ano novo
        1: 0.8, 2: 1.2, 3: 1.0, 4: 1.3,       # Fev: carnaval, Abr: páscoa
        5: 1.5, 6: 1.5,                         # Mai: dia das mães, Jun: festas juninas
    }

    # Gera datas com pesos
    datas_pedido = []
    for _ in range(n):
        while True:
            data = data_inicio + timedelta(days=random.randint(0, total_dias))
            peso = pesos_mes.get(data.month, 1.0)
            if random.random() < peso / 2.0:
                datas_pedido.append(data)
                break

    # Status com distribuição realista
    status_choices = random.choices(
        config.STATUS_PEDIDO,
        weights=[15, 25, 50, 10],
        k=n
    )

    massas = [m[0] for m in config.MASSAS]
    recheios = [r[0] for r in config.RECHEIOS_UNITARIOS]
    coberturas = [c[0] for c in config.COBERTURAS]
    decoracoes = [d[1] for d in config.DECORACOES]

    # Observações possíveis
    observacoes = [
        None, None, None, None,  # 40% sem observação
        'Sem cobertura de chocolate',
        'Com tema de casamento',
        'Escrever Feliz Aniversário',
        'Sem glúten',
        'Pouco açúcar',
        'Entregar após as 14h',
        'Ligar antes de entregar',
        'Bolo surpresa - não mostrar ao cliente',
        'Decoração minimalista',
        'Adicionar velas de aniversário',
    ]

    for i in range(n):
        data_pedido = datas_pedido[i]
        dias_entrega = random.randint(3, 14)
        data_entrega = data_pedido + timedelta(days=dias_entrega)

        usuario_id = random.randint(1, n_usuarios)
        nome_cliente = fake.name()
        ddd = random.choice(['11', '21', '31', '19'])
        telefone = f'{ddd}9{random.randint(10000000, 99999999)}'

        # Seleção do bolo
        massa = random.choice(massas)
        recheio_1 = random.choice(recheios)
        recheio_2 = random.choice([r for r in recheios if r != recheio_1])
        cobertura = random.choice(coberturas)
        decoracao = random.choice(decoracoes)
        formato = random.choice(config.FORMATOS_BOLO)
        tamanho = random.choice(config.TAMANHOS_BOLO)
        categoria = random.choice(config.CATEGORIAS_BOLO)

        # Cálculo do valor
        preco_base = config.PRECO_BASE_TAMANHO[tamanho]
        valor_massa = dict(config.MASSAS).get(massa, 5.0)
        valor_total = preco_base + valor_massa + 10.0 + 10.0  # + 2 recheios
        valor_total = round(valor_total * random.uniform(0.95, 1.10), 2)

        tipo_entrega = random.choices(
            config.TIPOS_ENTREGA, weights=[60, 40]
        )[0]

        endereco_id = random.randint(1, n_enderecos) if tipo_entrega == 'ENTREGA' else None

        status = status_choices[i]

        # Data de entrega real (para CONCLUIDO)
        data_entrega_real = None
        if status == 'CONCLUIDO':
            atraso = random.randint(-1, 3)  # pode entregar antes ou com atraso
            data_entrega_real = data_entrega + timedelta(days=atraso)

        dados.append({
            'nome_cliente': sujar_nome(nome_cliente),
            'telefone_cliente': sujar_telefone(telefone),
            'usuario_id': usuario_id,
            'sabor_massa': massa,
            'sabor_recheio_1': recheio_1,
            'sabor_recheio_2': recheio_2,
            'cor_cobertura': cobertura,
            'nome_decoracao': decoracao,
            'formato': formato,
            'tamanho': tamanho,
            'categoria': categoria,
            'observacao': random.choice(observacoes),
            'data_previsao_entrega': sujar_data(data_entrega),
            'data_ultima_atualizacao': data_pedido.strftime('%Y-%m-%d %H:%M:%S'),
            'tipo_entrega': sujar_tipo_entrega(tipo_entrega),
            'endereco_id': endereco_id,
            'status': sujar_status(status),
            'valor': sujar_valor(valor_total),
            'data_pedido': sujar_data(data_pedido),
            'data_entrega': sujar_data(data_entrega_real) if data_entrega_real else None,
        })

    # Introduzir ~3% de duplicatas
    n_dup = max(1, int(n * 0.03))
    for idx in random.sample(range(len(dados)), n_dup):
        dados.append(dados[idx].copy())

    random.shuffle(dados)
    return pd.DataFrame(dados)


# =====================================================
# GERAÇÃO DE PEDIDOS DE FORNADA (desnormalizado)
# =====================================================

def gerar_pedidos_fornada(
    n: int = 200,
    n_usuarios: int = 120,
    n_enderecos: int = 180,
) -> pd.DataFrame:
    """
    Gera pedidos de fornada desnormalizados.
    O ETL decomporá em: fornada + fornada_da_vez + pedido_fornada + resumo_pedido
    """
    dados = []
    produtos = [p[0] for p in config.PRODUTOS_FORNADA]

    # Distribuição temporal
    data_inicio = datetime(2025, 7, 1)
    data_fim = datetime(2026, 6, 30)
    total_dias = (data_fim - data_inicio).days

    status_choices = random.choices(
        config.STATUS_PEDIDO,
        weights=[10, 30, 55, 5],
        k=n
    )

    for i in range(n):
        data_pedido = data_inicio + timedelta(days=random.randint(0, total_dias))
        dias_entrega = random.randint(1, 5)
        data_entrega = data_pedido + timedelta(days=dias_entrega)

        usuario_id = random.randint(1, n_usuarios)
        nome_cliente = fake.name()
        ddd = random.choice(['11', '21', '31'])
        telefone = f'{ddd}9{random.randint(10000000, 99999999)}'

        produto = random.choice(produtos)
        quantidade = random.randint(1, 20)
        preco_unit = dict((p[0], p[2]) for p in config.PRODUTOS_FORNADA).get(produto, 10.0)
        valor_total = round(preco_unit * quantidade, 2)

        tipo_entrega = random.choices(config.TIPOS_ENTREGA, weights=[50, 50])[0]
        endereco_id = random.randint(1, n_enderecos) if tipo_entrega == 'ENTREGA' else None

        status = status_choices[i]

        # Fornada: define período de 1 semana que contém a data do pedido
        inicio_semana = data_pedido - timedelta(days=data_pedido.weekday())
        fim_semana = inicio_semana + timedelta(days=6)

        horarios_retirada = [None, '08:00', '09:00', '10:00', '11:00', '14:00', '15:00', '16:00']

        dados.append({
            'nome_produto': produto,
            'quantidade': quantidade,
            'nome_cliente': sujar_nome(nome_cliente),
            'telefone_cliente': sujar_telefone(telefone),
            'usuario_id': usuario_id,
            'data_previsao_entrega': sujar_data(data_entrega),
            'tipo_entrega': sujar_tipo_entrega(tipo_entrega),
            'endereco_id': endereco_id,
            'horario_retirada': random.choice(horarios_retirada) if tipo_entrega == 'RETIRADA' else None,
            'observacoes': random.choice([None, None, None, 'Sem embalagem', 'Entregar quentinho', 'Ligar antes']),
            'fornada_data_inicio': sujar_data(inicio_semana),
            'fornada_data_fim': sujar_data(fim_semana),
            'status': sujar_status(status),
            'valor': sujar_valor(valor_total),
            'data_pedido': sujar_data(data_pedido),
            'data_entrega': sujar_data(data_entrega) if status == 'CONCLUIDO' else None,
        })

    # ~3% duplicatas
    n_dup = max(1, int(n * 0.03))
    for idx in random.sample(range(len(dados)), n_dup):
        dados.append(dados[idx].copy())

    random.shuffle(dados)
    return pd.DataFrame(dados)


# =====================================================
# FUNÇÃO PRINCIPAL
# =====================================================

def main():
    """Gera todos os arquivos de dados fictícios."""
    print('=' * 60)
    print('GERAÇÃO DE DADOS FICTÍCIOS — Confeitaria Carambolo')
    print('=' * 60)

    output_dir = config.DATA_RAW_PATH
    output_dir.mkdir(parents=True, exist_ok=True)

    # ----- Catálogos (CSV) -----
    print('\n[1/7] Gerando catálogos...')

    massas_df = gerar_massas()
    massas_df.to_csv(
        output_dir / 'massas.csv',
        sep=config.CSV_SEPARATOR, encoding=config.CSV_ENCODING, index=False
    )
    print(f'  ✓ massas.csv: {len(massas_df)} registros')

    coberturas_df = gerar_coberturas()
    coberturas_df.to_csv(
        output_dir / 'coberturas.csv',
        sep=config.CSV_SEPARATOR, encoding=config.CSV_ENCODING, index=False
    )
    print(f'  ✓ coberturas.csv: {len(coberturas_df)} registros')

    recheios_df = gerar_recheios_unitarios()
    recheios_df.to_csv(
        output_dir / 'recheios_unitarios.csv',
        sep=config.CSV_SEPARATOR, encoding=config.CSV_ENCODING, index=False
    )
    print(f'  ✓ recheios_unitarios.csv: {len(recheios_df)} registros')

    produtos_df = gerar_produtos_fornada()
    produtos_df.to_csv(
        output_dir / 'produtos_fornada.csv',
        sep=config.CSV_SEPARATOR, encoding=config.CSV_ENCODING, index=False
    )
    print(f'  ✓ produtos_fornada.csv: {len(produtos_df)} registros')

    # ----- Usuários (XLSX) -----
    print('\n[2/7] Gerando usuários...')
    n_usuarios = 120
    usuarios_df = gerar_usuarios(n_usuarios)
    usuarios_df.to_excel(
        output_dir / 'usuarios.xlsx',
        index=False, engine='openpyxl'
    )
    print(f'  ✓ usuarios.xlsx: {len(usuarios_df)} registros (com duplicatas)')

    # ----- Endereços (CSV) -----
    print('\n[3/7] Gerando endereços...')
    n_enderecos = 180
    enderecos_df = gerar_enderecos(n_usuarios, n_enderecos)
    enderecos_df.to_csv(
        output_dir / 'enderecos.csv',
        sep=config.CSV_SEPARATOR, encoding=config.CSV_ENCODING, index=False
    )
    print(f'  ✓ enderecos.csv: {len(enderecos_df)} registros')

    # ----- Pedidos de Bolo (XLSX) -----
    print('\n[4/7] Gerando pedidos de bolo...')
    pedidos_bolo_df = gerar_pedidos_bolo(
        n=500, n_usuarios=n_usuarios, n_enderecos=n_enderecos
    )
    pedidos_bolo_df.to_excel(
        output_dir / 'pedidos_bolo.xlsx',
        index=False, engine='openpyxl'
    )
    print(f'  ✓ pedidos_bolo.xlsx: {len(pedidos_bolo_df)} registros (com duplicatas)')

    # ----- Pedidos de Fornada (XLSX) -----
    print('\n[5/7] Gerando pedidos de fornada...')
    pedidos_fornada_df = gerar_pedidos_fornada(
        n=200, n_usuarios=n_usuarios, n_enderecos=n_enderecos
    )
    pedidos_fornada_df.to_excel(
        output_dir / 'pedidos_fornada.xlsx',
        index=False, engine='openpyxl'
    )
    print(f'  ✓ pedidos_fornada.xlsx: {len(pedidos_fornada_df)} registros (com duplicatas)')

    # ----- Resumo -----
    print('\n' + '=' * 60)
    print('GERAÇÃO CONCLUÍDA COM SUCESSO!')
    print('=' * 60)

    total = (len(massas_df) + len(coberturas_df) + len(recheios_df) +
             len(produtos_df) + len(usuarios_df) + len(enderecos_df) +
             len(pedidos_bolo_df) + len(pedidos_fornada_df))

    print(f'\nTotal de registros gerados: {total}')
    print(f'Diretório de saída: {output_dir}')

    arquivos = list(output_dir.glob('*'))
    print(f'Arquivos criados: {len(arquivos)}')
    for arq in sorted(arquivos):
        tamanho = arq.stat().st_size / 1024
        print(f'  • {arq.name} ({tamanho:.1f} KB)')


if __name__ == '__main__':
    main()
