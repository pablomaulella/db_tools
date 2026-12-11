# db_tools

Herramientas para ejecutar consultas contra **Oracle EBS** y **Oracle Fusion (ERP Cloud)** desde la terminal de VS Code, pensadas para que el equipo pueda escribir, probar y compartir SQL, y para usarlas junto con asistentes como GitHub Copilot (modo Agent) o Claude Code.

| Base | Script | Cómo se conecta | Qué permite |
|---|---|---|---|
| EBS (11g) | `ebs_query.py` | SQLcl (viene con la extensión SQL Developer de VS Code) + conexión guardada | SQL y PL/SQL (SELECT, DML, bloques) |
| Fusion | `fusion_query.py` | Web service de BI Publisher (data model `XXPROSQLEXECTION.xdm`) | Solo `SELECT` / `WITH` |

---

## 1. Instalación (una sola vez)

### Requisitos
- **Python 3.10+**: verificar con `python --version`.
- **VS Code** con la extensión **Oracle SQL Developer** (`oracle.sql-developer`). Incluye SQLcl, así que no hace falta instalar nada más para EBS.
- **Git**.

### Pasos
```powershell
# 1. Clonar el repo (pedir acceso a Pablo Maulella)
git clone https://github.com/pablomaulella/db_tools.git
cd db_tools
git checkout develop

# 2. Instalar dependencias de Python
python -m pip install -r requirements.txt

# 3. Crear tu archivo de credenciales de Fusion
copy connections.example.json connections.json
#    -> abrir connections.json y completar username / password de BI Publisher
```

### Configurar EBS
En la extensión SQL Developer creá una conexión a la base EBS y **guardala con contraseña**. El script usa por defecto la conexión llamada `PROSE_LATAM_DEV`; si la tuya tiene otro nombre, pasala con `--conn`.

### Verificar que todo funciona
```powershell
python ebs_query.py -q "select sysdate from dual"
python fusion_query.py DEV4 -q "SELECT sysdate FROM dual"
```
Si las dos devuelven una fecha, ya está todo listo.

---

## 2. Uso

### EBS
```powershell
python ebs_query.py queries/ebs/facturas_ar.sql
python ebs_query.py queries/ebs/facturas_ar.sql --conn OTRA_CONEXION
python ebs_query.py -q "select count(*) from ra_customer_trx_all"
```
- EBS es **11g**: usar `ROWNUM`, no `FETCH FIRST`.
- Los scripts con DML **no hacen COMMIT**, salvo que el archivo lo incluya. Revisar la salida y recién ahí hacer `COMMIT` o `ROLLBACK`.
- Para validar que un PL/SQL compila **sin ejecutarlo**, envolver el cuerpo en `IF 1 = 0 THEN ... END IF;` y terminar con `ROLLBACK;`.

### Fusion
```powershell
python fusion_query.py DEV4 queries/fusion/facturas_ar.sql
python fusion_query.py DEV4 queries/fusion/facturas_ar.sql --csv   # guarda en output/
python fusion_query.py DEV4 -q "SELECT sysdate FROM dual"
python fusion_query.py PROD queries/fusion/x.sql --yes-prod        # PROD exige confirmación
```
- Solo `SELECT` / `WITH`, hasta unos 48 KB de SQL. El `;` final se quita solo.
- El primer argumento es el entorno (`instance_name` de `connections.json`).
- Diferencia con EBS: el tipo de transacción AR se une por `cust_trx_type_seq_id`. En EBS es `cust_trx_type_id` + `org_id`.

### Agregar un entorno de Fusion
Agregar otro bloque en `instances` de tu `connections.json`:
```json
{
  "instance_name": "TEST",
  "connections": [
    {
      "connection_name": "ERP_BI_REPORT",
      "connection_url": "https://<host-fusion>/xmlpserver/services/v2/ReportService",
      "username": "...",
      "password": "..."
    }
  ]
}
```
La URL tiene que terminar en `/xmlpserver/services/v2/ReportService`. `ExternalReportWSSService` no funciona: da un error de versión de SOAP.

---

## 3. Estructura

```
db_tools/
├── ebs_query.py               # ejecutor EBS (SQLcl)
├── fusion_query.py            # ejecutor Fusion (BI Publisher)
├── connections.example.json   # plantilla de credenciales Fusion
├── connections.json           # TUS credenciales (ignorado por git, no subir)
├── requirements.txt
├── queries/
│   ├── ebs/                   # SQL / PL-SQL para EBS
│   └── fusion/                # SQL para Fusion
├── output/                    # CSV generados (ignorado por git)
└── .github/
    └── copilot-instructions.md  # contexto para GitHub Copilot
```

Convención para los queries: un archivo por consulta, en minúsculas y con guiones bajos (`facturas_ar.sql`). En la primera línea, un comentario con qué hace y cómo se ejecuta.

---

## 4. Flujo de trabajo con Git

- `master`: versión estable. Solo recibe merges desde `develop`.
- `develop`: integración. Es la base para trabajar.
- Para cada cambio: crear una rama desde `develop`, por ejemplo `feature/<tu-nombre>-<tema>`, y abrir un Pull Request hacia `develop`.

```powershell
git checkout develop
git pull
git checkout -b feature/juan-saldos-ar
# ... cambios ...
git add queries/fusion/saldos_ar.sql
git commit -m "Query de saldos AR en Fusion"
git push -u origin feature/juan-saldos-ar
```

---

## 5. Reglas importantes

1. **Nunca subir credenciales.** `connections.json` está en `.gitignore`. `connections.example.json` siempre tiene que quedar con `TU_USUARIO` / `TU_PASSWORD`.
2. **No subir resultados.** Los CSV de `output/` pueden tener datos de clientes.
3. **PROD:** en Fusion exige `--yes-prod`. En EBS no correr DML contra producción.
4. **DML en EBS:** siempre sin COMMIT automático, con revisión antes de confirmar.

---

## 6. Usar con asistentes de IA

- **GitHub Copilot**: usar el chat en modo **Agent**. En modo Ask no puede ejecutar comandos. El archivo `.github/copilot-instructions.md` le explica cómo usar estos scripts. Pedile por ejemplo: *"armá un query en Fusion de facturas AR abiertas y validalo en DEV4"*.
- **Claude Code**: abrir la carpeta y pedirle lo mismo. Ejecuta los scripts desde la terminal.
