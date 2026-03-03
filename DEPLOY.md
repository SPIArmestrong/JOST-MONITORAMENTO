# Guia de Deploy para Produção - IIS

Este guia descreve como fazer o deploy da aplicação OEE Monitor no IIS (Internet Information Services).

## Pré-requisitos

1. **Python 3.9 ou superior** instalado no servidor (recomendado 3.10+). O uso de **ambiente virtual (venv)** isola as dependências e evita alterar o Python do sistema.
2. **IIS** com os seguintes módulos instalados:
   - **HTTP Platform Handler** (baixar do [site oficial](https://www.iis.net/downloads/microsoft/httpplatformhandler))
   - **URL Rewrite Module** (se usar regras de reescrita)
3. **ODBC Driver 17 for SQL Server** instalado no servidor
4. Acesso ao servidor para configurar o IIS e criar/copiar os arquivos da aplicação

## Estrutura de Arquivos para Deploy

Copie para o servidor a pasta do projeto (ou use a pasta `build_prod` como pacote de release). Estrutura esperada:

```
oee-monitor-standalone/
├── app.py
├── config.py
├── data_service.py
├── web.config
├── requirements.txt
├── .env                    (configurar com credenciais de produção; não versionar)
├── logs/                   (criado automaticamente; stdout.log e oee.log)
├── static/
│   ├── axios.min.js
│   ├── plotly-latest.min.js
│   └── images/
│       ├── medal1.png
│       ├── medal2.png
│       ├── medal3.png
│       └── medal4.png
└── templates/
    ├── dev_detail_physical.html
    ├── index.html
    └── monitoring_oee.html
```

## Passos de Deploy

### 1. Preparar o Ambiente Python

```powershell
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
.\venv\Scripts\Activate.ps1

# Instalar dependências
pip install -r requirements.txt
```

### 2. Configurar o arquivo .env

Configure o `.env` com as credenciais de produção:

- **`DB_JDT_*`** – Credenciais do banco JDT (Driver, Server, Database, User, Password, Trust_Cert)
- **`DB_PLEX_*`** – Credenciais do banco PLEX (PROD)
- **`DB_FTM_*`** – Credenciais do banco FTM (se utilizado)
- **`ENVIRONMENT=prod`** – Definir ambiente como produção
- **`MES_MAIN_USER`** e **`MES_MAIN_PASSWORD`** – Opcional; credenciais do Plex MES (detalhes de desvios)
- Remover ou comentar **`SPIDEV_ENVIRONMENT=spidev`** em produção

### 3. Configurar o web.config

Edite o `web.config` e ajuste os caminhos para o diretório da aplicação no servidor:

- **`processPath`**: Caminho completo para o **Python do venv** (ex: `D:\Apps\oee-monitor-standalone\venv\Scripts\python.exe` ou `...\.venv\Scripts\python.exe`)
- **`arguments`**: Comando para subir o Flask com a porta do IIS, ex: `-m flask run --port %HTTP_PLATFORM_PORT%`
- **`stdoutLogFile`**: Caminho onde o IIS grava stdout (ex: `D:\Apps\oee-monitor-standalone\logs\stdout.log` ou relativo `.\logs\stdout.log`)
- **`FLASK_APP`**: Caminho completo para `app.py` (ex: `D:\Apps\oee-monitor-standalone\app.py`)

**Exemplo (substitua `D:\Apps\oee-monitor-standalone` pelo seu caminho):**
```xml
<httpPlatform stdoutLogEnabled="true"
              stdoutLogFile="D:\Apps\oee-monitor-standalone\logs\stdout.log"
              startupTimeLimit="100"
              startupRetryCount="1"
              forwardWindowsAuthToken="true"
              processPath="D:\Apps\oee-monitor-standalone\venv\Scripts\python.exe"
              arguments="-m flask run --port %HTTP_PLATFORM_PORT%">
  <environmentVariables>
    <environmentVariable name="FLASK_APP" value="D:\Apps\oee-monitor-standalone\app.py" />
    <environmentVariable name="ENVIRONMENT" value="prod" />
  </environmentVariables>
</httpPlatform>
```

**Importante:**
- Use o **Python do ambiente virtual** em `processPath` para garantir as dependências corretas.
- O diretório `logs` deve existir e ter permissão de escrita para o App Pool (a aplicação também grava `logs/oee.log`).

### 4. Criar diretório de logs

Crie o diretório de logs e garanta permissão de escrita para o App Pool:

```powershell
mkdir logs
```

A aplicação grava em `logs/oee.log`; o IIS grava em `logs\stdout.log` (conforme `web.config`).

### 5. Configurar Site no IIS

1. Abra o **IIS Manager**
2. Clique com botão direito em **Sites** → **Add Website**
3. Configure:
   - **Site name**: `oee-monitor` (ou nome desejado)
   - **Physical path**: Caminho onde os arquivos foram copiados
   - **Binding**: 
     - Type: `http` ou `https`
     - IP address: `All Unassigned` ou IP específico
     - Port: `80` (ou porta desejada)
     - Host name: (opcional) domínio específico

### 6. Configurar Permissões

Configure as permissões do diretório da aplicação:

1. Clique com botão direito no diretório da aplicação → **Properties** → **Security**
2. Adicione as seguintes permissões:
   - **IIS_IUSRS**: Read & Execute, List folder contents, Read
   - **IUSR**: Read & Execute, List folder contents, Read
   - **App Pool Identity** (ex: `IIS AppPool\oee-monitor`): Read & Execute, List folder contents, Read

### 7. Configurar Application Pool

1. No IIS Manager, vá em **Application Pools**
2. Selecione o pool da aplicação (ou crie um novo)
3. Configure:
   - **.NET CLR Version**: `No Managed Code`
   - **Managed Pipeline Mode**: `Integrated`
   - **Start Mode**: `AlwaysRunning` (opcional, para melhor performance)

### 8. Testar a aplicação

1. Acesse `http://seu-servidor/monitoramento/oee?ct=M01`
2. Em caso de erro, verifique `logs\stdout.log` (IIS) e `logs\oee.log` (aplicação)

## Troubleshooting

### Erro 500 - Internal Server Error

1. Verifique os logs em `logs\stdout.log` e `logs\oee.log`
2. Confirme que `processPath` aponta para o Python do **venv** (ex: `...\venv\Scripts\python.exe`)
3. Verifique se `FLASK_APP` no `web.config` aponta para o `app.py` correto
4. Confirme que as dependências foram instaladas no venv (`pip install -r requirements.txt`)
5. Verifique as permissões do diretório e da pasta `logs` para o App Pool

### Erro de Conexão com Banco de Dados

1. Verifique se o ODBC Driver 17 está instalado
2. Verifique as credenciais no arquivo `.env`
3. Teste a conexão manualmente usando `pyodbc`

### Erro 404 - Not Found

1. Verifique se o `web.config` está no diretório raiz
2. Verifique se o URL Rewrite Module está instalado
3. Verifique se o HTTP Platform Handler está instalado

### Logs não aparecem

1. Verifique se o diretório `logs` existe e tem permissões de escrita
2. Verifique o caminho do `stdoutLogFile` no `web.config`

## Variáveis de ambiente

- **ENVIRONMENT=prod** – Define ambiente como produção
- **SPIDEV_ENVIRONMENT** – Deve estar comentado ou removido em produção
- **DB_JDT_*, DB_PLEX_*, DB_FTM_*** – Credenciais dos bancos (obrigatórias conforme uso)
- **MES_MAIN_USER**, **MES_MAIN_PASSWORD** – Opcional; Plex MES para detalhes de desvios
- No `web.config`: **FLASK_APP** deve apontar para o `app.py` da aplicação

## Segurança

- **NUNCA** commite o arquivo `.env` no controle de versão
- Use HTTPS em produção
- Configure firewall adequadamente
- Mantenha Python e dependências atualizadas
