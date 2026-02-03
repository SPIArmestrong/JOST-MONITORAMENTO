"""
Aplicação Flask para Monitoramento OEE
Projeto standalone focado apenas na tela de monitoramento OEE
"""

import logging
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from pathlib import Path
import config

# Carrega variáveis de ambiente do arquivo .env
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# Valida configurações ao iniciar (opcional - apenas avisa se algo estiver faltando)
config_errors = config.validate_config()
# Prints removidos - não exibir mais no terminal
# if config_errors:
#     print("Avisos de configuração:")
#     for error in config_errors:
#         print(f"  - {error}")

from data_service import get_oee_data
import pyodbc
import json
import pandas as pd
from config import get_connection_string, get_connection_for_table

app = Flask(__name__)

# Logging: gravar em logs/oee.log (tratativas OEE: procedure vazia, erro de comunicação)
_log_dir = Path(__file__).parent / 'logs'
_log_dir.mkdir(exist_ok=True)
_file_handler = logging.FileHandler(_log_dir / 'oee.log', encoding='utf-8')
_file_handler.setFormatter(logging.Formatter(
    '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))
_root = logging.getLogger()
_root.setLevel(logging.INFO)
_root.addHandler(_file_handler)

def _LIST_UPDATE(lista):
    """
    Processa lista JSON e retorna string formatada.
    Ex: ["A", "B", "C"] -> "A, B e C"
    """
    try:
        if isinstance(lista, str):
            lista = json.loads(lista) if lista.startswith('[') else eval(lista)
        if isinstance(lista, list):
            if len(lista) > 1:
                return ', '.join(lista[:-1]) + ' e ' + lista[-1]
            elif len(lista) == 1:
                return lista[0]
        return str(lista) if lista else ''
    except:
        return str(lista) if lista else ''

def get_available_workcenters():
    """
    Retorna lista de workcenters disponíveis no banco de dados.
    """
    try:
        conn_str = get_connection_string('localhost')
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Buscar workcenters da procedure ou tabelas principais
        query = """
            SELECT DISTINCT Workcenter_Code 
            FROM TEMP_WORKCENTER_STATUS 
            WHERE Workcenter_Code IS NOT NULL
            ORDER BY Workcenter_Code
        """
        
        cursor.execute(query)
        rows = cursor.fetchall()
        workcenters = [row[0] for row in rows]
        
        cursor.close()
        conn.close()
        
        return workcenters
    except Exception as e:
        # Erro ao buscar workcenters disponíveis
        return ['M01', 'M02', 'M03', 'M04']  # Fallback

@app.route('/')
def index():
    """Renderiza a tela inicial com opções de navegação"""
    return render_template('index.html')

@app.route('/monitoramento/oee', methods=['GET'])
def monitoring_oee_get():
    """Renderiza a página de monitoramento OEE"""
    workcenter = request.args.get('ct', 'M01')
    return render_template('monitoring_oee.html', workcenter=workcenter)

@app.route('/monitoramento/oee', methods=['POST'])
def monitoring_oee_post():
    """Retorna dados OEE em JSON (chamado via AJAX)"""
    workcenter = request.args.get('ct', 'M01')

    try:
        data = get_oee_data(workcenter)

        # Falha de comunicação com o banco (já logado no data_service)
        if data and data.get('_error_type') == 'connection':
            return jsonify({
                'error': 'Erro de comunicação com o banco. Tente novamente.'
            }), 503

        # Procedure executou e retornou 0 linhas (realmente sem dados no banco)
        if data is None:
            return jsonify({
                'error': f'Nenhum dado encontrado no banco para o workcenter {workcenter}'
            }), 404

        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/workcenters', methods=['GET'])
def get_workcenters():
    """Retorna lista de workcenters disponíveis no banco"""
    try:
        workcenters = get_available_workcenters()
        return jsonify({
            'workcenters': workcenters,
            'count': len(workcenters)
        })
    except Exception as e:
        # Erro ao buscar workcenters
        return jsonify({'error': str(e)}), 500

@app.route('/desvios/detalhes/fisico', methods=['GET'])
def dev_detail_physical():
    """
    Exibe detalhes do desvio físico.
    Adaptado do projeto raiz: processDeviation.py linha 1085-1113
    """
    deviation_id = request.args.get('id')
    if not deviation_id:
        return jsonify({'error': 'ID do desvio não fornecido'}), 400
    
    try:
        # Obtém conexão correta baseada no ambiente
        db_name = get_connection_for_table('jdt')
        conn_str = get_connection_string(db_name)
        conn = pyodbc.connect(conn_str)
        
        # Query 1: Detalhes do desvio
        # Verifica quais tabelas/views existem antes de fazer JOINs
        cursor = conn.cursor()
        
        # Verifica existência de tabelas/views
        def table_exists(table_name):
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES 
                    WHERE TABLE_NAME = ?
                """, (table_name,))
                return cursor.fetchone()[0] > 0
            except Exception as e:
                # Erro ao verificar tabela
                return False
        
        def view_exists(view_name):
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM INFORMATION_SCHEMA.VIEWS 
                    WHERE TABLE_NAME = ?
                """, (view_name,))
                return cursor.fetchone()[0] > 0
            except Exception as e:
                # Erro ao verificar view
                return False
        
        try:
            # Tenta usar a view primeiro
            if view_exists('JDT_VIEW_REQUEST_DEV_DETAILS'):
                query_details = """
                    SELECT * FROM JDT_VIEW_REQUEST_DEV_DETAILS 
                    WHERE deviationId = ?
                """
                df = pd.read_sql(query_details, conn, params=(deviation_id,))
            else:
                # Se a view não existir, monta query baseada nas tabelas disponíveis
                # View JDT_VIEW_REQUEST_DEV_DETAILS não encontrada, usando query direta
                
                has_user_details = table_exists('JDT_USER_DETAILS')
                has_sector = table_exists('JDT_SECTOR')
                
                # Monta SELECT baseado nas colunas disponíveis
                base_fields = """
                    d.deviationId,
                    d.userId,
                    d.sectorId,
                    d.workCenter,
                    d.prodCode,
                    d.families,
                    d.prodDescription,
                    d.workInstruction,
                    d.initDate,
                    d.finalDate,
                    d.motive,
                    d.status,
                    d.openDate,
                    d.unit,
                    d.traceability,
                    d.documents
                """
                
                # Adiciona campos opcionais (tenta incluir, se não existir será NULL)
                optional_fields = [
                    "d.riskAnalisys",
                    "d.procedures", 
                    "d.impactCharacteristics",
                    "d.imagesMotive",
                    "d.imagesProcedures",
                    "d.notifyCostumer",
                    "d.notifySupplier",
                    "d.special1",
                    "d.special2",
                    "d.ssma"
                ]
                
                # Monta JOINs apenas se as tabelas existirem
                join_clauses = []
                select_extras = []
                
                if has_user_details:
                    join_clauses.append("LEFT JOIN JDT_USER_DETAILS u ON d.userId = u.companyEmail")
                    select_extras.append("u.name")
                else:
                    select_extras.append("NULL AS name")
                    # Tabela JDT_USER_DETAILS não encontrada, usando NULL para name
                
                if has_sector:
                    join_clauses.append("LEFT JOIN JDT_SECTOR s ON d.sectorId = s.sectorId")
                    select_extras.append("s.sector")
                else:
                    select_extras.append("NULL AS sector")
                    # Tabela JDT_SECTOR não encontrada, usando NULL para sector
                
                # Monta query final
                all_fields = base_fields
                if optional_fields:
                    all_fields += ",\n                    " + ",\n                    ".join(optional_fields)
                if select_extras:
                    all_fields += ",\n                    " + ",\n                    ".join(select_extras)
                
                query_details = f"""
                    SELECT 
                        {all_fields}
                    FROM JDT_REQUEST_DEV d
                    {' '.join(join_clauses)}
                    WHERE d.deviationId = ?
                """
                
                # Executando query
                df = pd.read_sql(query_details, conn, params=(deviation_id,))
        except Exception as e:
            # Erro ao buscar detalhes
            import traceback
            traceback.print_exc()
            # Fallback: query mínima apenas com JDT_REQUEST_DEV
            query_details = """
                SELECT * FROM JDT_REQUEST_DEV 
                WHERE deviationId = ?
            """
            df = pd.read_sql(query_details, conn, params=(deviation_id,))
            # Adiciona colunas name e sector como NULL se não existirem
            if 'name' not in df.columns:
                df['name'] = None
            if 'sector' not in df.columns:
                df['sector'] = None
        finally:
            cursor.close()
        
        if df.empty:
            conn.close()
            return jsonify({'error': f'Desvio {deviation_id} não encontrado'}), 404
        
        # Query 2: Plano de ação
        try:
            # Verifica se as tabelas existem
            cursor = conn.cursor()
            has_plan_table = False
            has_user_details = False
            
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES 
                    WHERE TABLE_NAME = 'JDT_REQUEST_DEV_PLAN'
                """)
                has_plan_table = cursor.fetchone()[0] > 0
                
                cursor.execute("""
                    SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES 
                    WHERE TABLE_NAME = 'JDT_USER_DETAILS'
                """)
                has_user_details = cursor.fetchone()[0] > 0
            except Exception as e:
                # Erro ao verificar tabelas para plano
                pass
            finally:
                cursor.close()
            
            if has_plan_table:
                if has_user_details:
                    query_plan = """
                        SELECT T1.text, T2.name, FORMAT(T1.deadline, 'dd/MM/yyyy') AS deadline
                        FROM JDT_REQUEST_DEV_PLAN AS T1
                        JOIN JDT_USER_DETAILS AS T2 ON T1.userId = T2.companyEmail
                        WHERE deviationId = ?
                    """
                else:
                    # Se não tiver JDT_USER_DETAILS, busca apenas o plano sem nome
                    query_plan = """
                        SELECT text, userId AS name, FORMAT(deadline, 'dd/MM/yyyy') AS deadline
                        FROM JDT_REQUEST_DEV_PLAN
                        WHERE deviationId = ?
                    """
                df_plan = pd.read_sql(query_plan, conn, params=(deviation_id,)).astype(str)
            else:
                # Tabela JDT_REQUEST_DEV_PLAN não encontrada
                df_plan = pd.DataFrame()
        except Exception as e:
            # Erro ao buscar plano de ação
            df_plan = pd.DataFrame()  # DataFrame vazio se não houver plano
        
        # Query 3: Aprovadores
        try:
            cursor = conn.cursor()
            has_approvers_view = False
            
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM INFORMATION_SCHEMA.VIEWS 
                    WHERE TABLE_NAME = 'JDT_VIEW_REQUEST_DEV_MANAGE'
                """)
                has_approvers_view = cursor.fetchone()[0] > 0
            except Exception as e:
                # Erro ao verificar view de aprovadores
                pass
            finally:
                cursor.close()
            
            if has_approvers_view:
                query_approvers = """
                    SELECT * FROM JDT_VIEW_REQUEST_DEV_MANAGE 
                    WHERE deviationId = ? 
                    ORDER BY approverSector
                """
                aprovadores = pd.read_sql(query_approvers, conn, params=(deviation_id,))
            else:
                # View JDT_VIEW_REQUEST_DEV_MANAGE não encontrada
                aprovadores = pd.DataFrame()
        except Exception as e:
            # Erro ao buscar aprovadores
            aprovadores = pd.DataFrame()
        
        conn.close()
        
        # Processa campos JSON
        if 'workCenter' in df.columns:
            df['workCenter'] = df['workCenter'].apply(_LIST_UPDATE)
        if 'families' in df.columns:
            df['families'] = df['families'].apply(_LIST_UPDATE)
        if 'prodCode' in df.columns:
            df['prodCode'] = df['prodCode'].apply(_LIST_UPDATE)
        if 'workInstruction' in df.columns:
            df['workInstruction'] = df['workInstruction'].apply(_LIST_UPDATE)
        
        # Converte DataFrames para JSON
        # Se df estiver vazio, cria um dict vazio
        if df.empty:
            df_json = '[]'
        else:
            df_json = df.to_json(orient='records')
        
        if df_plan.empty:
            df_plan_json = '[]'
        else:
            df_plan_json = df_plan.to_json(orient='records')
        
        if aprovadores.empty:
            df_result_json = '[]'
        else:
            df_result_json = aprovadores.to_json(orient='records')
        
        return render_template(
            'dev_detail_physical.html',
            dataframe=df_json,
            df_plan=df_plan_json,
            idReq=deviation_id,
            df_result=df_result_json
        )
        
    except Exception as e:
        # Erro ao buscar detalhes do desvio
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Erro ao buscar detalhes: {str(e)}'}), 500

if __name__ == '__main__':
    # Debug mode: ativo apenas em ambiente SPIDEV (desenvolvimento local)
    import os
    is_spidev = os.getenv('SPIDEV_ENVIRONMENT', '').lower() == 'spidev'
    debug_mode = is_spidev  # Em SPIDEV, debug=True
    
    app.run(debug=debug_mode, host='127.0.0.1', port=5000)
