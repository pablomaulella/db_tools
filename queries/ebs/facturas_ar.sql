-- Facturas AR (EBS 11g) - conexion PROSE_LATAM_DEV
-- Misma ejecucion que la prueba: fechas 01/11/2026 - 25/11/2026, sin otros filtros, 10 registros
SELECT * FROM (
SELECT hou.name                         AS unidad_operativa,
       rct.customer_trx_id,
       rct.trx_number                   AS nro_factura,
       TO_CHAR(rct.creation_date, 'DD/MM/YYYY HH24:MI:SS') AS fecha_factura,
       rctt.name                        AS tipo_transaccion,
       rctt.type                        AS clase,            -- INV / CM / DM
       hca.account_number               AS nro_cuenta_cliente,
       hp.party_name                    AS cliente,
       hp.jgzz_fiscal_code              AS nro_fiscal,
       rct.invoice_currency_code        AS moneda,
       aps.amount_due_original          AS importe_original,
       aps.amount_due_remaining         AS saldo_pendiente,
       aps.due_date                     AS fecha_vencimiento,
       aps.status                       AS estado_pago,      -- OP = abierta / CL = cerrada
       rct.complete_flag,
       rct.interface_header_context,
       rct.interface_header_attribute1
  FROM ra_customer_trx_all       rct
  JOIN ra_cust_trx_types_all     rctt ON rctt.cust_trx_type_id = rct.cust_trx_type_id
                                     AND rctt.org_id           = rct.org_id
  JOIN hz_cust_accounts          hca  ON hca.cust_account_id   = rct.bill_to_customer_id
  JOIN hz_parties                hp   ON hp.party_id           = hca.party_id
  JOIN hr_operating_units        hou  ON hou.organization_id   = rct.org_id
  LEFT JOIN ar_payment_schedules_all aps ON aps.customer_trx_id = rct.customer_trx_id
 WHERE rct.trx_date BETWEEN TO_DATE('01/11/2026', 'DD/MM/YYYY') AND TO_DATE('25/11/2026', 'DD/MM/YYYY')
   -- Filtros opcionales: descomentar y completar si se necesitan
   -- AND rct.org_id         = 0000
   -- AND hca.account_number = 'AR000000'
   -- AND rct.trx_number     = 'A-0000-00000000'
 ORDER BY hou.name, rct.trx_date, rct.trx_number
) WHERE ROWNUM <= 10;
