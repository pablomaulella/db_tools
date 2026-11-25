-- Limpia INTERFACE_HEADER_ATTRIBUTE3 de las facturas AR del query facturas_ar.sql
-- Conexion: PROSE_LATAM_DEV (EBS 11g)
-- NO hace COMMIT: revisar la salida y luego ejecutar COMMIT o ROLLBACK manualmente.
SET SERVEROUTPUT ON SIZE UNLIMITED

DECLARE
  CURSOR c_facturas IS
    SELECT * FROM (
      SELECT rct.customer_trx_id,
             rct.trx_number,
             rct.interface_header_attribute3
        FROM ra_customer_trx_all       rct
        JOIN ra_cust_trx_types_all     rctt ON rctt.cust_trx_type_id = rct.cust_trx_type_id
                                           AND rctt.org_id           = rct.org_id
        JOIN hz_cust_accounts          hca  ON hca.cust_account_id   = rct.bill_to_customer_id
        JOIN hz_parties                hp   ON hp.party_id           = hca.party_id
        JOIN hr_operating_units        hou  ON hou.organization_id   = rct.org_id
        LEFT JOIN ar_payment_schedules_all aps ON aps.customer_trx_id = rct.customer_trx_id
       WHERE rct.trx_date BETWEEN TO_DATE('01/11/2026', 'DD/MM/YYYY') AND TO_DATE('25/11/2026', 'DD/MM/YYYY')
         -- AND rct.org_id         = 0000
         -- AND hca.account_number = 'AR000000'
         -- AND rct.trx_number     = 'A-0000-00000000'
       ORDER BY hou.name, rct.trx_date, rct.trx_number
    ) WHERE ROWNUM <= 10;

  l_total   NUMBER := 0;
  l_updated NUMBER := 0;
BEGIN
  FOR r IN c_facturas LOOP
    l_total := l_total + 1;

    -- Backup en la salida: valor anterior de cada factura
    DBMS_OUTPUT.put_line(r.customer_trx_id || ' | ' || r.trx_number ||
                         ' | valor anterior: ' || NVL(r.interface_header_attribute3, '<null>'));

    UPDATE ra_customer_trx_all
       SET interface_header_attribute3 = NULL,
           last_update_date            = SYSDATE,
           last_updated_by             = -1
     WHERE customer_trx_id = r.customer_trx_id
       AND interface_header_attribute3 IS NOT NULL;

    l_updated := l_updated + SQL%ROWCOUNT;
  END LOOP;

  DBMS_OUTPUT.put_line('----------------------------------------');
  DBMS_OUTPUT.put_line('Facturas recorridas : ' || l_total);
  DBMS_OUTPUT.put_line('Facturas actualizadas: ' || l_updated);
  DBMS_OUTPUT.put_line('Pendiente: ejecutar COMMIT o ROLLBACK');
EXCEPTION
  WHEN OTHERS THEN
    ROLLBACK;
    DBMS_OUTPUT.put_line('Error: ' || SQLERRM);
    RAISE;
END;
/

-- COMMIT;
-- ROLLBACK;
