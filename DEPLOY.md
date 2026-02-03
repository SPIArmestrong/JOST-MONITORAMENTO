# Guia de Deploy para Produção - IIS

Este guia descreve como fazer o deploy da aplicação OEE Monitor no IIS (Internet Information Services).

## Pré-requisitos

1. **Python 3.x** instalado no servidor
2. **IIS** com os seguintes módulos instalados:
   - HTTP Platform Handler (baixar do [site oficial](https://www.iis.net/downloads/microsoft/httpplatformhandler))
   - URL Rewrite Module
3. **ODBC Driver 17 for SQL Server** instalado no servidor
4. Acesso ao servidor para configurar o IIS

## Estrutura de Arquivos para Deploy

Os seguintes arquivos devem ser copiados para o servidor:

```
oee-monitor-standalone/
├── app.py
├── config.py
├── data_service.py
├── web.config
├── requirements.txt
├── .env (configurar com credenciais de produção)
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

Certifique-se de que o arquivo `.env` está configurado com as credenciais de produção:

- `DB_JDT_*` - Credenciais do banco JDT
- `DB_PLEX_*` - Credenciais do banco PLEX (PROD)
- `DB_FTM_*` - Credenciais do banco FTM
- `ENVIRONMENT=prod` - Definir ambiente como produção
- Remover ou comentar `SPIDEV_ENVIRONMENT=spidev`

### 3. Configurar o web.config

Edite o arquivo `web.config` e ajuste os caminhos conforme sua instalação:

- `processPath`: Caminho completo para o executável Python (ex: `C:\Python39\python.exe`)
- `arguments`: Apenas `app.py` (o caminho será relativo ao diretório da aplicação)
- `stdoutLogFile`: Caminho relativo onde os logs serão salvos (ex: `.\logs\stdout.log`)
- `PYTHONPATH`: Caminho base da aplicação (pode usar variável de ambiente ou caminho absoluto)

**Exemplo:**
```xml
<httpPlatform processPath="C:\Python39\python.exe"
              arguments="app.py"
              stdoutLogFile=".\logs\stdout.log">
  <environmentVariables>
    <environmentVariable name="PYTHONPATH" value="D:\Apps\oee-monitor-standalone"/>
    <environmentVariable name="ENVIRONMENT" value="prod"/>
  </environmentVariables>
</httpPlatform>
```

**IMPORTANTE:** 
- O `processPath` deve apontar para o Python instalado no servidor
- O `arguments` deve ser apenas `app.py` (não incluir caminho completo)
- Ajuste o `PYTHONPATH` para o caminho completo do diretório da aplicação no servidor

### 4. Criar Diretório de Logs

Crie o diretório de logs especificado no `web.config`:

```powershell
mkdir logs
```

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

### 8. Testar a Aplicação

1. Acesse `http://seu-servidor/monitoramento/oee?ct=M01`
2. Verifique os logs em `logs\stdout.log` se houver erros

## Troubleshooting

### Erro 500 - Internal Server Error

1. Verifique os logs em `logs\stdout.log`
2. Verifique se o Python está no PATH do sistema
3. Verifique se todas as dependências foram instaladas
4. Verifique as permissões do diretório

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

## Variáveis de Ambiente Importantes

- `ENVIRONMENT=prod` - Define ambiente como produção
- `SPIDEV_ENVIRONMENT` - Deve estar comentado ou removido em produção
- Todas as variáveis `DB_*` devem estar configuradas corretamente

## Segurança

- **NUNCA** commite o arquivo `.env` no controle de versão
- Use HTTPS em produção
- Configure firewall adequadamente
- Mantenha Python e dependências atualizadas
