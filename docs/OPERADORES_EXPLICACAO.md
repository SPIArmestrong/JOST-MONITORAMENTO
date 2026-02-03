# 👥 OPERADORES - Funcionamento e Relação com Workcenter

## 🎯 Visão Geral

A seção **OPERADORES** no dashboard OEE exibe:
- **Operadores Atuais (ATUAL)**: Quantidade de operadores logados no workcenter no momento
- **Operadores Permitidos (PERMITIDO)**: Quantidade esperada/necessária de operadores para o workcenter

O sistema compara esses valores e exibe em **vermelho** se houver diferença, ou **branco** se estiverem iguais.

---

## 🔄 Fluxo de Funcionamento

### 1. **Busca dos Dados de Operadores**

**Localização no código:** `data_service.py` - função `get_oee_data_from_db(workcenter)`

Os dados de operadores vêm da **procedure `PROC_GET_OEE_CURRENT_METRICS`**, que retorna:
- `Operadores_Atual`: Quantidade atual de operadores logados
- `Operadores_Permitido`: Quantidade permitida/esperada de operadores

```python
# Em get_oee_data_from_db: busca dados da procedure
current_metrics = get_oee_current_metrics(workcenter)

# Em get_oee_data_from_db: extrai valores de operadores
'currentOperators': str(int(current_metrics.get('Operadores_Atual', 0) or 0)),
'expectedOperators': str(int(current_metrics.get('Operadores_Permitido', 0) or 0)),
```

### 2. **Procedure PROC_GET_OEE_CURRENT_METRICS**

A procedure `PROC_GET_OEE_CURRENT_METRICS` é executada com o parâmetro `@Workcenter` e retorna os campos:
- `Operadores_Atual`: Campo que contém a quantidade atual de operadores
- `Operadores_Permitido`: Campo que contém a quantidade permitida/esperada

**Nota:** A procedure busca esses dados das tabelas `Mach_2_OEE_Real_Time` e outras fontes relacionadas.

---

## 📊 Fontes de Dados (Histórico/Alternativas)

### **Operadores Atuais (ATUAL)**

#### **Fonte Principal (Atual):**
- **Procedure:** `PROC_GET_OEE_CURRENT_METRICS`
- **Campo retornado:** `Operadores_Atual`
- **Fonte original (não usada atualmente):** Tabela `Mach_2_Logged_Operators` (banco PLEX)

#### **Tabela Mach_2_Logged_Operators (Referência):**
- **Estrutura:**
  - `wc`: Código do workcenter (ex: 'S18')
  - `operators`: String com lista de operadores separados por `|` (ex: "OP1|OP2|OP3|")
  
- **Cálculo (função `get_logged_operators` - não usada atualmente):**
  ```python
  # Busca: SELECT operators FROM Mach_2_Logged_Operators WHERE wc = ?
  # Exemplo retornado: "OP1|OP2|OP3|"
  # Cálculo: len(operators.split("|")) - 1 = 3 operadores
  ```

### **Operadores Permitidos (PERMITIDO)**

#### **Fonte Principal (Atual):**
- **Procedure:** `PROC_GET_OEE_CURRENT_METRICS`
- **Campo retornado:** `Operadores_Permitido`
- **Fonte original (não usada atualmente):** Campo `Crew_Size` de `Part_v_Approved_Workcenter` ou `Mach_2_OEE_v2`

#### **Crew_Size (Referência):**
- **Estrutura:**
  - `Crew_Size`: Quantidade esperada de operadores para um workcenter/part específico
  - Pode vir de `Part_v_Approved_Workcenter` (relaciona workcenter + part) ou `Mach_2_OEE_v2`
  
- **Cálculo (função `get_expected_operators_from_crew_size` - não usada atualmente):**
  ```python
  # Busca TOP 4 registros mais recentes de Mach_2_OEE_v2 + Mach_2_OEE_Cavity_Info
  # JOIN com Part_v_Approved_Workcenter para pegar Crew_Size
  # Retorna: max(Crew_Size) dos últimos 4 registros
  # Fallback: 2 operadores se não encontrar
  ```

---

## 🎨 Exibição no Dashboard

**Localização no código:** `templates/monitoring_oee.html` (linhas 359-360, 594-600)

### **HTML:**
```html
<div class="chart-title" style="margin-bottom: 0;">OPERADORES</div>
<div id="operators" style="font-weight: bold; text-align: center; display: flex; align-items: center; justify-content: center;margin-top: 0;"></div>
```

### **JavaScript:**
```javascript
const operatorsElement = document.getElementById('operators');
operatorsElement.innerHTML = `
    <span class="operator-value current-op">${data.currentOperators || '0'}</span>
    <span class="operator-separator">de</span>
    <span class="operator-value expected-op">${data.expectedOperators || '0'}</span>
`;
operatorsElement.style.color = (data.currentOperators == data.expectedOperators) ? '#ffffff' : '#DC4B3C';
```

### **Formato de Exibição:**
- **Exemplo:** `3 de 3` (3 operadores atuais de 3 permitidos)
- **Cor:**
  - **Branco (#ffffff)**: Se `currentOperators == expectedOperators` (quantidade correta)
  - **Vermelho (#DC4B3C)**: Se `currentOperators != expectedOperators` (quantidade incorreta)

---

## 📝 Fluxo Completo

```
Workcenter 'S18'
    ↓
Executa PROC_GET_OEE_CURRENT_METRICS(@Workcenter = 'S18')
    ↓
Retorna:
  - Operadores_Atual: 3
  - Operadores_Permitido: 3
    ↓
Mapeia para frontend:
  - currentOperators: "3"
  - expectedOperators: "3"
    ↓
Exibe no dashboard:
  - Texto: "3 de 3"
  - Cor: Branco (porque 3 == 3)
```

---

## 🔍 Exemplos Práticos

### **Cenário 1: Quantidade Correta**

**Dados:**
- `Operadores_Atual`: 3
- `Operadores_Permitido`: 3

**Exibição:**
- Texto: `3 de 3`
- Cor: **Branco** ✅

### **Cenário 2: Quantidade Insuficiente**

**Dados:**
- `Operadores_Atual`: 2
- `Operadores_Permitido`: 3

**Exibição:**
- Texto: `2 de 3`
- Cor: **Vermelho** ⚠️ (faltam operadores)

### **Cenário 3: Quantidade Excessiva**

**Dados:**
- `Operadores_Atual`: 4
- `Operadores_Permitido`: 3

**Exibição:**
- Texto: `4 de 3`
- Cor: **Vermelho** ⚠️ (excesso de operadores)

### **Cenário 4: Sem Operadores**

**Dados:**
- `Operadores_Atual`: 0
- `Operadores_Permitido`: 3

**Exibição:**
- Texto: `0 de 3`
- Cor: **Vermelho** ⚠️ (nenhum operador logado)

---

## 🔧 Integração no Fluxo Principal

**Localização:** `data_service.py` - função `get_oee_data_from_db(workcenter)`

```python
# 1. Buscar dados da procedure
current_metrics = get_oee_current_metrics(workcenter)

# 2. Extrair valores de operadores
'currentOperators': str(int(current_metrics.get('Operadores_Atual', 0) or 0)),
'expectedOperators': str(int(current_metrics.get('Operadores_Permitido', 0) or 0)),

# 3. Retornar para frontend
return {
    # ... outros dados ...
    'currentOperators': '3',
    'expectedOperators': '3',
}
```

---

## ⚠️ Observações Importantes

1. **Fonte de Dados Atual:**
   - Os valores vêm diretamente da procedure `PROC_GET_OEE_CURRENT_METRICS`
   - As funções `get_logged_operators()` e `get_expected_operators_from_crew_size()` existem no código mas **não são usadas atualmente**

2. **Valores Padrão:**
   - Se `Operadores_Atual` não existir ou for NULL, usa `0`
   - Se `Operadores_Permitido` não existir ou for NULL, usa `0`

3. **Comparação:**
   - A comparação é feita como **string** no JavaScript: `data.currentOperators == data.expectedOperators`
   - Isso funciona porque ambos são convertidos para string no Python antes de enviar

4. **Procedure Responsável:**
   - A procedure `PROC_GET_OEE_CURRENT_METRICS` é responsável por calcular/buscar:
     - `Operadores_Atual`: Provavelmente de `Mach_2_OEE_Real_Time.OperatorsLogged` ou similar
     - `Operadores_Permitido`: Provavelmente de `Mach_2_OEE_Real_Time.OperatorsNeeded` ou similar

---

## 🔍 Para Verificar/Testar

### Query para verificar dados de operadores na procedure:

```sql
-- Executar a procedure para ver os valores retornados
EXEC PROC_GET_OEE_CURRENT_METRICS @Workcenter = 'S18';

-- Verificar campos Operadores_Atual e Operadores_Permitido
-- (A estrutura exata depende da definição da procedure)
```

### Query alternativa (se a procedure não retornar esses campos):

```sql
-- Verificar operadores logados (fonte alternativa)
SELECT operators 
FROM Mach_2_Logged_Operators 
WHERE wc = 'S18';

-- Verificar Crew_Size (fonte alternativa)
SELECT TOP 4 
    COALESCE(T3.Crew_Size, 0) AS Crew_Size
FROM Mach_2_OEE_v2 T1 
    JOIN Mach_2_OEE_Cavity_Info T2 ON T1.id = T2.id_Mach_2_OEE_v2
    LEFT JOIN Part_v_Approved_Workcenter T3 ON 
        T1.workcenter = T3.Workcenter_Code AND
        T2.part = T3.Part_No
WHERE T1.workcenter = 'S18'
ORDER BY T1.record_time DESC;
```

---

## 📌 Resumo

1. **Input:** Código do workcenter (ex: 'S18')
2. **Processo:** 
   - Executa `PROC_GET_OEE_CURRENT_METRICS(@Workcenter)`
   - Extrai `Operadores_Atual` e `Operadores_Permitido`
3. **Output:** 
   - `currentOperators`: Quantidade atual (string)
   - `expectedOperators`: Quantidade permitida (string)
4. **Exibição:** 
   - Formato: `"X de Y"` (ex: "3 de 3")
   - Cor: Branco se igual, Vermelho se diferente

---

## 📌 Conclusão

A seção OPERADORES funciona como um **indicador visual** que:
- **Mostra** a quantidade atual de operadores logados no workcenter
- **Compara** com a quantidade permitida/esperada
- **Alerta** visualmente (vermelho) quando há diferença
- **Fonte de dados:** Procedure `PROC_GET_OEE_CURRENT_METRICS` que busca de `Mach_2_OEE_Real_Time` ou tabelas relacionadas

O sistema ajuda a identificar rapidamente se o workcenter está operando com a quantidade correta de operadores.
