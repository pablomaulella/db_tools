-- Muestra las columnas de RA_CUSTOMER_TRX_ALL en EBS.
-- Ejecutar con: python ebs_query.py queries/ebs/ra_customer_trx_all_columns.sql
SELECT column_id,
       column_name,
       data_type,
       data_length,
       data_precision,
       data_scale,
       nullable
  FROM all_tab_columns
 WHERE table_name = 'RA_CUSTOMER_TRX_ALL'
 ORDER BY column_id;
