# Instrucciones para GitHub Copilot: db_tools

Este repo sirve para escribir y validar SQL contra Oracle EBS y Oracle Fusion. Respondé en español.

## Cómo ejecutar consultas (modo Agent, terminal)

- **EBS (Oracle 11g):** `python ebs_query.py <archivo.sql>` o `python ebs_query.py -q "<sql>"`.
  - Usa SQLcl de la extensión SQL Developer con la conexión guardada `PROSE_LATAM_DEV` (otra: `--conn NOMBRE`).
  - Sintaxis 11g: `ROWNUM`, no `FETCH FIRST`.
- **Fusion:** `python fusion_query.py <ENTORNO> <archivo.sql>` o `-q "<sql>"`. Entorno por defecto para pruebas: `DEV4`.
  - Solo `SELECT` / `WITH`. No hay DML ni PL/SQL en Fusion.
  - `--csv` guarda el resultado en `output/`.

## Al crear o modificar un query

1. Guardarlo en `queries/ebs/` o `queries/fusion/`, con nombre en minúsculas y guiones bajos, y un comentario inicial con propósito y comando de ejecución.
2. **Validarlo siempre ejecutándolo** en DEV4 (Fusion) o PROSE_LATAM_DEV (EBS), con un límite de filas (`WHERE ROWNUM <= 10` envolviendo el query) mientras se prueba.
3. Mostrar el resultado y explicar si los datos tienen sentido.

## Reglas que no se pueden saltear

- **Nunca** leer, mostrar ni commitear `connections.json` (credenciales). `connections.example.json` siempre con `TU_USUARIO` / `TU_PASSWORD`.
- **Nunca** ejecutar DML (INSERT/UPDATE/DELETE/MERGE) ni `COMMIT` en EBS sin confirmación explícita del usuario. Para validar que un PL/SQL compila sin ejecutarlo: envolver en `IF 1 = 0 THEN ... END IF;` y terminar con `ROLLBACK;`.
- **Nunca** usar `--yes-prod` ni ejecutar contra PROD sin que el usuario lo pida explícitamente.
- No commitear nada de `output/`.

## Diferencias EBS vs Fusion útiles

- Tipo de transacción AR: Fusion une `ra_customer_trx_all.cust_trx_type_seq_id = ra_cust_trx_types_all.cust_trx_type_seq_id`; EBS usa `cust_trx_type_id` + `org_id`.
- Unidad operativa: `hr_operating_units` (`organization_id = org_id`) existe en ambas.
- En EBS, al consultar privilegios en `ALL_TAB_PRIVS` la columna del dueño es `table_schema`.

## Git

- Trabajar sobre `develop` o ramas `feature/<nombre>-<tema>` que salen de `develop`. `master` es estable.
