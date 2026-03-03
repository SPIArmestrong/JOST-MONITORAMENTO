# Monitoramento OEE - Projeto Standalone

Projeto Flask simplificado focado na tela de **Monitoramento OEE por Centro de Trabalho** com integração ao banco de dados SQL Server.

## 🎯 Objetivo

Visualizar indicadores OEE (Overall Equipment Effectiveness) em tempo real, integrado com banco de dados SQL Server através de stored procedures.

## 📋 Funcionalidades

- **Gauges (medidores)**: Performance, Disponibilidade, Qualidade, OEE
- **Status do centro**: Produzindo/Parado com tempo
- **Informações do turno**: Turno atual, operadores, peças produzidas
- **Gráficos**: Produção por hora, principais paradas, problemas de qualidade
- **Tabela de materiais**: Materiais em produção e desvios associados
- **Medalha 5S**: Status do programa 5S do centro
- **Atualização automática**: Dados atualizados a cada 5 segundos
- **Detalhes de desvios**: Visualização completa de desvios com imagens e procedimentos

## 🚀 Como rodar

**Requisitos:** Python **3.9 ou superior** (recomendado 3.10+). **Não é necessário atualizar o Python do sistema** — o projeto usa ambiente virtual (`venv`), que isola as dependências da versão do Python já instalada.

### 1. Criar ambiente virtual

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Instalar dependências

```powershell
pip install -r requirements.txt
```

### 3. Configurar banco de dados

1. Copie o arquivo de exemplo:
   ```powershell
   copy .env.example .env
   ```

2. Edite o arquivo `.env` e configure as credenciais do banco (e opcionalmente o Plex MES):
   ```env
   # SQL Server - Localhost (desenvolvimento)
   DB_LOCALHOST_DRIVER=ODBC Driver 17 for SQL Server
   DB_LOCALHOST_SERVER=localhost
   DB_LOCALHOST_DATABASE=JOST_INTEGRATION_PRD
   DB_LOCALHOST_TRUSTED_CONNECTION=yes
   DB_LOCALHOST_TRUST_CERT=yes

   # Opcional: Plex MES (detalhes de desvios)
   # MES_MAIN_USER=usuario
   # MES_MAIN_PASSWORD=senha
   ```

### 4. Rodar o servidor

**Opção 1: Ativar venv e executar manualmente**
```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

**Opção 2: Executar diretamente com Python do venv**
```powershell
.\venv\Scripts\python.exe app.py
```

**Importante:** Sempre use o Python do ambiente virtual (`venv\Scripts\python.exe`) ou ative o venv antes de executar. Não use `py app.py` diretamente.

**Para parar o servidor:** use `Ctrl+C` no terminal.

### 5. Acessar

```
http://127.0.0.1:5000/monitoramento/oee?ct=M01
```

**Parâmetros:**
- `ct`: Código do centro de trabalho (ex: M01, D01, P03)

**Comprovar que não foi preciso atualizar o Python em produção:** no servidor, dentro da pasta do projeto, execute:
```powershell
.\venv\Scripts\python.exe --version
```
Anote a versão exibida (ex: `Python 3.10.11`). O aplicativo roda com essa versão, sem alterar o Python instalado no sistema. Se quiser documentar formalmente, registre em um checklist de deploy: "Python em uso: \<versão\>, sem atualização do sistema."

## 📁 Estrutura do Projeto

```
oee-monitor-standalone/
├── app.py                      # Aplicação Flask principal
├── config.py                   # Configurações e connection strings
├── data_service.py             # Serviço de dados (integração com banco)
├── templates/
│   ├── index.html              # Página inicial
│   ├── monitoring_oee.html     # Template da tela OEE
│   └── dev_detail_physical.html # Template de detalhes de desvio
├── static/
│   ├── axios.min.js            # Cliente HTTP (frontend)
│   ├── plotly-latest.min.js    # Gráficos (gauges, barras)
│   └── images/
│       ├── medal1.png          # Medalha Ouro 5S
│       ├── medal2.png          # Medalha Prata 5S
│       ├── medal3.png          # Medalha Bronze 5S
│       └── medal4.png          # Local Auditado 5S
├── requirements.txt            # Dependências Python
├── .env                        # Credenciais (não commitado)
├── .env.example                # Exemplo de configuração
├── web.config                  # Configuração IIS (deploy)
├── README.md                   # Este arquivo
├── logs/                       # Logs da aplicação (oee.log, stdout no IIS)
└── docs/                       # Documentação
    ├── HYPERLINK_DESVIO.md     # Documentação do hyperlink de desvios
    ├── OPERADORES_EXPLICACAO.md # Documentação da seção Operadores
    ├── PROGRAMA_5S_EXPLICACAO.md # Documentação do Programa 5S
    ├── QUERIES_DASHBOARD.md    # Queries SQL e procedures do dashboard
    ├── TABELAS_PLEX_META_OEE.md # Documentação das tabelas PLEX
    └── WORKCENTERS_JDT.md      # Documentação dos workcenters JDT
```

## 🗄️ Integração com Banco de Dados

O projeto utiliza **stored procedures** para buscar dados do banco SQL Server.

### Procedures utilizadas

- **`dbo.PROC_GET_OEE_CURRENT_METRICS`** – Métricas atuais (header, gauges, Produzido, turno, operadores). Parâmetro: `@Workcenter`.
- **`dbo.PROC_GET_OEE_PARTS`** – Lista de materiais/peças do turno (fonte: Mach_2_OEE_Cavity_Info + Mach_2_OEE_v2). Parâmetro: `@Workcenter`.
- **`dbo.PROC_GET_OEE_TIME_SERIES`** – Produção por hora (gráfico). Parâmetro: `@Workcenter`.
- **`dbo.PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION`** – Top 5 paradas (minutos). Parâmetro: `@Workcenter`.
- **`dbo.PROC_GET_OEE_TOP_QUALITY_PROBLEMS`** – Top 5 problemas de qualidade. Parâmetro: `@Workcenter`.

Para detalhes das procedures e queries, consulte `docs/QUERIES_DASHBOARD.md`.

### Como funciona

1. O frontend faz requisição POST para `/monitoramento/oee?ct={workcenter}`
2. O backend chama `get_oee_data_from_db(workcenter)`
3. A função executa `PROC_GET_OEE_CURRENT_METRICS` e `PROC_GET_OEE_PARTS`, além das procedures complementares (time series, top paradas, top qualidade), e busca desvios, medalha 5S e meta OEE (JDT/PLEX)
4. Os dados são formatados e retornados como JSON
5. O frontend atualiza a interface automaticamente

### Fallback

Se o banco não estiver disponível, o sistema usa dados mockados automaticamente.

## ⚙️ Configuração

### Variáveis de Ambiente (.env)

O arquivo `.env` contém as configurações de conexão. Para desenvolvimento com banco único use `DB_LOCALHOST_*` e opcionalmente `SPIDEV_ENVIRONMENT=spidev`. Para QAS/PROD use `DB_JDT_*`, `DB_PLEX_*`, `DB_FTM_*`, `ENVIRONMENT=prod` e, se necessário, `MES_MAIN_USER` e `MES_MAIN_PASSWORD` (Plex MES).

Exemplo (localhost):

```env
# SQL Server - Localhost
DB_LOCALHOST_DRIVER=ODBC Driver 17 for SQL Server
DB_LOCALHOST_SERVER=localhost
DB_LOCALHOST_DATABASE=JOST_INTEGRATION_PRD
DB_LOCALHOST_TRUSTED_CONNECTION=yes
DB_LOCALHOST_TRUST_CERT=yes
```

### Uso no código

```python
from config import get_connection_string, PROCEDURES

# Obter connection string
conn_str = get_connection_string('localhost')

# Nome da procedure
proc_name = PROCEDURES['OEE_CURRENT_METRICS']  # 'dbo.PROC_GET_OEE_CURRENT_METRICS'
```

## 📊 Dados Retornados

A função `get_oee_data()` retorna um dicionário com:

```python
{
    'workcenter': str,              # Ex: 'M01-MONTAGEM'
    'status': str,                  # 'Produção' ou 'Parado'
    'reason': str,                  # Motivo da parada (ou '-')
    'statusTime': str,              # Tempo no status atual
    'performance': str,             # Performance (%)
    'availability': str,            # Disponibilidade (%)
    'quality': str,                # Qualidade (%)
    'oee': str,                    # OEE (%)
    'oeeGoal': str,                # Meta de OEE (%)
    'totalParts': str,             # Total de peças produzidas
    'expectedParts': str,          # Peças esperadas
    'producingAvailability': str,  # Tempo produzindo (minutos)
    'stoppedAvailability': str,   # Tempo parado (minutos)
    'approvedQuality': str,        # Peças aprovadas
    'rejectedQuality': str,        # Peças reprovadas (scrap)
    'shiftOee': str,              # Turno ('1', '2', '3', 'Extra')
    'currentOperators': str,      # Operadores atuais
    'expectedOperators': str,     # Operadores esperados
    'part': list,                 # Lista de materiais ['PART001', 'PART002']
    'medal': str,                 # Medalha 5S ('1', '2', '3', '4')
    'piecesProducedPerHour': list, # [{x: '9h', y: 100}, ...]
    'topStops': list,             # [{reason: 'Parada X', time: 30}, ...]
    'topQualityProblems': list,   # [{reason: 'Problema Y', time: 15}, ...]
    'deviation': list,            # [{deviationId: 'DEV001', status: 5}, ...]
    '_dataSource': str            # 'database' ou 'mock'
}
```

## 🛠️ Tecnologias

- **Flask**: Framework web Python
- **SQL Server**: Banco de dados
- **pyodbc**: Driver ODBC para SQL Server
- **pandas**: Manipulação de dados
- **Plotly.js**: Gráficos (gauges, linhas, barras) – carregado em `static/`
- **Axios**: Cliente HTTP no frontend – carregado em `static/`
- **HTML/CSS/JavaScript**: Frontend

## 📝 Notas Importantes

### Meta de OEE

A meta de OEE é buscada da tabela **`PLEX_REGISTER_GOAL`** (banco PLEX) baseada no workcenter e turno:
- Primeiro busca `Workcenter_Key` em `TEMP_WORKCENTER_STATUS`
- Depois busca a meta em `PLEX_REGISTER_GOAL` usando o `Workcenter_Key` e o turno
- Se não encontrar, usa valores padrão por turno:
  - Turno 1: 85%
  - Turno 2: 82%
  - Turno 3: 80%
  - Turno Extra: 75%

Para mais detalhes, consulte `docs/TABELAS_PLEX_META_OEE.md`.

### Timer de Atualização

Os dados são atualizados automaticamente a cada **5 segundos**.

### Indicador de Origem dos Dados

O sistema mostra visualmente se os dados vêm do banco (`DATABASE`) ou são mockados (`MOCK`).

### Logs

A aplicação grava logs em `logs/oee.log` (tratativas OEE, procedures vazias, erros de comunicação). O diretório `logs/` é criado automaticamente ao iniciar.

## 🔧 Troubleshooting

### Erro de conexão com banco

1. Verifique se o SQL Server está rodando
2. Verifique as credenciais no arquivo `.env`
3. Verifique se o ODBC Driver está instalado
4. Verifique se as procedures (PROC_GET_OEE_CURRENT_METRICS e demais em `config.PROCEDURES`) existem no banco

### Dados não atualizam

1. Verifique o console do navegador (F12)
2. Verifique os logs do servidor Python
3. Verifique se a requisição está sendo feita corretamente

### Procedure não encontrada

Certifique-se de que as procedures listadas em `config.PROCEDURES` (PROC_GET_OEE_CURRENT_METRICS, PROC_GET_OEE_PARTS, etc.) existem no banco. Consulte `docs/QUERIES_DASHBOARD.md` para referência.

## 📚 Documentação Adicional

- **HYPERLINK_DESVIO.md**: Como funciona o hyperlink de desvios e detalhes físicos
- **OPERADORES_EXPLICACAO.md**: Funcionamento da seção de Operadores
- **PROGRAMA_5S_EXPLICACAO.md**: Como funciona o Programa 5S e sistema de medalhas
- **QUERIES_DASHBOARD.md**: Queries SQL utilizadas no dashboard
- **TABELAS_PLEX_META_OEE.md**: Relação entre TEMP_WORKCENTER_STATUS e PLEX_REGISTER_GOAL
- **WORKCENTERS_JDT.md**: Documentação dos workcenters e integração JDT

## 📄 Licença

Projeto interno da JOST.
