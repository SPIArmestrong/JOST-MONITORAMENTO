# Workcenters para Popular o Bloco "PRODUZINDO"

## Análise do arquivo `insertJDT.sql`

Baseado na análise dos INSERTs da tabela `JDT_REQUEST_DEV`, os seguintes workcenters devem ser procurados para popular o bloco "PRODUZINDO":

## Workcenters Encontrados (com dados de desvios)

### Montagem (M)
- **M01-MONTAGEM-QR** → Código base: `M01`
- **M02-MONTAGEM-QR-MESA** → Código base: `M02`
- **M04-MONTAGEM-SUSPENSOR** → Código base: `M04`
- **M06-MONTAGEM-QR** → Código base: `M06`
- **M12-MONTAGEM-PORTA-ESTEPE** → Código base: `M12`
- **M101-Montagem Articulação de Ônibus** → Código base: `M101`

### Prensa/Estampagem (P)
- **P03-CIOLA-1** → Código base: `P03`
- **P05-COLOMBO** → Código base: `P05`

### Solda (S)
- **S20-ROBO-08** → Código base: `S20`
- **S21-ROBO-09** → Código base: `S21`
- **S24-SOLDA-MANUAL-08** → Código base: `S24`

### Laser (L)
- **L03-Laser-CP4000** → Código base: `L03`

### Outros
- **Doca de Saída** (não tem código numérico)
- **Almoxarifado e Expedição** (não tem código numérico)
- **Montagem** (genérico, sem código)

---

## Códigos Base para Query

Para a query de desvios, use os **códigos base** (ex: `M01`, `M02`, `M04`, etc.):

```sql
WHERE workcenter LIKE '%M01%'
   OR workcenter LIKE '%M02%'
   OR workcenter LIKE '%M04%'
   OR workcenter LIKE '%M06%'
   OR workcenter LIKE '%M12%'
   OR workcenter LIKE '%P03%'
   OR workcenter LIKE '%P05%'
   OR workcenter LIKE '%S20%'
   OR workcenter LIKE '%S21%'
   OR workcenter LIKE '%S24%'
   OR workcenter LIKE '%L03%'
```

**OU** use o workcenter completo (com hífen e descrição):

```sql
WHERE workcenter LIKE '%M01-MONTAGEM-QR%'
   OR workcenter LIKE '%M02-MONTAGEM-QR-MESA%'
   OR workcenter LIKE '%M04-MONTAGEM-SUSPENSOR%'
   -- etc...
```

---

## Observação Importante

O campo `workCenter` na tabela `JDT_REQUEST_DEV` está em formato **JSON array**:
- `N'["M04-MONTAGEM-SUSPENSOR"]'` - Um workcenter
- `N'["M12-MONTAGEM-PORTA-ESTEPE","S20-ROBO-08","Doca de Saída"]'` - Múltiplos workcenters

A query atual usa `workcenter LIKE '%M01%'` que funciona porque:
- O SQL Server faz busca dentro do JSON array
- `LIKE '%M01%'` encontra `M01` dentro de `["M01-MONTAGEM-QR"]`

---

## Workcenters Mais Comuns (com mais desvios)

Baseado nos INSERTs analisados:
1. **M04-MONTAGEM-SUSPENSOR** - Múltiplos desvios
2. **M02-MONTAGEM-QR-MESA** - Múltiplos desvios
3. **M01-MONTAGEM-QR** - Desvios encontrados
4. **M06-MONTAGEM-QR** - Desvios encontrados
5. **P03-CIOLA-1** - Múltiplos desvios

---

## Como a Query Atual Funciona

A query atual em `data_service.py` usa:
```sql
WHERE workcenter LIKE ?
```

Com `workcenter_filter = f"%{workcenter}%"` (ex: `'%M01%'`)

Isso significa que se você buscar por `M01`, encontrará:
- `["M01-MONTAGEM-QR"]`
- `["M01-MONTAGEM-QR","M02-MONTAGEM-QR-MESA"]` (se houver múltiplos)

---

## Recomendação

Para popular o bloco "PRODUZINDO", use os workcenters que têm dados na tabela `JDT_REQUEST_DEV`:

**Workcenters principais:**
- `M01`, `M02`, `M04`, `M06`, `M12`
- `P03`, `P05`
- `S20`, `S21`, `S24`
- `L03`

**Query de exemplo:**
```sql
SELECT deviationId, status
FROM JDT_REQUEST_DEV
WHERE status IN (5, 6)
  AND (
    workcenter LIKE '%M01%'
    OR workcenter LIKE '%M02%'
    OR workcenter LIKE '%M04%'
    OR workcenter LIKE '%M06%'
    OR workcenter LIKE '%M12%'
    OR workcenter LIKE '%P03%'
    OR workcenter LIKE '%P05%'
    OR workcenter LIKE '%S20%'
    OR workcenter LIKE '%S21%'
    OR workcenter LIKE '%S24%'
    OR workcenter LIKE '%L03%'
  )
```
