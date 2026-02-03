# Queries SQL que Constroem o Dashboard OEE

## 📊 Visão Geral

O dashboard OEE é construído através de **stored procedures** no banco (métricas, parts, produção por hora, top paradas, top qualidade) e de **queries complementares** em JDT/PLEX (desvios, medalha 5S, meta OEE).

---

## 1. 🎯 PROCEDURE PRINCIPAL: `PROC_GET_OEE_CURRENT_METRICS`

Retorna os dados atuais de OEE para header e gauges (Performance, Disponibilidade, Qualidade, OEE, Produzido, turno, operadores, etc.).

### Execução:
```sql
EXEC dbo.PROC_GET_OEE_CURRENT_METRICS @Workcenter = 'M01'
```

### O que retorna:
Um **único result set** (1 linha) com colunas como:
- `Workcenter`, `WcDescription`, `Operation`, `Status_Reason`, `StatusBegin`
- `Performance`, `Disponibilidade`, `Quality`, `OEE`
- `Produzido`, `Meta`, `Disp_Produzindo`, `Parado`, `Qualidade_Aprovado`
- `Turno`, `Operadores_Atual`, `Operadores_Permitido`
- entre outras definidas na procedure

### Código Python:
```python
cursor.execute(f"EXEC {PROCEDURES['OEE_CURRENT_METRICS']} @Workcenter = ?", workcenter)
columns = [column[0] for column in cursor.description]
row = cursor.fetchone()
current_metrics = dict(zip(columns, row))
```

### Query de diagnóstico (SSMS):
```sql
EXEC dbo.PROC_GET_OEE_CURRENT_METRICS @Workcenter = 'M01';
```

---

## 2. 📦 PROCEDURE: `PROC_GET_OEE_PARTS`

Retorna a lista de materiais/peças produzidos no turno atual para o workcenter. Fonte no banco: **Mach_2_OEE_Cavity_Info** + **Mach_2_OEE_v2** (último registro do turno; parts não nulos e não 'n/a').

### Execução:
```sql
EXEC dbo.PROC_GET_OEE_PARTS @Workcenter = 'M01'
```

### O que retorna:
Um result set com uma coluna (código do part). Valores `NULL`, vazios e `'N/A'` são filtrados na procedure ou no Python.

### Código Python:
```python
cursor.execute(f"EXEC {PROCEDURES['OEE_PARTS']} @Workcenter = ?", workcenter)
rows_parts = cursor.fetchall()
parts = [row[0] for row in rows_parts 
        if row[0] and str(row[0]).lower() != 'n/a' and str(row[0]).strip()]
```

---

## 3. 📈 PROCEDURE: Produção por Hora (`PROC_GET_OEE_TIME_SERIES`)

Busca produção agrupada por hora para o gráfico "PEÇAS PRODUZIDAS / HORA". Janela de tempo: desde o **CurrentShiftBegin** do turno atual (Mach_2_OEE_Real_Time). Fonte: **Mach_2_OEE_v2** (`production_difference` por hora).

### Execução:
```sql
EXEC dbo.PROC_GET_OEE_TIME_SERIES @Workcenter = 'M01'
```

### O que retorna:
- `Hora`: número da hora (ex: 10, 11, 12)
- `Producao_Total`: soma de `production_difference` para essa hora no turno

### Código Python:
```python
pieces_per_hour = get_oee_time_series(workcenter)
# Resultado: [{'x': '10h', 'y': 9}, {'x': '11h', 'y': 17}, ...]
```

---

## 4. 🛑 PROCEDURE: Top 5 Paradas (`PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION`)

Busca as 5 paradas com maior tempo total (em **minutos**) para o gráfico "TOP 5 PARADAS". Fonte: **Mach_2_Current_Status** (CanRunProduction = 0). A procedure usa o início do turno (CurrentShiftBegin) e calcula a duração de cada período com `DATEDIFF` e `LEAD(StatusBegin)`.

### Execução:
```sql
EXEC dbo.PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION @Workcenter = 'M01'
```

### O que retorna:
- `Motivo`: WcReason (motivo da parada)
- `Tempo_Total_Minutos`: soma dos minutos daquele motivo no turno

### Código Python:
```python
top_stops = get_top_downtime_by_duration(workcenter)
# Resultado: [{'reason': 'Manutenção', 'time': 30}, ...]
```

---

## 5. ⚠️ PROCEDURE: Top 5 Problemas de Qualidade (`PROC_GET_OEE_TOP_QUALITY_PROBLEMS`)

Busca os 5 problemas de qualidade com maior quantidade de ocorrências no turno atual. Usa **CurrentShiftBegin** para a janela do turno.

### Execução:
```sql
EXEC dbo.PROC_GET_OEE_TOP_QUALITY_PROBLEMS @Workcenter = 'M01'
```

### O que retorna:
Colunas como motivo/operação e quantidade (ou tempo), conforme definido na procedure.

### Código Python:
```python
top_quality_problems = get_top_quality_problems(workcenter)
```

---

## 6. ⚠️ QUERY COMPLEMENTAR: Desvios (JDT)

Busca desvios ativos (status 5 ou 6) relacionados ao workcenter e às peças produzidas.

### Query para SQL Server Management Studio:
```sql
DECLARE @workcenter VARCHAR(50) = '%M01%';  -- Altere para o workcenter desejado
DECLARE @prodCode1 VARCHAR(100) = 'PART001';  -- Altere para os códigos de peças desejados
DECLARE @prodCode2 VARCHAR(100) = 'PART002';

SELECT 
    deviationId
    , status
FROM JDT_REQUEST_DEV 
WHERE 
    status IN (5, 6) 
    AND workcenter LIKE @workcenter
    AND (
        (prodCode LIKE '%' + @prodCode1 + '%' OR prodCode LIKE '%' + @prodCode2 + '%')
        OR prodCode = '["Todos"]'
    )
```

### Query para Python/pyodbc (usa `?` como placeholder):
```sql
SELECT 
    deviationId
    , status
FROM JDT_REQUEST_DEV 
WHERE 
    status IN (5, 6) 
    AND workcenter LIKE ?  -- '%M01%' ou '%M01-MONTAGEM%'
    AND (
        -- Filtro por códigos de peças (prodCode LIKE '%CODIGO%')
        (prodCode LIKE '%PART001%' OR prodCode LIKE '%PART002%' OR ...)
        OR prodCode = '["Todos"]'
    )
```

### Processamento:
- O Python constrói condições `LIKE` para cada peça da lista de `parts`
- Remove duplicatas por `deviationId`
- Resultado: `[{'deviationId': '2024-0032-0', 'status': 5}, ...]`

### Código Python:
```python
deviations = get_deviations_from_jdt(workcenter, parts)
```

---

## 7. 🏅 QUERY COMPLEMENTAR: Medalha 5S (JDT)

Busca a nota/medalha 5S mais recente do workcenter.

### Query para SQL Server Management Studio:
```sql
DECLARE @workcenter VARCHAR(10) = 'M01';  -- Altere para o workcenter desejado

SELECT TOP 1
    g.grade
FROM JDT_REGISTER_5S_GRADE g
INNER JOIN JDT_REGISTER_5S_PLACE p ON g.placeId = p.id
WHERE 
    p.place = @workcenter
ORDER BY g.registerDate DESC
```

### Query para Python/pyodbc (usa `?` como placeholder):
```sql
SELECT TOP 1
    g.grade
FROM JDT_REGISTER_5S_GRADE g
INNER JOIN JDT_REGISTER_5S_PLACE p ON g.placeId = p.id
WHERE 
    p.place = ?  -- workcenter (ex: 'M01')
ORDER BY g.registerDate DESC
```

### Processamento:
- Busca a nota mais recente (última auditoria 5S)
- Converte nota para medalha: `>= 80` = '1' (Ouro), `>= 60` = '2' (Prata), `< 60` = '3' (Bronze)
- Resultado: `'1'`, `'2'` ou `'3'`

### Código Python:
```python
medal = get_medal_from_jdt(workcenter)
```

---

## 8. 🎯 QUERY COMPLEMENTAR: Meta OEE (PLEX)

Busca a meta de OEE configurada para o workcenter e turno.

### Query para SQL Server Management Studio:

**Passo 1: Buscar Workcenter_Key**
```sql
DECLARE @workcenter_code VARCHAR(10) = 'M01';  -- Altere para o workcenter desejado

SELECT Workcenter_Key 
FROM TEMP_WORKCENTER_STATUS 
WHERE Workcenter_Code = @workcenter_code
```

**Passo 2: Buscar Meta OEE**
```sql
DECLARE @workcenter_key INT = 77735;  -- Use o resultado do Passo 1
DECLARE @shift VARCHAR(10) = '1';  -- '1', '2', '3' ou 'Extra'

SELECT 
    CASE 
        WHEN @shift = '1' THEN goal1      -- Primeiro turno
        WHEN @shift = '2' THEN goal2      -- Segundo turno
        WHEN @shift = '3' THEN goal3      -- Terceiro turno
        ELSE goalExtra                    -- Turno extra
    END AS goal
FROM PLEX_REGISTER_GOAL
WHERE workcenter = @workcenter_key
```

### Query para Python/pyodbc (usa `?` como placeholder):
```sql
SELECT 
    CASE 
        WHEN ? = '1' THEN goal1      -- Primeiro turno
        WHEN ? = '2' THEN goal2      -- Segundo turno
        WHEN ? = '3' THEN goal3      -- Terceiro turno
        ELSE goalExtra               -- Turno extra
    END AS goal
FROM PLEX_REGISTER_GOAL
WHERE workcenter = ?  -- Workcenter_Key (não código)
```

### Processamento:
- Primeiro busca `Workcenter_Key` na tabela `TEMP_WORKCENTER_STATUS`:
  ```sql
  SELECT Workcenter_Key 
  FROM TEMP_WORKCENTER_STATUS 
  WHERE Workcenter_Code = ?
  ```
- Depois busca a meta usando o `Workcenter_Key` e o turno
- Resultado: Meta de OEE (ex: 85.0)

### Código Python:
```python
workcenter_key = get_workcenter_key_from_jdt(workcenter)
oee_goal = get_oee_goal_from_jdt(workcenter_key, shift)
```

---

## 📋 Resumo: Ordem de Execução

1. **`PROC_GET_OEE_CURRENT_METRICS`** → Métricas atuais (header, gauges, Produzido, turno, operadores)
2. **`PROC_GET_OEE_PARTS`** → Lista de materiais do turno
3. **`get_workcenter_key_from_jdt`** → Workcenter_Key para meta OEE (PLEX)
4. **`get_deviations_from_jdt`** → Desvios ativos (JDT)
5. **`get_medal_from_jdt`** → Medalha 5S (JDT)
6. **`get_oee_goal_from_jdt`** → Meta OEE (PLEX; usa Workcenter_Key do passo 3)
7. **`get_oee_time_series`** → Produção por hora (PROC_GET_OEE_TIME_SERIES)
8. **`get_top_downtime_by_duration`** → Top 5 paradas (PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION)
9. **`get_top_quality_problems`** → Top 5 problemas de qualidade (PROC_GET_OEE_TOP_QUALITY_PROBLEMS)

---

## 🔗 Conexões de Banco

- **PROC_GET_OEE_CURRENT_METRICS, PROC_GET_OEE_PARTS, PROC_GET_OEE_TIME_SERIES, PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION, PROC_GET_OEE_TOP_QUALITY_PROBLEMS**: Banco `localhost` (JOST_INTEGRATION_PRD)
- **`get_deviations_from_jdt`**: Banco `jdt` ou `localhost` (depende do ambiente)
- **`get_medal_from_jdt`**: Banco `jdt` ou `localhost` (depende do ambiente)
- **`get_workcenter_key_from_jdt`**: Banco `plex` ou `localhost` (depende do ambiente)
- **`get_oee_goal_from_jdt`**: Banco `plex` ou `localhost` (depende do ambiente)

**Nota:** No ambiente SPIDEV (`SPIDEV_ENVIRONMENT=spidev`), todas as conexões usam `localhost`. Em QAS/PROD, usam conexões separadas (`jdt`, `plex`, `localhost`).

---

## 📝 Exemplo Resumido de Execução

```python
# 1. Métricas atuais
EXEC dbo.PROC_GET_OEE_CURRENT_METRICS @Workcenter = 'M01'

# 2. Parts do turno
EXEC dbo.PROC_GET_OEE_PARTS @Workcenter = 'M01'

# 3. Workcenter_Key (PLEX)
SELECT Workcenter_Key FROM TEMP_WORKCENTER_STATUS WHERE Workcenter_Code = 'M01'

# 4. Desvios (JDT)
SELECT deviationId, status FROM JDT_REQUEST_DEV WHERE status IN (5, 6) AND ...

# 5. Medalha 5S (JDT)
SELECT TOP 1 g.grade FROM JDT_REGISTER_5S_GRADE g JOIN JDT_REGISTER_5S_PLACE p ...

# 6. Meta OEE (PLEX)
SELECT goal1 FROM PLEX_REGISTER_GOAL WHERE workcenter = 77735

# 7. Produção por hora
EXEC dbo.PROC_GET_OEE_TIME_SERIES @Workcenter = 'M01'

# 8. Top 5 paradas
EXEC dbo.PROC_GET_OEE_TOP_DOWNTIME_BY_DURATION @Workcenter = 'M01'

# 9. Top 5 problemas de qualidade
EXEC dbo.PROC_GET_OEE_TOP_QUALITY_PROBLEMS @Workcenter = 'M01'
```

---

## 📚 Arquivos Relacionados

- **`data_service.py`**: Funções de busca de dados (get_oee_data_from_db, get_oee_current_metrics, get_oee_time_series, etc.)
- **`config.py`**: Connection strings e nomes das procedures (`PROCEDURES`)
