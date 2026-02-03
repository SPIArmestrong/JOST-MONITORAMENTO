# 📊 TABELAS PLEX - Meta OEE: TEMP_WORKCENTER_STATUS e PLEX_REGISTER_GOAL

## 🎯 Visão Geral

Ambas as tabelas **`TEMP_WORKCENTER_STATUS`** e **`PLEX_REGISTER_GOAL`** pertencem ao **banco de dados PLEX** no projeto raiz.

---

## 🔗 Relação entre as Tabelas

### **Fluxo de Busca da Meta OEE:**

```
1. Workcenter Code (ex: 'S18', 'M01')
    ↓
2. TEMP_WORKCENTER_STATUS (banco PLEX)
   - Busca: Workcenter_Key
   - WHERE Workcenter_Code = 'S18'
   - Retorna: Workcenter_Key (ex: 77735)
    ↓
3. PLEX_REGISTER_GOAL (banco PLEX)
   - Busca: Meta OEE (goal1, goal2, goal3, goalExtra)
   - WHERE workcenter = 77735 (Workcenter_Key)
   - Retorna: Meta OEE para o turno específico
```

---

## 📋 Tabela 1: TEMP_WORKCENTER_STATUS

### **Banco de Dados:**
- **PLEX** (mesmo banco de `PLEX_REGISTER_GOAL`)

### **Propósito:**
- Mapeia o **código do workcenter** (string) para a **chave numérica** (Workcenter_Key)
- Funciona como uma tabela de **conversão/referência**

### **Estrutura (Campos Principais):**
```sql
TEMP_WORKCENTER_STATUS
├── Workcenter_Code (VARCHAR)  -- Código do workcenter (ex: 'S18', 'M01')
└── Workcenter_Key (INT)       -- Chave numérica usada em outras tabelas PLEX
```

### **Exemplo de Dados:**
| Workcenter_Code | Workcenter_Key |
|-----------------|----------------|
| S18             | 77735          |
| M01             | 12345          |
| M04             | 67890          |

### **Uso no Código:**
```python
# data_service.py - função get_workcenter_key_from_jdt()
db_name = get_connection_for_table('plex')  # Banco PLEX
query = """
    SELECT TOP 1 Workcenter_Key
    FROM TEMP_WORKCENTER_STATUS
    WHERE Workcenter_Code = ?
"""
# Retorna: 77735 (para 'S18')
```

---

## 📋 Tabela 2: PLEX_REGISTER_GOAL

### **Banco de Dados:**
- **PLEX** (mesmo banco de `TEMP_WORKCENTER_STATUS`)

### **Propósito:**
- Armazena as **metas de OEE** configuradas para cada workcenter e turno
- Cada workcenter pode ter metas diferentes por turno

### **Estrutura (Campos Principais):**
```sql
PLEX_REGISTER_GOAL
├── workcenter (INT)        -- Workcenter_Key (FK para TEMP_WORKCENTER_STATUS)
├── goal1 (FLOAT)          -- Meta OEE para Turno 1
├── goal2 (FLOAT)          -- Meta OEE para Turno 2
├── goal3 (FLOAT)          -- Meta OEE para Turno 3
└── goalExtra (FLOAT)      -- Meta OEE para Turno Extra
```

### **Exemplo de Dados:**
| workcenter | goal1 | goal2 | goal3 | goalExtra |
|------------|-------|-------|-------|-----------|
| 77735      | 85.0  | 82.0  | 80.0  | 75.0      |
| 12345      | 90.0  | 88.0  | 85.0  | 80.0      |
| 67890      | 88.0  | 85.0  | 82.0  | 78.0      |

### **Uso no Código:**
```python
# data_service.py - função get_oee_goal_from_jdt()
db_name = get_connection_for_table('plex')  # Banco PLEX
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
# Retorna: 85.0 (para workcenter=77735, shift='1')
```

---

## 🔄 Relacionamento

### **Chave Estrangeira (FK):**
- `PLEX_REGISTER_GOAL.workcenter` → `TEMP_WORKCENTER_STATUS.Workcenter_Key`

### **Relacionamento:**
- **1 para 1**: Cada `Workcenter_Key` tem **uma única** meta OEE configurada (mas com valores diferentes por turno)
- **1 para 4**: Cada workcenter tem **4 metas** (uma para cada turno: 1, 2, 3, Extra)

---

## 🗄️ Banco de Dados no Projeto Raiz

### **Ambas as tabelas pertencem ao banco PLEX:**

```python
# No projeto raiz, ambas usam conexão PLEX
# (pode ser via OPENQUERY ou conexão direta)

# TEMP_WORKCENTER_STATUS
SELECT Workcenter_Key 
FROM TEMP_WORKCENTER_STATUS  -- Banco PLEX
WHERE Workcenter_Code = 'S18'

# PLEX_REGISTER_GOAL
SELECT goal1 
FROM PLEX_REGISTER_GOAL  -- Banco PLEX
WHERE workcenter = 77735
```

### **No Projeto Standalone:**

```python
# config.py - get_connection_for_table()
def get_connection_for_table(table_type):
    if table_type == 'plex':
        return 'plex'  # Usa variáveis DB_PLEX_* do .env
    # ...

# data_service.py
db_name = get_connection_for_table('plex')  # Retorna 'plex'
conn_str = get_connection_string('plex')   # Constrói connection string PLEX
```

---

## 📝 Resumo

| Aspecto | TEMP_WORKCENTER_STATUS | PLEX_REGISTER_GOAL |
|---------|------------------------|-------------------|
| **Banco** | PLEX | PLEX |
| **Função** | Conversão: Code → Key | Armazena: Meta OEE |
| **Campo Principal** | `Workcenter_Code` → `Workcenter_Key` | `workcenter` (Key) → `goal1/goal2/goal3/goalExtra` |
| **Tipo de Dado** | Code: VARCHAR, Key: INT | workcenter: INT, goals: FLOAT |
| **Relacionamento** | Tabela de referência | Tabela de configuração |

---

## 🔍 Por que duas tabelas?

1. **TEMP_WORKCENTER_STATUS:**
   - Separação de responsabilidades: mapeamento de códigos
   - Permite que o código do workcenter (string) seja convertido para chave numérica
   - Facilita manutenção e normalização

2. **PLEX_REGISTER_GOAL:**
   - Armazena configurações específicas (metas OEE)
   - Usa chave numérica (mais eficiente) em vez de string
   - Permite diferentes metas por turno

---

## ⚠️ Observações Importantes

1. **Ambas no mesmo banco:**
   - No projeto raiz, ambas as tabelas estão no **banco PLEX**
   - No código atual, ambas usam `get_connection_for_table('plex')`

2. **Ordem de busca:**
   - Primeiro busca `Workcenter_Key` em `TEMP_WORKCENTER_STATUS`
   - Depois usa esse `Workcenter_Key` para buscar meta em `PLEX_REGISTER_GOAL`

3. **Se não encontrar:**
   - Se não encontrar `Workcenter_Key`: usa valor padrão (85.0, 82.0, 80.0, 75.0)
   - Se não encontrar meta na PLEX: usa valor padrão por turno

---

## 📌 Conclusão

**No projeto raiz:**
- ✅ `TEMP_WORKCENTER_STATUS` → **Banco PLEX**
- ✅ `PLEX_REGISTER_GOAL` → **Banco PLEX**

**Ambas pertencem ao mesmo banco de dados PLEX** e trabalham juntas para fornecer a meta OEE configurada para cada workcenter e turno.
