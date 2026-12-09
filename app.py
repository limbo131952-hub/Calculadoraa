from datetime import datetime
import io
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

NOMBRE_NEGOCIO = "Novedades Tino"

st.set_page_config(
    page_title=f"Sistema - {NOMBRE_NEGOCIO}", page_icon="🧮", layout="wide"
)

USUARIOS_AUTORIZADOS = {
    "novedades_tino": "tino2026",
    "admin": "clave123",
}

if "autenticado" not in st.session_state:
  st.session_state.autenticado = False
if "usuario_actual" not in st.session_state:
  st.session_state.usuario_actual = ""

if not st.session_state.autenticado:
  st.title(f"🔒 {NOMBRE_NEGOCIO}")
  st.subheader("Acceso al Sistema de Precios y Proveedores")

  usuario_ingresado = st.text_input("Usuario:").strip()
  clave_ingresada = st.text_input("Contraseña:", type="password")

  if st.button("Entrar al Sistema", type="primary"):
    if (
        usuario_ingresado in USUARIOS_AUTORIZADOS
        and USUARIOS_AUTORIZADOS[usuario_ingresado] == clave_ingresada
    ):
      st.session_state.autenticado = True
      st.session_state.usuario_actual = usuario_ingresado
      st.rerun()
    else:
      st.error("❌ Usuario o contraseña incorrectos.")
  st.stop()

conn = st.connection("gsheets", type=GSheetsConnection)


def cargar_datos():
  try:
    df = conn.read(ttl=0)
    df = df.dropna(how="all")
    return df
  except Exception:
    return pd.DataFrame(
        columns=[
            "Fecha",
            "Producto",
            "Proveedor",
            "Costo_Proveedor",
            "Gasto_Fijo_Asignado",
            "Costo_Real_Total",
            "Margen_Pct",
            "Ganancia_Neta_Libre",
            "Subtotal_Sin_IVA",
            "IVA_15_Pct",
            "PVP_Final",
        ]
    )


st.title(f"🧮 {NOMBRE_NEGOCIO} — Control de Precios y Estudio de Mercado")

st.sidebar.header(f"👤 Usuario: {st.session_state.usuario_actual}")
if st.sidebar.button("Cerrar Sesión"):
  st.session_state.autenticado = False
  st.session_state.usuario_actual = ""
  st.rerun()

st.sidebar.markdown("---")
st.sidebar.header("⚙️ Gastos Fijos y Capital")
capital_invertido = st.sidebar.number_input(
    "Capital Invertido ($)", min_value=1.0, value=7000.0, step=100.0
)
alquiler_local = st.sidebar.number_input(
    "Alquiler del Local ($/mes)", min_value=0.0, value=300.0, step=10.0
)
sueldo_colaboradora = st.sidebar.number_input(
    "Sueldos ($/mes)", min_value=0.0, value=400.0, step=10.0
)
pago_luz = st.sidebar.number_input(
    "Pago de Luz ($/mes)", min_value=0.0, value=100.0, step=5.0
)
transporte = st.sidebar.number_input(
    "Transporte ($/mes)", min_value=0.0, value=100.0, step=5.0
)
suministros = st.sidebar.number_input(
    "Suministros de Oficina ($/mes)", min_value=0.0, value=50.0, step=5.0
)

total_gastos_fijos = (
    sueldo_colaboradora
    + pago_luz
    + transporte
    + suministros
    + alquiler_local
)
factor_gasto_fijo = total_gastos_fijos / capital_invertido
porcentaje_gasto_fijo = factor_gasto_fijo * 100

st.sidebar.markdown("---")
st.sidebar.info(
    f"**Total Gastos Fijos:** ${total_gastos_fijos:,.2f}/mes\n\n**Recargo Fijo"
    f" por Producto:** {porcentaje_gasto_fijo:.2f}%"
)

tab1, tab2, tab3, tab4 = st.tabs([
    "➕ Calcular y Guardar",
    "🔍 Comparar Proveedores",
    "📊 Estudio de Mercado",
    "📥 Base de Datos (Excel)",
])

with tab1:
  st.subheader("Ingresar y Guardar Producto")
  col1, col2 = st.columns(2)

  with col1:
    nombre_producto = st.text_input("1. Nombre del Producto").strip()
    proveedor = st.text_input("2. Nombre del PROVEEDOR").strip()
  with col2:
    costo_proveedor = st.number_input(
        "3. Costo unitario del proveedor ($)",
        min_value=0.0,
        format="%.2f",
        step=0.50,
    )
    margen_ganancia_pct = st.number_input(
        "4. Porcentaje de ganancia neta deseada (%)",
        min_value=0.0,
        value=30.0,
        step=1.0,
    )

  if st.button("Calcular Precio y Guardar", type="primary"):
    if not nombre_producto or not proveedor or costo_proveedor <= 0:
      st.warning(
          "⚠️ Por favor completa el nombre del producto, el proveedor y un"
          " costo mayor a $0."
      )
    else:
      IVA_ECUADOR = 0.15
      gasto_fijo_asignado = costo_proveedor * factor_gasto_fijo
      costo_real_unitario = costo_proveedor + gasto_fijo_asignado
      ganancia_neta_unitaria = costo_real_unitario * (margen_ganancia_pct / 100)
      precio_sin_iva = costo_real_unitario + ganancia_neta_unitaria
      valor_iva = precio_sin_iva * IVA_ECUADOR
      precio_final_publico = precio_sin_iva + valor_iva

      st.success(
          f"✅ FICHA DE PRECIO: {nombre_producto.upper()}"
          f" ({proveedor.upper()})"
      )

      m1, m2, m3, m4 = st.columns(4)
      m1.metric("Costo Proveedor", f"${costo_proveedor:,.2f}")
      m2.metric(
          f"Costo Real (+{porcentaje_gasto_fijo:.1f}% fijo)",
          f"${costo_real_unitario:,.2f}",
      )
      m3.metric(
          f"Ganancia Neta ({margen_ganancia_pct:.0f}%)",
          f"${ganancia_neta_unitaria:,.2f}",
      )
      m4.metric("PVP FINAL (Inc. IVA 15%)", f"${precio_final_publico:,.2f}")

      with st.expander("Ver desglose detallado de impuestos"):
        st.write(f"- **Gasto fijo asignado:** ${gasto_fijo_asignado:,.2f}")
        st.write(f"- **Subtotal (Antes de IVA):** ${precio_sin_iva:,.2f}")
        st.write(f"- **IVA Ecuador (15%):** ${valor_iva:,.2f}")

      fecha_hoy = datetime.now().strftime("%Y-%m-%d %H:%M")
      nuevo_registro = pd.DataFrame([{
          "Fecha": fecha_hoy,
          "Producto": nombre_producto,
          "Proveedor": proveedor,
          "Costo_Proveedor": round(costo_proveedor, 2),
          "Gasto_Fijo_Asignado": round(gasto_fijo_asignado, 2),
          "Costo_Real_Total": round(costo_real_unitario, 2),
          "Margen_Pct": round(margen_ganancia_pct, 2),
          "Ganancia_Neta_Libre": round(ganancia_neta_unitaria, 2),
          "Subtotal_Sin_IVA": round(precio_sin_iva, 2),
          "IVA_15_Pct": round(valor_iva, 2),
          "PVP_Final": round(precio_final_publico, 2),
      }])

      try:
        df_actual = cargar_datos()
        df_actualizado = pd.concat(
            [df_actual, nuevo_registro], ignore_index=True
        )
        conn.update(data=df_actualizado)
        st.toast("💾 Guardado permanentemente en la nube", icon="☁️")
      except Exception as e:
        st.error(f"No se pudo guardar en la nube: {e}")

with tab2:
  st.subheader("Comparativa de Proveedores")
  df_todos = cargar_datos()
  if df_todos.empty:
    st.info("Aún no tienes productos guardados en tu base de datos.")
  else:
    busqueda = st.text_input(
        "Escribe el nombre del producto a comparar:"
    ).strip()
    if busqueda:
      resultados = df_todos[
          df_todos["Producto"]
          .astype(str)
          .str.contains(busqueda, case=False, na=False)
      ].copy()

      if resultados.empty:
        st.warning(f"No se encontraron registros para '{busqueda}'.")
      else:
        resultados["Costo_Real_Total"] = pd.to_numeric(
            resultados["Costo_Real_Total"], errors="coerce"
        )
        resultados_ordenados = resultados.sort_values(
            by="Costo_Real_Total"
        ).reset_index(drop=True)
        mejor_prov = resultados_ordenados.at[0, "Proveedor"]
        mejor_costo = float(resultados_ordenados.at[0, "Costo_Real_Total"])
        mejor_pvp = float(resultados_ordenados.at[0, "PVP_Final"])

        st.success(
            f"🏆 MEJOR OPCIÓN: **{mejor_prov}** | Costo Real:"
            f" **${mejor_costo:.2f}** | PVP Final: **${mejor_pvp:.2f}**"
        )
        st.dataframe(
            resultados_ordenados[[
                "Proveedor",
                "Producto",
                "Costo_Proveedor",
                "Costo_Real_Total",
                "Ganancia_Neta_Libre",
                "PVP_Final",
            ]],
            width="stretch",
        )

with tab3:
  st.subheader("📊 Estudio de Mercado vs. Competencia")
  st.write(
      "Compara tus precios guardados frente a los almacenes de la competencia."
  )

  df_mercado = cargar_datos()
  if df_mercado.empty:
    st.info("Primero registra productos en la primera pestaña.")
  else:
    df_mercado["Costo_Real_Total"] = pd.to_numeric(
        df_mercado["Costo_Real_Total"], errors="coerce"
    )
    df_mercado["PVP_Final"] = pd.to_numeric(
        df_mercado["PVP_Final"], errors="coerce"
    )
    df_mercado = df_mercado.dropna(
        subset=["Costo_Real_Total", "PVP_Final"]
    ).reset_index(drop=True)

    opciones_prod = [
        f"{df_mercado.at[i, 'Producto']} (Prov:"
        f" {df_mercado.at[i, 'Proveedor']} | Tu PVP:"
        f" ${df_mercado.at[i, 'PVP_Final']:.2f})"
        for i in range(len(df_mercado))
    ]

    seleccion = st.selectbox("1. Elige tu producto:", opciones_prod)
    idx = opciones_prod.index(seleccion)
    mi_pvp = float(df_mercado.at[idx, "PVP_Final"])
    mi_costo = float(df_mercado.at[idx, "Costo_Real_Total"])

    c1, c2 = st.columns(2)
    with c1:
      comp_nombre = st.text_input("2. Nombre del Almacén Competidor:").strip()
    with c2:
      comp_precio = st.number_input(
          "3. Precio de la competencia ($):",
          min_value=0.01,
          format="%.2f",
          step=0.05,
      )

    if st.button("Analizar Mercado", type="primary"):
      if not comp_nombre:
        st.warning("⚠️ Escribe el nombre del almacén competidor.")
      else:
        dif = mi_pvp - comp_precio
        pct = (dif / comp_precio) * 100
        ganancia_igualando = (comp_precio / 1.15) - mi_costo

        st.markdown("---")
        k1, k2, k3 = st.columns(3)
        k1.metric("Tu PVP Actual", f"${mi_pvp:.2f}")
        k2.metric(f"PVP {comp_nombre}", f"${comp_precio:.2f}")
        k3.metric("Diferencia", f"${abs(dif):.2f}", delta=f"{pct:+.1f}%")

        if mi_pvp <= comp_precio:
          st.success(
              "🟢 **PRECIO COMPETITIVO:** Tu precio es igual o más bajo que"
              f" **{comp_nombre}**."
          )
        elif ganancia_igualando > 0:
          sugerido = max(comp_precio - 0.05, (mi_costo * 1.15) + 0.02)
          gan_sug = (sugerido / 1.15) - mi_costo
          st.warning(
              f"🟡 **ALERTA DE MARGEN:** Estás **${dif:.2f}** más caro que"
              f" **{comp_nombre}**. Puedes bajar tu PVP a **${sugerido:.2f}**"
              f" y aún ganar **${gan_sug:.2f}** netos."
          )
        else:
          st.error(
              "🔴 **PELIGRO DE PÉRDIDA:** Si igualas el precio de"
              f" **{comp_nombre}** (${comp_precio:.2f}) perderías"
              f" **${abs(ganancia_igualando):.2f}** por unidad."
          )

with tab4:
  st.subheader("Base de Datos Permanente en la Nube")
  df_bd = cargar_datos()
  if df_bd.empty:
    st.info("No hay registros guardados todavía.")
  else:
    st.dataframe(df_bd, width="stretch")
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
      df_bd.to_excel(writer, index=False, sheet_name="Proveedores")
    st.download_button(
        label="📥 Descargar Copia en Excel (.xlsx)",
        data=buffer.getvalue(),
        file_name="base_datos_proveedores_novedades_tino.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    )

