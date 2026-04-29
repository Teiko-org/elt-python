# 🍰 ETL — Confeitaria Carambolo

Pipeline ETL em Python para o sistema de gestão de pedidos da **Confeitaria Carambolo** (banco `teiko`).

## 📋 Descrição

Este projeto contém:

1. **Gerador de Dados** (`scripts/gerar_dados.py`) — Cria dados fictícios realistas em arquivos `.xlsx` e `.csv` com "sujeiras" propositais (formatação inconsistente, duplicatas, etc.)
2. **Pipeline ETL** (`scripts/etl_pipeline.py`) — Extrai, transforma e carrega os dados no banco MySQL `teiko`

### Fluxo do ETL

```
📁 Arquivos (.xlsx / .csv)     →    🔄 ETL Pipeline    →    🗄️ MySQL (teiko)
  ├─ usuarios.xlsx                  ├─ Extração              ├─ usuario
  ├─ enderecos.csv                  ├─ Transformação         ├─ endereco
  ├─ massas.csv                     │   ├─ Limpeza           ├─ massa
  ├─ coberturas.csv                 │   ├─ Padronização      ├─ cobertura
  ├─ recheios_unitarios.csv         │   ├─ Validação         ├─ decoracao
  ├─ produtos_fornada.csv           │   └─ Decomposição      ├─ recheio_pedido
  ├─ pedidos_bolo.xlsx              └─ Carga                 ├─ bolo
  └─ pedidos_fornada.xlsx                                    ├─ pedido_bolo
                                                             ├─ pedido_fornada
                                                             └─ resumo_pedido
```

## ⚙️ Pré-requisitos

- **Python** 3.10+
- **MySQL** 8.0+ com o banco `teiko` criado (`script-bd.sql`)

## 🚀 Instalação

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Configurar conexão MySQL
cp .env.example .env
# Edite o arquivo .env com suas credenciais
```

## 🔧 Configuração (.env)

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=sua_senha
MYSQL_DATABASE=teiko
```

## ▶️ Execução

### Opção 1: Via Linha de Comando (CLI)

```bash
# Passo 1: Gerar dados fictícios
python scripts/gerar_dados.py

# Passo 2: Executar ETL via CLI
python scripts/etl_pipeline.py
```

### Opção 2: Via API REST (Integração com App)

Para permitir que o aplicativo React Native envie arquivos e execute o ETL, inicie o servidor FastAPI:

```bash
# Iniciar o servidor ETL na porta 8001
python etl_server.py
```

A documentação da API (Swagger) estará disponível em: `http://localhost:8001/docs`

#### 🌐 Acesso via Rede Local (Testes no Celular)

Se você for testar o aplicativo em um dispositivo físico (celular) conectado na mesma rede Wi-Fi, o Windows Firewall pode bloquear o acesso à porta `8001`. 

Para liberar a porta, abra o **PowerShell como Administrador** e rode o comando abaixo:

```powershell
netsh advfirewall firewall add rule name="ETL Server Port 8001" dir=in action=allow protocol=TCP localport=8001
```

*Após rodar este comando, a API poderá ser acessada pelo app através do seu IP local (ex: `http://192.168.X.X:8001`).*

## 📊 Dados Gerados

| Arquivo | Formato | Registros | Descrição |
|---|---|---|---|
| `usuarios.xlsx` | XLSX | ~126 | Clientes e admins |
| `enderecos.csv` | CSV | ~180 | Endereços dos usuários |
| `massas.csv` | CSV | 10 | Tipos de massa |
| `coberturas.csv` | CSV | 6 | Coberturas disponíveis |
| `recheios_unitarios.csv` | CSV | 19 | Sabores de recheio |
| `produtos_fornada.csv` | CSV | 8 | Produtos da fornada |
| `pedidos_bolo.xlsx` | XLSX | ~515 | Pedidos de bolo (desnormalizado) |
| `pedidos_fornada.xlsx` | XLSX | ~206 | Pedidos de fornada (desnormalizado) |

## 🔄 Transformações Aplicadas

- **Nomes**: `str.strip().str.title()` — padronização de caixa
- **Telefones**: Normalização para formato `55XXXXXXXXXXX` (13 dígitos)
- **Status**: `str.strip().str.upper()` — validação contra lista permitida
- **Valores**: Remoção de `R$`, conversão de vírgula para ponto decimal
- **Datas**: Parsing multi-formato (dd/mm/yyyy, yyyy-mm-dd, dd-Mmm-yyyy)
- **CEP**: Remoção de hífen, padding para 8 dígitos
- **Duplicatas**: Remoção por chave de negócio
- **Decomposição**: `pedidos_bolo.xlsx` → `recheio_pedido` + `bolo` + `pedido_bolo` + `resumo_pedido`

## 📁 Estrutura do Projeto

```
ScriptPythonLeituraArquivos/
├── data/raw/                    # Dados fictícios gerados
├── scripts/
│   ├── gerar_dados.py           # Geração de dados
│   └── etl_pipeline.py          # Pipeline ETL
├── logs/                        # Logs de execução
├── config.py                    # Configurações centralizadas
├── .env.example                 # Template de configuração
├── requirements.txt             # Dependências Python
├── script-bd.sql                # Script do banco de dados
└── README.md                    # Esta documentação
```
