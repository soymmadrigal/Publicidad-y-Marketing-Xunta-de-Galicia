# App CPV Formalizado | Xunta de Galicia

Dashboard en Streamlit para analizar contratos formalizados de publicidad y marketing de la Xunta de Galicia filtrados por CPV.

## Archivos incluidos

- `app.py`: aplicación Streamlit.
- `Xunta_galicia_cpv_formalizado.parquet`: dataset principal optimizado para Streamlit Cloud.
- `Xunta_galicia_cpv_formalizado.csv`: copia CSV de respaldo.
- `requirements.txt`: dependencias de despliegue.

## Ejecución local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Despliegue en Streamlit Cloud

1. Sube el contenido de esta carpeta a un repositorio.
2. Configura `app.py` como archivo principal.
3. Streamlit Cloud instalará automáticamente `requirements.txt`.
4. La app cargará primero el parquet local y usará el CSV solo como respaldo.

## Funcionalidad destacada

- Filtros por año, organismo y adjudicatario.
- Métricas de expedientes, importe total, órganos y adjudicatarios.
- Gráficos de evolución anual, estado de resolución y top organismos.
- Grid de detalle con importes en formato `1.234.567 EUR`.
- Enlaces oficiales clicables para abrir cada expediente y contrastar los datos.

## Seguridad y validación

- Los enlaces del grid se validan y solo se muestran si usan `http` o `https`.
- Solo se permiten dominios oficiales: `contratosdegalicia.gal` y `transparencia.xunta.gal`.
- La búsqueda por adjudicatario usa coincidencia literal, no expresiones regulares.
- La app no sustituye a la fuente administrativa oficial.

## Fuente oficial

Para descarga, validación jurídica y contraste de datos debe usarse siempre la fuente oficial de la Xunta de Galicia:

https://transparencia.xunta.gal/tema/informacion-economica-orzamentaria-e-estatistica/contratacion-publica
