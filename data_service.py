"""
Serviço de dados para Monitoramento OEE

Este módulo busca dados do banco de dados para a tela de monitoramento OEE.
Todos os dados vêm do banco de dados - não há dados mockados.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Tenta importar dependências de banco
try:
    import pyodbc
    import pandas as pd
    from config import get_connection_string, PROCEDURES, get_connection_for_table
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    # Aviso: pyodbc/pandas não disponíveis. Sistema não funcionará sem banco de dados.


def get_workcenter_key_from_jdt(workcenter_code):
    """
    Busca Workcenter_Key do banco (tabela TEMP_WORKCENTER_STATUS).
    
    Args:
        workcenter_code (str): Código do centro de trabalho (ex: 'M01')
    
    Returns:
        int: Workcenter_Key ou None se não encontrado
    """
    if not DB_AVAILABLE:
        return None
    
    try:
        # TEMP_WORKCENTER_STATUS está no banco PLEX (mesmo banco de PLEX_REGISTER_GOAL)
        db_name = get_connection_for_table('plex')
        conn_str = get_connection_string(db_name)
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        query = """
            SELECT TOP 1 Workcenter_Key
            FROM TEMP_WORKCENTER_STATUS
            WHERE Workcenter_Code = ?
        """
        
        cursor.execute(query, workcenter_code)
        row = cursor.fetchone()
        key = row[0] if row else None
        
        cursor.close()
        conn.close()
        
        return key
    except Exception as e:
        return None


def get_deviations_from_jdt(workcenter, parts):
    """
    Busca desvios de processo do banco (tabelas JDT).
    Seguindo padrão do projeto raiz: monitoring.py linha 658-667
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'M01')
        parts (list): Lista de códigos de peças
    
    Returns:
        list: Lista de dicionários com 'deviationId' e 'status'
    """
    if not DB_AVAILABLE:
        return []
    
    try:
        # Obtém conexão correta baseada no ambiente (dev: localhost, prod: jdt)
        db_name = get_connection_for_table('jdt')
        conn_str = get_connection_string(db_name)
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Criar condição LIKE para cada part
        # No projeto raiz, usa os parts diretamente sem remover -SAP
        # Vamos tentar ambas as formas: com e sem -SAP
        clean_parts = [p for p in parts if p and p != 'n/a' and str(p).lower() != 'n/a']
        parts_without_sap = [p.replace('-SAP', '') for p in clean_parts]
        all_parts_to_search = list(set(clean_parts + parts_without_sap))  # Combina ambas as formas
        
        # Se não houver parts, ainda buscar desvios com "Todos" ou apenas por workcenter
        if all_parts_to_search:
            deviation_condition = ' OR '.join([f"prodCode LIKE '%{v}%'" for v in all_parts_to_search])
            full_condition = f"(({deviation_condition}) OR prodCode = '[\"Todos\"]')"
        else:
            # Se não houver parts, buscar apenas desvios com "Todos" ou sem filtro de prodCode
            full_condition = "(prodCode = '[\"Todos\"]' OR prodCode IS NOT NULL)"  # Mais permissivo quando não há parts
        
        # Query: status é INT no banco (conforme schema: status int NOT NULL)
        # Busca apenas status ativos: 5 (Em andamento) e 6 (Vencido)
        # NOTA: workcenter está em formato JSON array no banco: ["C07-SH8000"] ou ["C07-H8000","C07-NH8000"]
        # Precisamos buscar tanto pelo código base (C07) quanto pelo formato completo (C07-*)
        query = f"""
            SELECT 
                deviationId
                , status
                , workcenter
                , prodCode
                , initDate
                , finalDate
            FROM 
                JDT_REQUEST_DEV 
            WHERE 
                status IN (5, 6) 
                AND (
                    workcenter LIKE ? 
                    OR workcenter LIKE ?
                    OR workcenter LIKE ?
                )
                AND {full_condition}
        """
        
        # Criar múltiplos filtros para workcenter:
        # 1. Código base simples: %C07%
        # 2. Código base com hífen: %C07-%
        # 3. Código base no formato JSON: %"C07%
        workcenter_filter_base = f"%{workcenter}%"
        workcenter_filter_with_dash = f"%{workcenter}-%"
        workcenter_filter_json = f"%\"{workcenter}%"
        cursor.execute(query, workcenter_filter_base, workcenter_filter_with_dash, workcenter_filter_json)
        rows = cursor.fetchall()
        
        # Log detalhado das primeiras linhas retornadas
        if rows:
            pass
        else:
            # Fazer uma query de diagnóstico para ver o que existe no banco
            diagnostic_query = """
                SELECT TOP 5
                    deviationId
                    , status
                    , workcenter
                    , prodCode
                    , initDate
                    , finalDate
                FROM JDT_REQUEST_DEV
                WHERE status IN (5, 6)
                ORDER BY openDate DESC
            """
            cursor.execute(diagnostic_query)
            diagnostic_rows = cursor.fetchall()
            for row in diagnostic_rows:
                pass  # Debug: dados disponíveis em diagnostic_rows se necessário
        
        # Remover duplicatas por deviationId
        seen = set()
        deviations = []
        for row in rows:
            deviation_id = row[0]
            if deviation_id not in seen:
                seen.add(deviation_id)
                # Processar status: campo é INT no banco (status int NOT NULL)
                # pyodbc retorna como int diretamente, mas pode vir como Decimal em alguns casos
                status_raw = row[1]
                status_value = None
                
                if status_raw is not None:
                    try:
                        # Converter para int (pode vir como int, Decimal, ou string numérica do pyodbc)
                        if isinstance(status_raw, (int, float)):
                            status_value = int(status_raw)
                        elif isinstance(status_raw, str):
                            # Se vier como string numérica, converter
                            status_value = int(status_raw)
                        else:
                            # Outros tipos (Decimal, etc.)
                            status_value = int(status_raw)
                    except (ValueError, TypeError) as e:
                        status_value = None
                else:
                    pass  # status_raw is None, status_value já é None
                
                # Log detalhado para debug
                workcenter_from_db = row[2] if len(row) > 2 else 'N/A'
                prodcode_from_db = row[3] if len(row) > 3 else 'N/A'
                init_date = row[4] if len(row) > 4 else None
                final_date = row[5] if len(row) > 5 else None
                
                
                deviations.append({'deviationId': deviation_id, 'status': status_value})
        
        cursor.close()
        conn.close()
        
        return deviations
    except Exception as e:
        return []


def get_medal_from_jdt(workcenter):
    """
    Busca medalha 5S do banco (tabelas JDT).
    Query igual ao projeto raiz: monitoring.py linha 531-545
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'M01')
    
    Returns:
        str: Medalha 5S ('1', '2', '3', ou '4')
    """
    if not DB_AVAILABLE:
        return '4'
    
    try:
        # Obtém conexão correta baseada no ambiente (dev: localhost, prod: jdt)
        db_name = get_connection_for_table('jdt')
        conn_str = get_connection_string(db_name)
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Query igual ao projeto raiz: monitoring.py linha 531-545
        query = """
            SELECT COALESCE(
                (
                    SELECT CASE 
                        WHEN T1.grade < 65 THEN 4
                        WHEN T1.grade < 80 THEN 3
                        WHEN T1.grade < 91 THEN 2
                        ELSE 1
                    END
                    FROM JDT_REGISTER_5S_GRADE T1
                    JOIN JDT_REGISTER_5S_PLACE T2 ON T1.placeId = T2.id
                    WHERE T2.place = ? AND 
                          (SELECT MAX(T3.auditId) FROM JDT_REGISTER_5S_GRADE T3 WHERE T3.placeId = T1.placeId) = T1.auditId
                ), 4
            ) AS grade
        """
        
        cursor.execute(query, workcenter)
        row = cursor.fetchone()
        medal = str(row[0]) if row else '4'
        
        cursor.close()
        conn.close()
        
        return medal
    except Exception as e:
        return '4'


def get_oee_current_metrics(workcenter):
    """
    Busca dados atuais de OEE usando PROC_GET_OEE_CURRENT_METRICS.
    Retorna dados para header e gauges principais.

    Returns:
        tuple: (data, error_type)
            - (dict, None): sucesso
            - (None, 'no_rows'): procedure executou e retornou 0 linhas
            - (None, 'exception'): falha de comunicação/conexão (já logado)
    """
    if not DB_AVAILABLE:
        return None, 'exception'

    try:
        conn_str = get_connection_string('localhost')
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()

        cursor.execute(f"EXEC {PROCEDURES['OEE_CURRENT_METRICS']} @Workcenter = ?", workcenter)
        columns = [column[0] for column in cursor.description]
        row = cursor.fetchone()

        cursor.close()
        conn.close()

        if not row:
            logger.warning(
                "OEE: PROC_GET_OEE_CURRENT_METRICS retornou 0 linhas para workcenter=%s",
                workcenter
            )
            return None, 'no_rows'

        data = dict(zip(columns, row))
        return data, None
    except Exception as e:
        logger.exception(
            "OEE: Erro de comunicação ao buscar métricas para workcenter=%s: %s",
            workcenter, e
        )
        return None, 'exception'


def get_oee_time_series(workcenter):
    """
    Busca produção por hora usando PROC_GET_OEE_TIME_SERIES.
    Retorna dados para o gauge "PRODUÇÃO X HORA".
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'S18', 'M01')
    
    Returns:
        list: Lista de dicionários com 'x' (hora) e 'y' (peças)
    """
    if not DB_AVAILABLE:
        return []
    
    try:
        conn_str = get_connection_string('localhost')
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Executa a nova procedure
        cursor.execute(f"EXEC {PROCEDURES['OEE_TIME_SERIES']} @Workcenter = ?", workcenter)
        
        # Pega colunas e todas as linhas
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        
        # Converte para lista de dicionários e formata para frontend
        pieces_per_hour = []
        for row in rows:
            row_dict = dict(zip(columns, row))
            hora = row_dict.get('Hora', 0)
            producao_total = int(row_dict.get('Producao_Total', 0) or 0)
            hour_str = f"{hora}h"
            pieces_per_hour.append({'x': hour_str, 'y': producao_total})
        
        cursor.close()
        conn.close()
        
        return pieces_per_hour
    except Exception as e:
        return []


def get_top_downtime_by_duration(workcenter):
    """
    Busca top 5 paradas usando PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION.
    A procedure calcula o tempo total (em minutos) de cada motivo de parada
    desde o início do turno atual até agora.
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'S18', 'M01')
    
    Returns:
        list: Lista de dicionários com 'reason' e 'time' (minutos), ou lista vazia se erro
    """
    if not DB_AVAILABLE:
        return []
    
    try:
        conn_str = get_connection_string('localhost')
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Executa a nova procedure
        cursor.execute(f"EXEC {PROCEDURES['OEE_TOP_DOWNTIME']} @Workcenter = ?", workcenter)
        
        # Pega colunas e todas as linhas
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        
        if not rows:
            cursor.close()
            conn.close()
            return []
        
        # Converte para lista de dicionários, mapeando campos
        top_stops = []
        for row in rows:
            row_dict = dict(zip(columns, row))
            # Mapeia Motivo -> reason, Tempo_Total_Minutos -> time
            reason = str(row_dict.get('Motivo', '')) if row_dict.get('Motivo') else None
            time_minutes = int(row_dict.get('Tempo_Total_Minutos', 0)) if row_dict.get('Tempo_Total_Minutos') is not None else 0
            
            if reason:
                top_stops.append({
                    'reason': reason,
                    'time': time_minutes
                })
        
        cursor.close()
        conn.close()
        
        if top_stops:
            pass  # Top stops encontrados
        
        return top_stops
    except Exception as e:
        return []


def get_top_quality_problems(workcenter):
    """
    Busca top 5 problemas de qualidade usando PROC_GET_OEE_TOP_QUALITY_PROBLEMS.
    A procedure calcula a quantidade de ocorrências por Operation (motivo)
    desde o início do turno atual (CurrentShiftBegin).
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'S18', 'M01')
    
    Returns:
        list: Lista de dicionários com 'reason' e 'time' (quantidade), ou lista vazia se erro
    """
    if not DB_AVAILABLE:
        return []
    
    try:
        conn_str = get_connection_string('localhost')
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Executa a nova procedure
        cursor.execute(f"EXEC {PROCEDURES['OEE_TOP_QUALITY']} @Workcenter = ?", workcenter)
        
        # Pega colunas e todas as linhas
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        
        if not rows:
            cursor.close()
            conn.close()
            return []
        
        # Converte para lista de dicionários, mapeando campos
        top_quality_problems = []
        for row in rows:
            row_dict = dict(zip(columns, row))
            # Mapeia reason -> reason, time -> time (já vem no formato correto da procedure)
            reason = str(row_dict.get('reason', '')) if row_dict.get('reason') else None
            time_count = int(row_dict.get('time', 0)) if row_dict.get('time') is not None else 0
            
            if reason:
                top_quality_problems.append({
                    'reason': reason,
                    'time': time_count  # Quantidade de ocorrências
                })
        
        cursor.close()
        conn.close()
        
        return top_quality_problems
    except Exception as e:
        return []


def get_oee_goal_from_jdt(workcenter_key, shift):
    """
    Busca meta de OEE do banco JDT (tabela PLEX_REGISTER_GOAL) baseado no turno.
    
    Args:
        workcenter_key (int): Workcenter_Key (chave numérica do centro de trabalho)
        shift (str): Turno ('1', '2', '3', ou 'Extra')
    
    Returns:
        float: Meta de OEE ou None se não encontrado (para usar fallback)
    """
    if not DB_AVAILABLE or workcenter_key is None:
        return None
    
    try:
        # Meta OEE está no banco JDT (tabela PLEX_REGISTER_GOAL)
        db_name = get_connection_for_table('jdt')
        conn_str = get_connection_string(db_name)
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Mapear turno para campo goal
        goal_field = {
            '1': 'goal1',
            '2': 'goal2',
            '3': 'goal3',
            'Extra': 'goalExtra'
        }.get(str(shift), 'goal1')
        
        
        query = f"""
            SELECT {goal_field}
            FROM PLEX_REGISTER_GOAL
            WHERE workcenter = ?
        """
        
        cursor.execute(query, int(workcenter_key))
        row = cursor.fetchone()
        
        if row and row[0] is not None:
            goal = float(row[0])
            cursor.close()
            conn.close()
            return goal
        else:
            cursor.close()
            conn.close()
            return None
        
    except Exception as e:
        return None


def get_oee_data_from_db(workcenter):
    """
    Busca dados OEE do banco de dados localhost.
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'M01', 'M04')
    
    Returns:
        dict: Dicionário com todos os dados necessários para a tela OEE
        None: Se não conseguir conectar ou não encontrar dados
    """
    
    if not DB_AVAILABLE:
        return None
    
    try:
        # 1. Buscar dados principais da nova procedure PROC_GET_OEE_CURRENT_METRICS
        current_metrics, error_type = get_oee_current_metrics(workcenter)
        if error_type == 'exception':
            # Falha de comunicação com o banco (já logado em get_oee_current_metrics)
            return {'_error_type': 'connection'}
        if not current_metrics:
            # Procedure retornou 0 linhas
            return None

        # 2. Buscar parts usando PROC_GET_OEE_PARTS (parts do turno; fonte Mach_2_OEE_Cavity_Info + Mach_2_OEE_v2)
        parts = []
        try:
            conn_str = get_connection_string('localhost')
            conn_pyodbc = pyodbc.connect(conn_str)
            cursor = conn_pyodbc.cursor()
            
            # Executa PROC_GET_OEE_PARTS para buscar parts do turno (Mach_2_OEE_Cavity_Info + Mach_2_OEE_v2)
            cursor.execute(f"EXEC {PROCEDURES['OEE_PARTS']} @Workcenter = ?", workcenter)
            
            rows_parts = cursor.fetchall()
            parts = [row[0] for row in rows_parts 
                    if row[0] and str(row[0]).lower() != 'n/a' and str(row[0]).strip()]
            
            if parts:
                pass  # Parts encontrados
            
            cursor.close()
            conn_pyodbc.close()
        except Exception as parts_error:
            parts = []
        
        # 3. Mapear campos da nova procedure para formato frontend
        from datetime import datetime
        
        # Header
        workcenter_code = current_metrics.get('Workcenter', workcenter)
        wc_description = current_metrics.get('WcDescription', '')
        operation = current_metrics.get('Operation', '')
        status_reason = current_metrics.get('Status_Reason', '')
        status_begin = current_metrics.get('StatusBegin')  # Para timer incremental
        
        # Formatar workcenter para exibição
        if wc_description:
            workcenter_display = f"{workcenter_code}-{wc_description}"
        else:
            workcenter_display = f"{workcenter_code.upper()}-MONTAGEM"
        
        # Status
        status = 'Parado' if status_reason and status_reason.lower() not in ['produção', 'producao', ''] else 'Produção'
        
        # Turno
        turno_str = str(current_metrics.get('Turno', '1'))
        if '1' in turno_str or turno_str == '1':
            shift = '1'
        elif '2' in turno_str or turno_str == '2':
            shift = '2'
        elif '3' in turno_str or turno_str == '3':
            shift = '3'
        else:
            shift = 'Extra'
        
        # Meta de OEE: SEMPRE buscar da tabela PLEX_REGISTER_GOAL primeiro (igual ao projeto raiz)
        # Valores padrão por turno (usados apenas como fallback se não encontrar na PLEX)
        goals_by_shift = {
            '1': 85.0,
            '2': 82.0,
            '3': 80.0,
            'Extra': 75.0
        }
        default_oee_goal = goals_by_shift.get(shift, 85.0)
        
        # Buscar meta OEE da tabela PLEX_REGISTER_GOAL (sempre tentar primeiro)
        workcenter_key = get_workcenter_key_from_jdt(workcenter)
        if workcenter_key:
            oee_goal_from_plex = get_oee_goal_from_jdt(workcenter_key, shift)
            if oee_goal_from_plex is not None:
                oee_goal_corrected = oee_goal_from_plex
            else:
                oee_goal_corrected = default_oee_goal
        else:
            oee_goal_corrected = default_oee_goal
        
        # 4. Buscar dados complementares
        deviations = []
        medal = '2'
        pieces_per_hour = []
        top_stops = []
        top_quality_problems = []
        
        try:
            # Buscar desvios
            deviations = get_deviations_from_jdt(workcenter, parts if parts else [])
            # Buscar medalha 5S
            medal = get_medal_from_jdt(workcenter)
            
            # Buscar produção por hora usando nova procedure
            pieces_per_hour = get_oee_time_series(workcenter)
            
            # Buscar top 5 paradas usando nova procedure (usa CurrentShiftBegin automaticamente)
            top_stops = get_top_downtime_by_duration(workcenter)
            
            # Buscar top 5 problemas de qualidade usando nova procedure (usa CurrentShiftBegin automaticamente)
            top_quality_problems = get_top_quality_problems(workcenter)
            
        except Exception as jdt_error:
            pass
        
        # 5. Formatar dados para o formato esperado pelo frontend
        data = {
            'workcenter': workcenter_display,
            'status': status,
            'reason': str(status_reason) if status_reason and str(status_reason) != 'nan' else '-',
            'statusBegin': status_begin.isoformat() if status_begin and hasattr(status_begin, 'isoformat') else (status_begin.strftime('%Y-%m-%dT%H:%M:%S') if status_begin and hasattr(status_begin, 'strftime') else None),  # Para timer incremental
            'statusTime': '0 min',  # Será calculado no frontend pelo timer
            'operation': str(operation) if operation else '',
            'performance': str(round(float(current_metrics.get('Performance', 0) or 0), 1)),
            'availability': str(round(float(current_metrics.get('Disponibilidade', 0) or 0), 1)),
            'quality': str(round(float(current_metrics.get('Quality', 0) or 0), 1)),
            'oee': str(round(float(current_metrics.get('OEE', 0) or 0), 1)),
            'oeeGoal': str(round(oee_goal_corrected, 1)),
            'totalParts': str(int(current_metrics.get('Produzido', 0) or 0)),
            'expectedParts': str(int(current_metrics.get('Meta', 0) or 0)),
            'producingAvailability': str(int(current_metrics.get('Disp_Produzindo', 0) or 0)),
            'stoppedAvailability': str(int(current_metrics.get('Parado', 0) or 0)),
            'approvedQuality': str(int(current_metrics.get('Qualidade_Aprovado', 0) or 0)),
            'rejectedQuality': str(int(current_metrics.get('Reprovado', 0) or current_metrics.get('Scrap', 0) or 0)),
            'shiftOee': shift,
            'currentOperators': str(int(current_metrics.get('Operadores_Atual', 0) or 0)),
            'expectedOperators': str(int(current_metrics.get('Operadores_Permitido', 0) or 0)),
            'part': parts if parts else [],
            'medal': medal,
            'piecesProducedPerHour': pieces_per_hour,
            'topStops': top_stops,
            'topQualityProblems': top_quality_problems,
            'deviation': deviations,
            'logDate': datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
            '_debug': {
                'deviations_count': len(deviations),
                'parts_count': len(parts) if parts else 0,
                'parts_list': parts if parts else []
            },
            'workcenterGroup': 'Grupo A',
            '_dataSource': 'database'
        }
        
        return data
            
    except Exception as e:
        return None


def get_oee_data(workcenter):
    """
    Retorna dados OEE para um centro de trabalho.
    - dict com dados: sucesso
    - None: procedure retornou 0 linhas (sem dados no banco)
    - dict com _error_type == 'connection': falha de comunicação com o banco
    """
    db_data = get_oee_data_from_db(workcenter)
    if db_data and db_data.get('_error_type') == 'connection':
        return db_data  # app retornará 503
    if db_data:
        return db_data
    return None

