"""
Módulo de Configuração
Lê variáveis de ambiente do arquivo .env e fornece funções para construir connection strings
"""

import os
from dotenv import load_dotenv
from pathlib import Path

# Carrega o arquivo .env do diretório raiz do projeto
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)


def get_connection_string(db_name):
    """
    Constrói uma connection string ODBC para SQL Server baseada no nome do banco.
    
    Args:
        db_name (str): Nome do banco ('jdt', 'plex', 'ftm', 'localhost')
                      - 'localhost': Usa autenticação Windows (Trusted_Connection=True)
                      - Outros: Usam autenticação SQL Server (UID/PWD)
    
    Returns:
        str: Connection string ODBC formatada
    
    Raises:
        ValueError: Se o nome do banco não for reconhecido ou se variáveis obrigatórias estiverem faltando
    """
    db_name = db_name.lower()
    
    # Mapeia nome do banco para prefixo das variáveis de ambiente
    db_prefixes = {
        'jdt': 'DB_JDT',
        'plex': 'DB_PLEX',
        'ftm': 'DB_FTM',
        'localhost': 'DB_LOCALHOST'
    }
    
    if db_name not in db_prefixes:
        raise ValueError(f"Banco de dados '{db_name}' não reconhecido. Use: 'jdt', 'plex', 'ftm' ou 'localhost'")
    
    prefix = db_prefixes[db_name]
    
    # Lê variáveis de ambiente
    driver = os.getenv(f'{prefix}_DRIVER', 'ODBC Driver 17 for SQL Server')
    server = os.getenv(f'{prefix}_SERVER')
    database = os.getenv(f'{prefix}_DATABASE')
    user = os.getenv(f'{prefix}_USER')
    password = os.getenv(f'{prefix}_PASSWORD')
    trust_cert = os.getenv(f'{prefix}_TRUST_CERT', 'yes')
    use_trusted_connection = os.getenv(f'{prefix}_TRUSTED_CONNECTION', 'False').lower() == 'true'
    
    # Valida se variáveis obrigatórias estão definidas
    missing = []
    if not server:
        missing.append(f'{prefix}_SERVER')
    if not database:
        missing.append(f'{prefix}_DATABASE')
    
    # Se não usar Trusted Connection, precisa de USER e PASSWORD
    if not use_trusted_connection:
        if not user:
            missing.append(f'{prefix}_USER')
        if not password:
            missing.append(f'{prefix}_PASSWORD')
    
    if missing:
        raise ValueError(
            f"Variáveis de ambiente obrigatórias não definidas para '{db_name}': {', '.join(missing)}. "
            f"Verifique o arquivo .env"
        )
    
    # Constrói connection string no formato ODBC
    conn_str = f"Driver={{{driver}}};Server={server};Database={database};"
    
    if use_trusted_connection:
        # Autenticação Windows (Trusted Connection)
        # ODBC Driver 17/18 aceita "yes" ou "SSPI"
        conn_str += "Trusted_Connection=yes;"
    else:
        # Autenticação SQL Server (UID/PWD)
        conn_str += f"UID={user};PWD={password};"
    
    conn_str += f"TrustServerCertificate={trust_cert};"
    
    return conn_str


def get_mes_credentials():
    """
    Retorna as credenciais do Plex MES.
    
    Returns:
        dict: Dicionário com 'user' e 'password'
    
    Raises:
        ValueError: Se as credenciais não estiverem definidas
    """
    user = os.getenv('MES_MAIN_USER')
    password = os.getenv('MES_MAIN_PASSWORD')
    
    if not user or not password:
        raise ValueError(
            "Credenciais do Plex MES não definidas. "
            "Defina MES_MAIN_USER e MES_MAIN_PASSWORD no arquivo .env"
        )
    
    return {
        'user': user,
        'password': password
    }


# Validação opcional ao importar o módulo
def validate_config():
    """
    Valida se as configurações mínimas estão definidas.
    Útil para verificar no startup da aplicação.
    """
    errors = []
    
    # Verifica se pelo menos um banco está configurado
    databases = ['jdt', 'plex', 'ftm', 'localhost']
    configured = False
    
    for db in databases:
        try:
            get_connection_string(db)
            configured = True
            break
        except ValueError:
            pass
    
    if not configured:
        errors.append("Nenhum banco de dados configurado. Verifique o arquivo .env")
    
    # Verifica credenciais MES (opcional, mas avisa se não estiver)
    try:
        get_mes_credentials()
    except ValueError:
        errors.append("Credenciais do Plex MES não configuradas (opcional)")
    
    return errors


def get_connection_for_table(table_type):
    """
    Retorna o nome da conexão a ser usada baseado no ambiente e tipo de tabela.
    
    Args:
        table_type (str): Tipo de tabela ('jdt' ou 'plex')
            - 'jdt': Tabelas JDT (JDT_REQUEST_DEV, JDT_REGISTER_5S_*, etc.)
            - 'plex': Tabelas PLEX (PLEX_REGISTER_GOAL, etc.)
    
    Returns:
        str: Nome da conexão ('localhost', 'jdt', 'plex')
    
    Lógica:
        - SPIDEV (SPIDEV_ENVIRONMENT=spidev): Sempre retorna 'localhost' (conexão única, banco único)
        - QAS Cliente (ENVIRONMENT=qas, sem SPIDEV_ENVIRONMENT): Múltiplas conexões ('jdt' para tabelas JDT, 'plex' para tabelas PLEX)
        - PROD Cliente (ENVIRONMENT=prod, sem SPIDEV_ENVIRONMENT): Múltiplas conexões ('jdt' para tabelas JDT, 'plex' para tabelas PLEX)
    """
    spidev_env = os.getenv('SPIDEV_ENVIRONMENT', '').lower()
    
    # Ambiente SPIDEV (desenvolvimento local do usuário): banco único via localhost
    if spidev_env == 'spidev':
        return 'localhost'
    
    # Ambientes do cliente (QAS ou PROD): múltiplas conexões
    if table_type.lower() == 'jdt':
        return 'jdt'
    elif table_type.lower() == 'plex':
        return 'plex'
    else:
        # Fallback para localhost se tipo não reconhecido
        return 'localhost'


def is_spidev_environment():
    """
    Verifica se o ambiente atual é SPIDEV (desenvolvimento local).
    
    Returns:
        bool: True se SPIDEV_ENVIRONMENT=spidev, False caso contrário
    """
    spidev_env = os.getenv('SPIDEV_ENVIRONMENT', '').lower()
    return spidev_env == 'spidev'


# Configuração de Stored Procedures
PROCEDURES = {
    'OEE_CURRENT_METRICS': 'dbo.PROC_GET_OEE_CURRENT_METRICS',  # Procedure para header e gauges
    'OEE_TIME_SERIES': 'dbo.PROC_GET_OEE_TIME_SERIES',  # Procedure para produção por hora
    'OEE_TOP_DOWNTIME': 'dbo.PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION',  # Procedure para TOP 5 paradas
    'OEE_TOP_QUALITY': 'dbo.PROC_GET_OEE_TOP_QUALITY_PROBLEMS',  # Procedure para TOP 5 problemas de qualidade
    'OEE_PARTS': 'dbo.PROC_GET_OEE_PARTS',  # Procedure para buscar parts de Mach_2_Scraped_Containers
}
