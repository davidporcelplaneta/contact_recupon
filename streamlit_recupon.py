import streamlit as st
import pandas as pd
from datetime import datetime
import io

st.set_page_config(page_title="Recupon SALA - Premium Numbers", layout="wide")
st.title("🔁 Recupon SALA - Limpieza y Exportación de Contactos")

# --- SUBIR ARCHIVOS ---
st.header("1. Subida de archivos")
recupon_file = st.file_uploader("Sube el archivo recupon_sala_pn.csv", type="csv")
listanegra_file = st.file_uploader("Sube el archivo listanegra.xlsx", type="xlsx")
ventas_file = st.file_uploader("Sube el archivo bbdd_ventas.xlsx", type="xlsx")

if recupon_file and listanegra_file and ventas_file:
    # Detectar separador automáticamente
    sample = recupon_file.read(1000).decode("utf-8", errors="replace")
    sep = ";" if ";" in sample else ("\t" if "\t" in sample else ",")
    recupon_file.seek(0)
    df_recuponsala = pd.read_csv(recupon_file, sep=sep, engine="python", on_bad_lines="skip")
    df_lista_negra = pd.read_excel(listanegra_file)
    df_ventas = pd.read_excel(ventas_file)

    # Normalizar campos
    df_recuponsala['profile_url_lower'] = df_recuponsala['ENLACE LINKEDIN'].astype(str).str.strip().str.lower()
    df_recuponsala['current_company_lower'] = df_recuponsala['EMPRESA'].astype(str).str.strip().str.lower()
    df_recuponsala['current_company_position_lower'] = df_recuponsala['PUESTO'].astype(str).str.strip().str.lower()

    df_lista_negra['enlace'] = df_lista_negra['enlace'].astype(str).str.strip().str.lower()
    df_lista_negra['empresa'] = df_lista_negra['empresa'].astype(str).str.strip().str.lower()
    df_lista_negra['puesto'] = df_lista_negra['puesto'].astype(str).str.strip().str.lower()

    # Deduplicado por nombre y reglas adicionales
    con_nombre = df_recuponsala[df_recuponsala['Nombre'].isin(df_lista_negra['nombre'])]
    sin_nombre = df_recuponsala[~df_recuponsala['Nombre'].isin(df_lista_negra['nombre'])]
    con_nombre = con_nombre[~con_nombre['profile_url_lower'].isin(df_lista_negra['enlace'])]
    con_nombre = con_nombre[~con_nombre['current_company_lower'].isin(df_lista_negra['empresa'])]
    con_nombre = con_nombre[~con_nombre['current_company_position_lower'].isin(df_lista_negra['puesto'])]
    df_neto_v1 = pd.concat([con_nombre, sin_nombre], ignore_index=True)

    # Eliminar columnas auxiliares
    df_neto_v2 = df_neto_v1.drop(columns=['profile_url_lower', 'current_company_lower', 'current_company_position_lower'], errors='ignore')

    # Deduplicar contra ventas
    df_neto_v2 = df_neto_v2[~df_neto_v2['NUMERO DATO'].isin(df_ventas['Nº-AZ'])]

    # Campos requeridos para Premium Numbers
    df_neto_v2['Grupo'] = 'Inercia'
    df_neto_v2 = df_neto_v2.rename(columns={'General': 'General (SI/NO/MOD)'})
    df_neto_v2['General (SI/NO/MOD)'] = 'MOD'
    df_neto_v2['GESTION LISTADO PROPIO'] = 'Nuevo'
    df_neto_v2['ORIGEN DATO'] = 'Recupon SALA'
    df_neto_v2['Base de Datos'] = 'Recupon SALA_' + datetime.today().strftime('%Y-%m-%d')

    for col in ['Números2', 'Números3']:
        if col in df_neto_v2.columns:
            df_neto_v2[col] = df_neto_v2[col].apply(lambda x: str(int(x)) if isinstance(x, float) and x.is_integer() else (str(x) if pd.notnull(x) else ''))

    columnas_a_borrar = [
        "Agente", "Grupo", "Observaciones", "Fax", "Correo", "GESTION LISTADO PROPIO", "TELEOPERADOR",
        "NUMERO DATO", "FECHA DE CONTACTO", "FECHA DE CONTACTO (NO USAR)", "CUALIFICA", "RESULTADO",
        "FECHA DE CITA", "FECHA DE CITA (NO USAR)", "CITA", "ASESOR", "RESULTADO ASESOR",
        "OBSERVACIONES ASESOR", "BUSQUEDA FECHA"
    ]
    for col in columnas_a_borrar:
        df_neto_v2[col] = ""

    # Exportación CSV final
    st.header("2. Descarga del resultado")
    csv = df_neto_v2.to_csv(index=False, sep=';', encoding='utf-8-sig')
    st.download_button("📥 Descargar CSV final Recupon SALA", csv, file_name="RECUPON SALA Cargar Contactos PN.csv", mime="text/csv")

    st.success(f"✅ Contactos procesados: {len(df_neto_v2)}")
else:
    st.warning("⚠️ Sube los tres archivos para poder procesar los datos.")
