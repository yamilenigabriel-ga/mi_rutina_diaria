import os
from datetime import datetime, time, timedelta, timezone

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Mi Rutina Diaria", page_icon="✅")

# ------------------------------------------------------------ AJUSTES (puedes cambiarlos)
ARCHIVO = "rutina.csv"
META_SUENO = 7          # horas de sueño que quieres dormir
DIA_BUENO = 5           # de 7 hábitos: con 5 o más cuenta para tu racha

# Qué ejercicio te toca cada día (cámbialo por el tuyo)
RUTINA = {
    0: "Piernas",
    1: "Brazos y espalda",
    2: "Cardio",
    3: "Abdomen",
    4: "Cuerpo completo",
    5: "Caminata larga",
    6: "Descanso activo (estiramiento)",
}
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
COLUMNAS = ["fecha", "hora_levantar", "ejercicio", "tipo_ejercicio", "dientes_am",
            "dientes_pm", "leyo", "paginas", "ahorro", "medito", "comidas",
            "hora_dormir", "horas_sueno", "cumplidos"]


# ------------------------------------------------------------ FUNCIONES
def hoy_mexico():
    return datetime.now(timezone(timedelta(hours=-6))).date()


def cargar():
    if os.path.exists(ARCHIVO):
        try:
            return pd.read_csv(ARCHIVO)
        except Exception:
            pass
    return pd.DataFrame(columns=COLUMNAS)


def guardar(df):
    try:
        df.to_csv(ARCHIVO, index=False)
    except OSError:
        st.warning("No se pudo guardar en el servidor. Descarga tu respaldo.")


def horas_dormidas(hora_dormir, hora_levantar):
    """Horas entre que te acostaste y te levantaste (cruza la medianoche)."""
    a = hora_dormir.hour * 60 + hora_dormir.minute
    b = hora_levantar.hour * 60 + hora_levantar.minute
    minutos = (b - a) % (24 * 60)
    return round(minutos / 60, 1)


def racha(df):
    """Días seguidos (hasta hoy o ayer) con DIA_BUENO hábitos o más."""
    if df.empty:
        return 0
    buenos = set(pd.to_datetime(df.loc[df["cumplidos"] >= DIA_BUENO, "fecha"]).dt.date)
    dia = hoy_mexico()
    if dia not in buenos:
        dia = dia - timedelta(days=1)
    contador = 0
    while dia in buenos:
        contador += 1
        dia = dia - timedelta(days=1)
    return contador


# ------------------------------------------------------------ PÁGINA
if "df" not in st.session_state:
    st.session_state.df = cargar()
if "aviso" not in st.session_state:
    st.session_state.aviso = None

df = st.session_state.df

st.markdown(
    "<h1 style='text-align:center;'>✅ Mi Rutina Diaria</h1>"
    "<p style='text-align:center; opacity:0.7;'>Cada hábito cumplido suma evidencia a tu favor.</p>",
    unsafe_allow_html=True,
)

if st.session_state.aviso:
    st.success(st.session_state.aviso)
    st.session_state.aviso = None

fecha = st.date_input("Día a registrar", value=hoy_mexico(), format="DD/MM/YYYY")
fecha_txt = str(fecha)

# Si ese día ya tiene registro, lo mostramos para poder corregirlo
previo = df[df["fecha"] == fecha_txt]
p = previo.iloc[0] if not previo.empty else None


def valor(col, defecto):
    if p is None or pd.isna(p[col]):
        return defecto
    return p[col]


def a_hora(texto, defecto):
    try:
        h, m = str(texto).split(":")
        return time(int(h), int(m))
    except Exception:
        return defecto


ejercicio_hoy = RUTINA[fecha.weekday()]
st.info(f"Hoy ({DIAS[fecha.weekday()]}) te toca: **{ejercicio_hoy}**")

with st.form(f"form_{fecha_txt}"):
    st.subheader("🌅 Mañana")
    hora_levantar = st.time_input("¿A qué hora me levanté?",
                                  value=a_hora(valor("hora_levantar", "06:30"), time(6, 30)))
    dientes_am = st.checkbox("Me lavé los dientes en la mañana", value=bool(valor("dientes_am", False)))
    medito = st.checkbox("Medité al levantarme", value=bool(valor("medito", False)))

    st.subheader("💪 Cuerpo")
    ejercicio = st.checkbox("Hice ejercicio", value=bool(valor("ejercicio", False)))
    tipo = st.text_input("¿Qué ejercicio hice?", value=str(valor("tipo_ejercicio", ejercicio_hoy)))
    comidas = st.slider("Comidas que hice hoy (meta: 5)", 0, 5, int(valor("comidas", 0)))

    st.subheader("📚 Mente y dinero")
    leyo = st.checkbox("Leí mi libro", value=bool(valor("leyo", False)))
    paginas = st.number_input("¿Cuántas páginas leí?", min_value=0, step=1, value=int(valor("paginas", 0)))
    ahorro = st.checkbox("Ahorré mi dinero de hoy", value=bool(valor("ahorro", False)))

    st.subheader("🌙 Noche")
    dientes_pm = st.checkbox("Me lavé los dientes en la noche", value=bool(valor("dientes_pm", False)))
    hora_dormir = st.time_input("¿A qué hora me dormí anoche?",
                                value=a_hora(valor("hora_dormir", "23:00"), time(23, 0)))

    enviado = st.form_submit_button("Guardar mi día", type="primary")

if enviado:
    horas = horas_dormidas(hora_dormir, hora_levantar)
    cumplidos = (
        int(ejercicio)
        + int(dientes_am and dientes_pm)
        + int(leyo)
        + int(ahorro)
        + int(medito)
        + int(comidas == 5)
        + int(horas >= META_SUENO)
    )
    fila = {
        "fecha": fecha_txt,
        "hora_levantar": hora_levantar.strftime("%H:%M"),
        "ejercicio": ejercicio,
        "tipo_ejercicio": tipo,
        "dientes_am": dientes_am,
        "dientes_pm": dientes_pm,
        "leyo": leyo,
        "paginas": paginas if leyo else 0,
        "ahorro": ahorro,
        "medito": medito,
        "comidas": comidas,
        "hora_dormir": hora_dormir.strftime("%H:%M"),
        "horas_sueno": horas,
        "cumplidos": cumplidos,
    }
    resto = df[df["fecha"] != fecha_txt]
    nuevo = pd.DataFrame([fila]) if resto.empty else pd.concat([resto, pd.DataFrame([fila])], ignore_index=True)
    nuevo = nuevo.sort_values("fecha").reset_index(drop=True)
    st.session_state.df = nuevo
    guardar(nuevo)
    st.session_state.aviso = f"Guardado: {cumplidos} de 7 hábitos. Dormiste {horas} horas."
    st.rerun()

# ------------------------------------------------------------ AVANCES
st.divider()
st.header("📈 Mis avances")

if df.empty:
    st.write("Aún no hay registros. Guarda tu primer día arriba.")
else:
    d = df.copy()
    d["fecha"] = pd.to_datetime(d["fecha"])
    d = d.sort_values("fecha")

    c1, c2, c3 = st.columns(3)
    c1.metric("Días registrados", len(d))
    c2.metric("Racha actual", f"{racha(df)} d")
    c3.metric("Páginas leídas", int(d["paginas"].sum()))

    st.subheader("Hábitos cumplidos por día (de 7)")
    st.bar_chart(d.set_index("fecha")["cumplidos"])

    st.subheader("Horas de sueño")
    st.line_chart(d.set_index("fecha")["horas_sueno"])
    st.caption(f"Tu meta es dormir {META_SUENO} horas o más.")

    st.subheader("Hora a la que me levanto")
    st.dataframe(d[["fecha", "hora_levantar", "hora_dormir", "horas_sueno"]].assign(
        fecha=d["fecha"].dt.strftime("%d/%m/%Y")), hide_index=True)

    st.subheader("Mis registros")
    ver = d.copy()
    ver["fecha"] = ver["fecha"].dt.strftime("%d/%m/%Y")
    st.dataframe(ver, hide_index=True)

# ------------------------------------------------------------ RESPALDO
with st.sidebar:
    st.header("Respaldo")
    st.caption("Los datos pueden perderse si la app se reinicia. Descarga tu respaldo cada semana.")
    st.download_button("Descargar respaldo (CSV)",
                       data=df.to_csv(index=False).encode("utf-8"),
                       file_name="mi_rutina.csv", mime="text/csv")
    subido = st.file_uploader("Restaurar respaldo", type="csv")
    if subido is not None and st.button("Restaurar"):
        try:
            nuevo = pd.read_csv(subido)
            st.session_state.df = nuevo[COLUMNAS]
            guardar(st.session_state.df)
            st.session_state.aviso = "Respaldo restaurado."
            st.rerun()
        except Exception:
            st.error("No pude leer ese archivo.")
