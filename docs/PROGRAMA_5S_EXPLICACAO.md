# 📋 PROGRAMA 5S - Funcionamento e Relação com Workcenter

## 🎯 Visão Geral

O Programa 5S exibe uma **medalha** no dashboard OEE que representa a **nota de auditoria 5S** mais recente de um workcenter. A medalha varia de acordo com a nota obtida na última auditoria.

---

## 🔄 Fluxo de Funcionamento

### 1. **Busca da Medalha 5S**

**Localização no código:** `data_service.py` - função `get_medal_from_jdt(workcenter)`

```python
def get_medal_from_jdt(workcenter):
    """
    Busca medalha 5S do banco (tabelas JDT).
    
    Args:
        workcenter (str): Código do centro de trabalho (ex: 'S18', 'M01')
    
    Returns:
        str: Medalha 5S ('1', '2', '3', ou '4')
    """
```

### 2. **Query SQL Executada**

A função executa a seguinte query no banco de dados:

```sql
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
        WHERE T2.place = ?  -- workcenter (ex: 'S18')
              AND (SELECT MAX(T3.auditId) FROM JDT_REGISTER_5S_GRADE T3 
                   WHERE T3.placeId = T1.placeId) = T1.auditId
    ), 4
) AS grade
```

### 3. **Tabelas Utilizadas**

#### **JDT_REGISTER_5S_PLACE**
- **Propósito:** Armazena os locais (workcenters) que podem ser auditados
- **Campo principal:** `place` (código do workcenter, ex: 'S18', 'M01')
- **Relacionamento:** Um workcenter pode ter múltiplas auditorias

#### **JDT_REGISTER_5S_GRADE**
- **Propósito:** Armazena as notas (grades) das auditorias 5S
- **Campos principais:**
  - `placeId`: FK para `JDT_REGISTER_5S_PLACE.id`
  - `auditId`: ID da auditoria (usa o maior para pegar a mais recente)
  - `grade`: Nota da auditoria (valor numérico, ex: 72.5, 85.0, 95.0)
  - `registerDate`: Data do registro da auditoria

---

## 🏆 Sistema de Medalhas

A **nota (grade)** determina qual medalha será exibida:

| Nota (grade) | Medalha | Descrição | Imagem |
|-------------|---------|-----------|--------|
| **≥ 91** | **1** | **OURO** | `medal1.png` |
| **80 ≤ grade < 91** | **2** | **PRATA** | `medal2.png` |
| **65 ≤ grade < 80** | **3** | **BRONZE** | `medal3.png` |
| **< 65** ou **sem registro** | **4** | **LOCAL AUDITADO** | `medal4.png` |

### Lógica de Conversão (no código):

```python
CASE 
    WHEN grade < 65 THEN 4      # LOCAL AUDITADO
    WHEN grade < 80 THEN 3       # BRONZE
    WHEN grade < 91 THEN 2      # PRATA
    ELSE 1                       # OURO
END
```

---

## 🔍 Como Funciona a Busca

### 1. **Relacionamento Workcenter → Place**

A busca usa o **código do workcenter** (ex: 'S18') para encontrar o registro correspondente na tabela `JDT_REGISTER_5S_PLACE`:

```sql
WHERE T2.place = 'S18'  -- workcenter passado como parâmetro
```

### 2. **Busca da Auditoria Mais Recente**

A query busca a **auditoria mais recente** para aquele workcenter:

```sql
(SELECT MAX(T3.auditId) FROM JDT_REGISTER_5S_GRADE T3 
 WHERE T3.placeId = T1.placeId) = T1.auditId
```

Isso garante que sempre será exibida a **última nota registrada** para o workcenter.

### 3. **Valor Padrão (Fallback)**

Se não houver registro de auditoria para o workcenter, a função retorna **'4'** (LOCAL AUDITADO):

```sql
COALESCE(..., 4)  -- Retorna 4 se não encontrar registro
```

---

## 📊 Exemplo Prático

### Cenário 1: Workcenter com Auditoria Recente

**Dados no banco:**
- `JDT_REGISTER_5S_PLACE`: `place = 'S18'`, `id = 10`
- `JDT_REGISTER_5S_GRADE`: `placeId = 10`, `auditId = 5`, `grade = 85.5`

**Resultado:**
- Nota: **85.5**
- Medalha: **'2'** (PRATA) - porque 80 ≤ 85.5 < 91
- Exibição: `medal2.png` + texto "PRATA"

### Cenário 2: Workcenter sem Auditoria

**Dados no banco:**
- `JDT_REGISTER_5S_PLACE`: Não existe registro para 'S18'
- `JDT_REGISTER_5S_GRADE`: Nenhum registro relacionado

**Resultado:**
- Nota: **NULL** (não encontrado)
- Medalha: **'4'** (LOCAL AUDITADO) - valor padrão
- Exibição: `medal4.png` + texto "LOCAL AUDITADO"

### Cenário 3: Múltiplas Auditorias

**Dados no banco:**
- `JDT_REGISTER_5S_PLACE`: `place = 'M01'`, `id = 5`
- `JDT_REGISTER_5S_GRADE`: 
  - `placeId = 5`, `auditId = 3`, `grade = 75.0` (auditoria antiga)
  - `placeId = 5`, `auditId = 7`, `grade = 92.5` (auditoria recente)

**Resultado:**
- Nota: **92.5** (usa a auditoria com `auditId = 7`, a mais recente)
- Medalha: **'1'** (OURO) - porque 92.5 ≥ 91
- Exibição: `medal1.png` + texto "OURO"

---

## 🎨 Exibição no Dashboard

**Localização no código:** `templates/monitoring_oee.html` (linhas 807-815)

```javascript
const grades = {
    '1': 'OURO',
    '2': 'PRATA',
    '3': 'BRONZE',
    '4': 'LOCAL AUDITADO'
}

document.getElementById('image-div-img').src = `/static/images/medal${data.medal}.png`
document.getElementById('image-div-text').innerHTML = `PROGRAMA 5S<br><span style="font-size: 0.7em">${grades[data.medal]}</span>`
```

O dashboard exibe:
- **Imagem:** `medal1.png`, `medal2.png`, `medal3.png` ou `medal4.png`
- **Texto:** "PROGRAMA 5S" + descrição da medalha (OURO, PRATA, BRONZE, LOCAL AUDITADO)

---

## 🔧 Integração no Fluxo Principal

**Localização:** `data_service.py` - função `get_oee_data_from_db(workcenter)`

```python
# Buscar medalha 5S
medal = get_medal_from_jdt(workcenter)
print(f"[BANCO] Medalha 5S: {medal}")

# Retorna no JSON para o frontend
return {
    # ... outros dados ...
    'medal': medal,  # '1', '2', '3' ou '4'
}
```

---

## 📝 Resumo

1. **Input:** Código do workcenter (ex: 'S18')
2. **Processo:** 
   - Busca o `place` correspondente em `JDT_REGISTER_5S_PLACE`
   - Busca a auditoria mais recente em `JDT_REGISTER_5S_GRADE`
   - Converte a nota (grade) em medalha (1, 2, 3 ou 4)
3. **Output:** Código da medalha ('1', '2', '3' ou '4')
4. **Exibição:** Imagem da medalha + texto descritivo no dashboard

---

## ⚠️ Observações Importantes

1. **Workcenter deve existir em `JDT_REGISTER_5S_PLACE`**
   - Se o workcenter não estiver cadastrado, retorna medalha '4' (LOCAL AUDITADO)

2. **Sempre usa a auditoria mais recente**
   - A query busca o maior `auditId` para garantir a última auditoria

3. **Valor padrão é '4' (LOCAL AUDITADO)**
   - Se não houver registro, o sistema assume que o local foi auditado mas não tem nota suficiente para medalha

4. **Conexão com banco JDT**
   - A busca usa a conexão configurada para tabelas JDT (pode ser 'localhost' ou 'jdt' dependendo do ambiente)

---

## 🔍 Para Verificar/Testar

### Query para verificar medalha de um workcenter:

```sql
-- Verificar se o workcenter existe na tabela de places
SELECT * FROM JDT_REGISTER_5S_PLACE WHERE place = 'S18';

-- Verificar auditorias do workcenter
SELECT 
    p.place AS workcenter,
    g.auditId,
    g.grade,
    g.registerDate,
    CASE 
        WHEN g.grade < 65 THEN 4
        WHEN g.grade < 80 THEN 3
        WHEN g.grade < 91 THEN 2
        ELSE 1
    END AS medalha
FROM JDT_REGISTER_5S_GRADE g
JOIN JDT_REGISTER_5S_PLACE p ON g.placeId = p.id
WHERE p.place = 'S18'
ORDER BY g.auditId DESC;
```

---

## 📌 Conclusão

O Programa 5S funciona como um **sistema de avaliação visual** que:
- **Vincula** o workcenter ao seu local de auditoria 5S
- **Busca** a nota mais recente da última auditoria
- **Converte** a nota em uma medalha (OURO, PRATA, BRONZE ou LOCAL AUDITADO)
- **Exibe** a medalha no dashboard para feedback visual rápido

A medalha é atualizada automaticamente sempre que uma nova auditoria 5S é registrada no banco de dados.
