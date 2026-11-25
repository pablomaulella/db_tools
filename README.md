# db_tools

Scripts para ejecutar consultas contra EBS y Oracle Fusion desde la terminal.

```
db_tools/
├── ebs_query.py        # EBS vía SQLcl (conexión guardada de SQL Developer, default PROSE_LATAM_DEV)
├── fusion_query.py     # Fusion vía BI Publisher (XXPROSQLEXECTION.xdm, conexión ERP_BI_REPORT)
├── queries/
│   ├── ebs/            # SQL / PL-SQL para EBS (11g: usar ROWNUM, no FETCH FIRST)
│   └── fusion/         # SQL para Fusion (solo SELECT / WITH)
└── output/             # CSV generados (ignorado por git)
```

## EBS

```
python ebs_query.py queries/ebs/facturas_ar.sql
python ebs_query.py -q "select sysdate from dual" --conn PROSE_LATAM_DEV
```

Requiere la extensión SQL Developer de VS Code con la conexión guardada (incluye SQLcl).
Los scripts con DML no hacen COMMIT salvo que el archivo lo incluya.

## Fusion

```
python fusion_query.py DEV4 queries/fusion/facturas_ar.sql
python fusion_query.py DEV4 queries/fusion/facturas_ar.sql --csv
python fusion_query.py TEST -q "SELECT sysdate FROM dual"
python fusion_query.py PROD queries/fusion/x.sql --yes-prod
```

- Credenciales: `connections.json` de esta carpeta → una instancia por entorno (`instance_name`) con la conexión `ERP_BI_REPORT` (`connection_url`, `username`, `password`). Plantilla en `connections.example.json`. Otra ruta: variable `FUSION_CONNECTIONS_FILE`.
- Solo SELECT / WITH, máx. ~48 KB de SQL. Sin `;` final (el script lo quita).
- En Fusion el tipo de transacción AR se une por `cust_trx_type_seq_id` (en EBS es `cust_trx_type_id` + `org_id`).
- PROD exige `--yes-prod`.
