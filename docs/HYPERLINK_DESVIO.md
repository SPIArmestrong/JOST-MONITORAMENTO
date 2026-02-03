# Hyperlink de Desvio - O que Abre?

**Neste projeto (oee-monitor-standalone):** o link do desvio é **absoluto** para a aplicação Digital JOST em produção, por exemplo: `http://digitaljost.randon.com.br/desvios/detalhes/fisico?id={deviationId}`. O restante deste documento descreve o que essa página faz (rota, dados, template no projeto raiz Digital JOST).

---

## 🔗 URL do Hyperlink

No projeto raiz (Digital JOST), quando você clica no `deviationId` no bloco "PRODUZINDO", o hyperlink abre:

```
/desvios/detalhes/fisico?id={deviationId}
```

**Exemplo:**
- Se o `deviationId` for `2026-0010-0`, o link será: `/desvios/detalhes/fisico?id=2026-0010-0`

---

## 📄 O que a Rota Faz

### **Rota Flask:**
```python
@request_processDeviation_bp.route('/desvios/detalhes/fisico', methods=['GET', 'POST'])
def dev_detail_physical():
```

**Arquivo:** `D:\JOST\Digital JOST\app\routes\request\processDeviation.py` (linha 1085)

### **Template Renderizado:**
- **Arquivo:** `dev_detail_physical.html`
- **Localização:** `D:\JOST\Digital JOST\app\templates\request.processDeviation\dev_detail_physical.html`

---

## 📊 Dados Buscados e Exibidos

A rota busca **3 conjuntos de dados** do banco:

### 1. **Detalhes do Desvio** (`JDT_VIEW_REQUEST_DEV_DETAILS`)
```sql
SELECT * FROM JDT_VIEW_REQUEST_DEV_DETAILS WHERE deviationId = '{id}'
```

**Campos principais:**
- `deviationId`
- `userId`
- `sectorId`
- `workCenter` (processado como lista JSON)
- `prodCode` (processado como lista JSON)
- `families` (processado como lista JSON)
- `prodDescription`
- `workInstruction` (processado como lista JSON)
- `initDate`, `finalDate`
- `motive`
- `status`
- `openDate`
- E outros campos da view

### 2. **Plano de Ação** (`JDT_REQUEST_DEV_PLAN`)
```sql
SELECT T1.text, T2.name, FORMAT(T1.deadline, 'dd/MM/yyyy') AS deadline
FROM JDT_REQUEST_DEV_PLAN AS T1
JOIN JDT_USER_DETAILS AS T2 ON T1.userId = T2.companyEmail
WHERE deviationId = '{id}'
```

**Campos:**
- `text`: Texto do plano de ação
- `name`: Nome do responsável
- `deadline`: Prazo formatado (dd/MM/yyyy)

### 3. **Aprovadores** (`JDT_VIEW_REQUEST_DEV_MANAGE`)
```sql
SELECT * FROM JDT_VIEW_REQUEST_DEV_MANAGE 
WHERE deviationId = '{id}' 
ORDER BY approverSector
```

**Campos:**
- Lista de aprovadores por setor
- Status de aprovação de cada setor

---

## 🎨 O que a Página Exibe

A página `dev_detail_physical.html` mostra:

1. **Informações Gerais do Desvio:**
   - ID do desvio
   - Status atual
   - Datas (início, final, abertura)
   - Usuário responsável
   - Setor

2. **Informações de Produção:**
   - Workcenters associados (lista)
   - Códigos de produto (lista)
   - Famílias de produto (lista)
   - Descrição do produto
   - Instruções de trabalho (lista)

3. **Detalhes do Desvio:**
   - Motivo do desvio
   - Análise de risco
   - Procedimentos
   - Imagens anexadas

4. **Plano de Ação:**
   - Tarefas/atividades planejadas
   - Responsáveis
   - Prazos

5. **Aprovações:**
   - Lista de aprovadores por setor
   - Status de aprovação de cada setor

---

## 🔧 Implementação no Standalone

No projeto standalone, o hyperlink já está implementado corretamente:

**Arquivo:** `templates/monitoring_oee.html` (linha ~500)

```javascript
const deviationLinks = uniqueDeviations.map(dev => 
    `<span class="deviation-link" onclick="window.open('/desvios/detalhes/fisico?id=${dev.deviationId}')">${dev.deviationId}</span>`
).join('<br>');
```

**Comportamento:**
- Abre em uma **nova aba/janela** (`window.open()`)
- URL: `/desvios/detalhes/fisico?id={deviationId}`
- Mesmo formato do projeto raiz

---

## ⚠️ Observação Importante

**No projeto standalone, essa rota não existe ainda!**

Se você clicar no hyperlink no standalone, receberá um erro 404 porque:
- A rota `/desvios/detalhes/fisico` não está implementada no `app.py` do standalone
- O template `dev_detail_physical.html` não existe no standalone

### Opções:

1. **Implementar a rota no standalone** (copiar do projeto raiz)
2. **Remover o hyperlink** (apenas exibir o `deviationId` sem link)
3. **Redirecionar para o projeto raiz** (se estiverem no mesmo servidor)
4. **Criar uma página simplificada** de detalhes do desvio

---

## 📚 Arquivos Relacionados no Projeto Raiz

- **Rota:** `D:\JOST\Digital JOST\app\routes\request\processDeviation.py` (linha 1085-1113)
- **Template:** `D:\JOST\Digital JOST\app\templates\request.processDeviation\dev_detail_physical.html`
- **JavaScript:** `D:\JOST\Digital JOST\app\templates\request.processDeviation\dev_detail_physical.js`
- **View SQL:** `JDT_VIEW_REQUEST_DEV_DETAILS` (view que agrega dados do desvio)
- **Tabelas:** 
  - `JDT_REQUEST_DEV` (dados principais)
  - `JDT_REQUEST_DEV_PLAN` (plano de ação)
  - `JDT_VIEW_REQUEST_DEV_MANAGE` (aprovadores)

---

## ✅ Implementação no Projeto Standalone

### 📁 Arquivos Criados/Modificados

#### 1. **Rota Flask** (`app.py`)
- **Arquivo:** `D:\JOST\oee-monitor-standalone\app.py`
- **Rota:** `@app.route('/desvios/detalhes/fisico', methods=['GET'])`
- **Função:** `dev_detail_physical()`

**Funcionalidades Implementadas:**

1. **Verificação Dinâmica de Tabelas/Views:**
   - Verifica se `JDT_VIEW_REQUEST_DEV_DETAILS` existe antes de usar
   - Verifica se `JDT_USER_DETAILS` existe antes de fazer JOIN
   - Verifica se `JDT_SECTOR` existe antes de fazer JOIN
   - Verifica se `JDT_REQUEST_DEV_PLAN` existe para plano de ação
   - Verifica se `JDT_VIEW_REQUEST_DEV_MANAGE` existe para aprovadores

2. **Query Adaptativa:**
   - Se a view existir, usa a view completa
   - Se não existir, monta query dinâmica baseada nas tabelas disponíveis
   - Se tabelas de JOIN não existirem, usa `NULL AS name` e `NULL AS sector`
   - Inclui campos opcionais: `riskAnalisys`, `procedures`, `impactCharacteristics`, etc.

3. **Tratamento de Erros:**
   - Fallback para query mínima se houver erro
   - Logs detalhados para debug
   - Retorna erro 404 se desvio não for encontrado
   - Retorna erro 500 com mensagem detalhada em caso de erro

4. **Processamento de Dados:**
   - Função `_LIST_UPDATE()` para processar listas JSON
   - Converte campos `workCenter`, `families`, `prodCode`, `workInstruction` de JSON para texto formatado
   - Converte DataFrames para JSON antes de passar para o template

#### 2. **Template HTML** (`dev_detail_physical.html`)
- **Arquivo:** `D:\JOST\oee-monitor-standalone\templates\dev_detail_physical.html`
- **Localização:** `templates/dev_detail_physical.html`

**Funcionalidades Implementadas:**

1. **Design Moderno:**
   - Background com gradiente roxo/azul
   - Cards com efeito hover
   - Ícones Font Awesome para cada seção
   - Layout responsivo (Bootstrap 4)
   - Animações suaves

2. **Seções Exibidas:**
   - **Header:** ID do desvio e status com badge colorido
   - **Dados Gerais:** Período, solicitante, equipe, unidade, workcenter
   - **Dados do Produto:** Código, família, descrição, instruções, documentos, rastreabilidade
   - **Motivo da Concessão:** Texto completo do motivo
   - **Análise de Risco:** Impacto e análise detalhada
   - **Procedimentos:** Procedimentos a serem seguidos
   - **Plano de Ação:** Tabela com tarefas, responsáveis e prazos
   - **Fluxo de Aprovação:** Tabela com setores, aprovadores e status

3. **Funcionalidades JavaScript:**
   - Parse de dados JSON do Flask
   - Mapeamento de status (0-6) para texto descritivo
   - Preenchimento dinâmico de todos os campos
   - Tratamento de campos vazios (mostra "N/A" ou mensagem apropriada)
   - Renderização de tabelas para plano de ação e aprovadores
   - Status de aprovação com ícones e cores

4. **Recursos Visuais:**
   - Badges de status com cores e gradientes
   - Ícones em todos os campos
   - Tabelas estilizadas com hover
   - Mensagens vazias estilizadas
   - Botão "Voltar" com gradiente e hover

#### 3. **Função Auxiliar** (`_LIST_UPDATE`)
- **Localização:** `app.py` (linha 30-44)

**Funcionalidade:**
- Converte listas JSON para texto formatado
- Exemplo: `["A", "B", "C"]` → `"A, B e C"`
- Trata strings JSON, listas Python e valores vazios

---

## 🔧 Diferenças entre Projeto Raiz e Standalone

### **Projeto Raiz:**
- Usa views pré-definidas (`JDT_VIEW_REQUEST_DEV_DETAILS`)
- Assume que todas as tabelas existem
- Template mais complexo com CSS externo
- JavaScript em arquivo separado

### **Projeto Standalone:**
- ✅ **Verifica existência de tabelas/views antes de usar**
- ✅ **Query adaptativa baseada no que existe no banco**
- ✅ **Fallback gracioso se tabelas não existirem**
- ✅ **Template simplificado e autossuficiente**
- ✅ **JavaScript inline com tratamento robusto**
- ✅ **Design moderno com gradientes e animações**
- ✅ **Logs detalhados para debug**

---

## 📋 Campos Exibidos na Página

### Dados Gerais
- ✅ Período de Concessão (initDate até finalDate)
- ✅ Solicitante (name - de JDT_USER_DETAILS ou NULL)
- ✅ Equipe (sector - de JDT_SECTOR ou NULL)
- ✅ Aplicação da Concessão (unit)
- ✅ Centro de Trabalho (workCenter - processado de JSON)

### Dados do Produto
- ✅ Código do Produto (prodCode - processado de JSON)
- ✅ Família do Produto (families - processado de JSON)
- ✅ Descrição do Produto (prodDescription)
- ✅ Instrução de Trabalho (workInstruction - processado de JSON)
- ✅ Documento Relacionado (documents)
- ✅ Rastreabilidade (traceability)

### Detalhes do Desvio
- ✅ Motivo da Concessão (motive)
- ✅ Análise de Risco (riskAnalisys / riskAnalysis)
- ✅ Impacta Características (impactCharacteristics)
- ✅ Procedimentos (procedures)

### Plano de Ação
- ✅ Tarefa (text)
- ✅ Responsável (name - de JDT_USER_DETAILS ou userId)
- ✅ Prazo (deadline formatado como dd/MM/yyyy)

### Aprovadores
- ✅ Setor (approverSector)
- ✅ Aprovador (approverName)
- ✅ Status (com ícones: ✓ Aprovado, ⏱ Aguardando, ✗ Recusado)

---

## 🎨 Melhorias Visuais Implementadas

1. **Cores e Gradientes:**
   - Header: Gradiente azul (#163A8A → #1e4fa0)
   - Background: Gradiente roxo/azul
   - Status badges: Gradientes por status
   - Botão voltar: Gradiente roxo/azul

2. **Ícones Font Awesome:**
   - 📄 Dados Gerais: `fa-info-circle`
   - 📦 Dados do Produto: `fa-box`
   - ⚠️ Motivo: `fa-exclamation-triangle`
   - 🛡️ Análise de Risco: `fa-shield-alt`
   - ✅ Procedimentos: `fa-tasks`
   - 📋 Plano de Ação: `fa-clipboard-check`
   - 👥 Aprovadores: `fa-user-check`

3. **Animações:**
   - Hover em cards e campos
   - Hover em linhas de tabela
   - Animação de pulso no header
   - Transições suaves

4. **Responsividade:**
   - Layout adaptativo para mobile
   - Colunas que se empilham em telas pequenas
   - Padding e espaçamento ajustados

---

## 🐛 Tratamento de Erros

1. **Tabelas/Views Não Existentes:**
   - Verifica antes de usar
   - Usa NULL para campos de JOINs ausentes
   - Logs informativos no console

2. **Campos Vazios:**
   - Mostra "N/A" ou mensagem apropriada
   - Classe CSS `empty` para estilização
   - Não quebra a página

3. **Desvio Não Encontrado:**
   - Retorna erro 404
   - Mensagem clara para o usuário

4. **Erros de Query:**
   - Fallback para query mínima
   - Logs detalhados com traceback
   - Retorna erro 500 com mensagem

---

## 📝 Notas Técnicas

- **Formato de Dados:** JSON via Flask `tojson` filter
- **Parse JavaScript:** `JSON.parse()` para converter strings JSON
- **Processamento de Listas:** Função `_LIST_UPDATE()` converte JSON arrays para texto
- **Status Mapping:** 0-6 mapeados para texto descritivo com cores
- **Compatibilidade:** Funciona mesmo sem todas as tabelas do projeto raiz
