import os
from datetime import date, datetime, time, timedelta, timezone

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Mi Rutina Diaria", page_icon="✅")

# ============================================================ AJUSTES (puedes cambiarlos)
ARCHIVO = "rutina.csv"
META_AHORRO = 100        # pesos por día
META_SUENO = 7           # horas de sueño
META_COMIDAS = 5         # comidas al día
MIN_ESTUDIO = 30         # minutos de estudio para contar el hábito
MIN_EMPREND = 30         # minutos de emprendimiento para contar el hábito
DIA_BUENO = 8            # de 10 hábitos: con 8 o más cuenta para tu racha

FIN_2027 = date(2027, 12, 31)
INICIO_2027 = date(2027, 1, 1)
INICIO_CONTEO = date(2026, 12, 15)   # el conteo de 382 días empieza el 15 dic 2026 y termina el 31 dic 2027

# Frases de motivación: una distinta cada día (puedes agregar o cambiar las tuyas)
FRASES = [
    "Hoy suma evidencia a tu favor. Un paso pequeño también es avance.",
    "No tienes que hacerlo perfecto, solo tienes que hacerlo hoy.",
    "La constancia vence al talento cuando el talento no es constante.",
    "Cada hábito cumplido es un voto por la persona que quieres ser.",
    "Si hoy no fue tu mejor día, que sea al menos un día registrado.",
    "Pequeñas acciones diarias construyen grandes resultados.",
    "Tu futuro se está construyendo con lo que haces hoy.",
    "Descansar no es rendirse. Vuelve mañana con más fuerza.",
    "Dios, disciplina y paciencia: lo demás llega solo.",
    "Un día a la vez, una meta a la vez.",
]

TIPOS_COMIDA = ["Desayuno", "Licuado", "Snack", "Jugo", "Comida", "Cena"]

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

COLUMNAS = [
    "fecha",
    "hora_levantar", "nota_levantar",
    "dientes_am", "dientes_pm", "nota_dientes",
    "medito", "min_meditar", "nota_meditar",
    "ejercicio", "tipo_ejercicio", "min_ejercicio", "nota_ejercicio",
    "comidas_tipos", "n_comidas", "nota_comidas",
    "leyo", "paginas", "nota_lectura",
    "ahorro_mxn", "nota_ahorro",
    "min_estudio", "nota_estudio",
    "min_emprend", "nota_emprend",
    "ingles", "aprendi_ingles",
    "hora_dormir", "horas_sueno", "nota_sueno",
    "cumplidos",
]
BOOLEANAS = ["dientes_am", "dientes_pm", "medito", "ejercicio", "leyo", "ingles"]
NUMEROS = ["min_meditar", "min_ejercicio", "n_comidas", "paginas", "ahorro_mxn",
           "min_estudio", "min_emprend", "horas_sueno", "cumplidos"]
TEXTOS = ["hora_levantar", "nota_levantar", "nota_dientes", "nota_meditar", "tipo_ejercicio",
          "nota_ejercicio", "comidas_tipos", "nota_comidas", "nota_lectura", "nota_ahorro",
          "nota_estudio", "nota_emprend", "aprendi_ingles", "hora_dormir", "nota_sueno"]


# ============================================================ FUNCIONES
def hoy_mexico():
    return datetime.now(timezone(timedelta(hours=-6))).date()


def a_bool(x):
    return str(x).strip().lower() in ("true", "1", "1.0", "si", "sí")


def limpiar(df):
    """Deja la tabla con todas las columnas y los tipos correctos."""
    d = df.copy()
    for c in COLUMNAS:
        if c not in d.columns:
            d[c] = None
    d = d[COLUMNAS]
    for c in BOOLEANAS:
        d[c] = d[c].map(a_bool)
    for c in NUMEROS:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    for c in TEXTOS:
        d[c] = d[c].fillna("").astype(str).replace("nan", "")
    d["fecha"] = d["fecha"].astype(str)
    return d.drop_duplicates(subset="fecha", keep="last").sort_values("fecha").reset_index(drop=True)


def cargar():
    if os.path.exists(ARCHIVO):
        try:
            return limpiar(pd.read_csv(ARCHIVO))
        except Exception:
            pass
    return limpiar(pd.DataFrame(columns=COLUMNAS))


def guardar(df):
    try:
        df.to_csv(ARCHIVO, index=False)
    except OSError:
        st.warning("No se pudo guardar en el servidor. Descarga tu respaldo.")


def horas_dormidas(hora_dormir, hora_levantar):
    """Horas entre que te acostaste y te levantaste (cruza la medianoche)."""
    a = hora_dormir.hour * 60 + hora_dormir.minute
    b = hora_levantar.hour * 60 + hora_levantar.minute
    return round(((b - a) % (24 * 60)) / 60, 1)


def racha(df):
    """Días seguidos (hasta hoy o ayer) con DIA_BUENO hábitos o más."""
    if df.empty:
        return 0
    buenos = set(pd.to_datetime(df.loc[df["cumplidos"] >= DIA_BUENO, "fecha"]).dt.date)
    dia = hoy_mexico()
    if dia not in buenos:
        dia = dia - timedelta(days=1)
    n = 0
    while dia in buenos:
        n += 1
        dia -= timedelta(days=1)
    return n


def conteo_dias(df, hoy):
    """Días registrados / sin registrar / por vivir dentro del periodo de 382 días."""
    total = (FIN_2027 - INICIO_CONTEO).days + 1
    transcurridos = min(max((hoy - INICIO_CONTEO).days + 1, 0), total)
    fechas = pd.to_datetime(df["fecha"]).dt.date if not df.empty else []
    registrados = len({f for f in fechas if INICIO_CONTEO <= f <= min(hoy, FIN_2027)})
    return total, transcurridos, registrados, max(transcurridos - registrados, 0), total - transcurridos


def calendario(d):
    """Todos los días desde el primer registro hasta hoy (para ver los días sin registro)."""
    ini = pd.to_datetime(d["fecha"]).min()
    fin = max(pd.to_datetime(d["fecha"]).max(), pd.Timestamp(hoy_mexico()))
    return pd.date_range(ini, fin)


def serie(d, col, vacio=0.0):
    """Serie por día. Los días sin registro valen 'vacio' (0 = atraso)."""
    s = d.copy()
    s["fecha"] = pd.to_datetime(s["fecha"])
    return s.set_index("fecha")[col].astype(float).reindex(calendario(d)).fillna(vacio)


def hora_decimal(texto):
    try:
        h, m = str(texto).split(":")
        return int(h) + int(m) / 60
    except Exception:
        return None


def a_hora(texto, defecto):
    try:
        h, m = str(texto).split(":")
        return time(int(h), int(m))
    except Exception:
        return defecto


# ============================================================ PÁGINA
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

# Frase del día (cambia cada día)
frase = FRASES[hoy_mexico().toordinal() % len(FRASES)]
st.markdown(
    f"<div style='text-align:center; font-style:italic; font-size:1.1rem; padding:12px; "
    f"border-radius:12px; background:rgba(42,157,143,0.12);'>💬 {frase}</div>",
    unsafe_allow_html=True,
)

# Cuenta regresiva para que termine 2027
hoy = hoy_mexico()
if hoy < INICIO_2027:
    cr1, cr2 = st.columns(2)
    cr1.metric("⏳ Para que empiece 2027", f"{(INICIO_2027 - hoy).days} días")
    cr2.metric("🏁 Para que termine 2027", f"{(FIN_2027 - hoy).days} días")
elif hoy <= FIN_2027:
    dias_faltan = (FIN_2027 - hoy).days
    dias_totales = (FIN_2027 - INICIO_2027).days + 1
    st.metric("⏳ Días para que termine 2027", f"{dias_faltan} días")
    st.progress((dias_totales - dias_faltan) / dias_totales,
                text=f"Ya pasó el {(dias_totales - dias_faltan) / dias_totales:.0%} del año")
else:
    st.success("🎉 ¡2027 terminó! Mira todo lo que lograste.")

# Días que sí registré, contra el total de 382 días
total_dias, transcurridos, registrados, sin_registrar, por_vivir = conteo_dias(df, hoy)
st.metric(f"📝 Días que sí registré (de {total_dias} días)", f"{registrados} de {total_dias}")
st.progress(registrados / total_dias, text=f"{registrados / total_dias:.0%} de los {total_dias} días registrado")

if st.session_state.aviso:
    st.success(st.session_state.aviso)
    st.session_state.aviso = None

tab_reg, tab_av, tab_notas = st.tabs(["📝 Registro del día", "📈 Mis avances", "🗒️ Mis notas"])

# ------------------------------------------------------------ REGISTRO
with tab_reg:
    fecha = st.date_input("Día a registrar", value=hoy_mexico(), format="DD/MM/YYYY")
    fecha_txt = str(fecha)
    previo = df[df["fecha"] == fecha_txt]
    p = previo.iloc[0] if not previo.empty else None

    def valor(col, defecto):
        return defecto if p is None else p[col]

    ejercicio_hoy = RUTINA[fecha.weekday()]
    st.info(f"Hoy ({DIAS[fecha.weekday()]}) te toca: **{ejercicio_hoy}**")

    with st.form(f"form_{fecha_txt}"):
        st.subheader("🌅 Levantarme")
        hora_levantar = st.time_input("¿A qué hora me levanté?",
                                      value=a_hora(valor("hora_levantar", "06:30"), time(6, 30)))
        nota_levantar = st.text_input("Nota (levantarme)", value=str(valor("nota_levantar", "")))

        st.subheader("🪥 Dientes")
        dientes_am = st.checkbox("Me lavé los dientes en la mañana", value=bool(valor("dientes_am", False)))
        dientes_pm = st.checkbox("Me lavé los dientes en la noche", value=bool(valor("dientes_pm", False)))
        nota_dientes = st.text_input("Nota (dientes)", value=str(valor("nota_dientes", "")))

        st.subheader("🧘 Meditar")
        medito = st.checkbox("Medité", value=bool(valor("medito", False)))
        min_meditar = st.number_input("¿Cuántos minutos medité?", min_value=0, step=5,
                                      value=int(valor("min_meditar", 0)))
        nota_meditar = st.text_input("Nota (meditar)", value=str(valor("nota_meditar", "")))

        st.subheader("💪 Ejercicio")
        ejercicio = st.checkbox("Hice ejercicio", value=bool(valor("ejercicio", False)))
        tipo_ejercicio = st.text_input("¿Qué ejercicio hice?",
                                       value=str(valor("tipo_ejercicio", "") or ejercicio_hoy))
        min_ejercicio = st.number_input("¿Cuántos minutos de ejercicio?", min_value=0, step=5,
                                        value=int(valor("min_ejercicio", 0)))
        nota_ejercicio = st.text_input("Nota (ejercicio)", value=str(valor("nota_ejercicio", "")))

        st.subheader("🍽️ Comidas")
        previas = [x for x in str(valor("comidas_tipos", "")).split("|") if x in TIPOS_COMIDA]
        comidas_tipos = st.multiselect(f"¿Qué comí hoy? (meta: {META_COMIDAS})", TIPOS_COMIDA, default=previas)
        nota_comidas = st.text_input("Nota (comidas)", value=str(valor("nota_comidas", "")))

        st.subheader("📚 Lectura")
        leyo = st.checkbox("Leí mi libro", value=bool(valor("leyo", False)))
        paginas = st.number_input("¿Cuántas páginas leí?", min_value=0, step=1, value=int(valor("paginas", 0)))
        nota_lectura = st.text_input("Nota (lectura)", value=str(valor("nota_lectura", "")))

        st.subheader("💰 Ahorro")
        ahorro_mxn = st.number_input(f"¿Cuánto ahorré hoy? (meta: ${META_AHORRO})", min_value=0, step=10,
                                     value=int(valor("ahorro_mxn", 0)))
        nota_ahorro = st.text_input("Nota (ahorro)", value=str(valor("nota_ahorro", "")))

        st.subheader("🎓 Estudio")
        min_estudio = st.number_input("¿Cuántos minutos estudié?", min_value=0, step=5,
                                      value=int(valor("min_estudio", 0)))
        nota_estudio = st.text_input("Nota (estudio)", value=str(valor("nota_estudio", "")))

        st.subheader("🚀 Emprendimiento")
        min_emprend = st.number_input("¿Cuántos minutos le dediqué a mi negocio?", min_value=0, step=5,
                                      value=int(valor("min_emprend", 0)))
        nota_emprend = st.text_input("Nota (emprendimiento)", value=str(valor("nota_emprend", "")))

        st.subheader("🇬🇧 Inglés")
        ingles = st.checkbox("Estudié inglés", value=bool(valor("ingles", False)))
        aprendi_ingles = st.text_area("¿Qué aprendí? (palabras, frases, reglas...)",
                                      value=str(valor("aprendi_ingles", "")))

        st.subheader("🌙 Sueño")
        hora_dormir = st.time_input("¿A qué hora me dormí anoche?",
                                    value=a_hora(valor("hora_dormir", "23:00"), time(23, 0)))
        nota_sueno = st.text_input("Nota (sueño)", value=str(valor("nota_sueno", "")))

        enviado = st.form_submit_button("Guardar mi día", type="primary")

    if enviado:
        horas = horas_dormidas(hora_dormir, hora_levantar)
        cumplidos = (
            int(ejercicio)
            + int(dientes_am and dientes_pm)
            + int(medito)
            + int(len(comidas_tipos) >= META_COMIDAS)
            + int(leyo)
            + int(ahorro_mxn >= META_AHORRO)
            + int(min_estudio >= MIN_ESTUDIO)
            + int(min_emprend >= MIN_EMPREND)
            + int(ingles)
            + int(horas >= META_SUENO)
        )
        fila = {
            "fecha": fecha_txt,
            "hora_levantar": hora_levantar.strftime("%H:%M"), "nota_levantar": nota_levantar,
            "dientes_am": dientes_am, "dientes_pm": dientes_pm, "nota_dientes": nota_dientes,
            "medito": medito, "min_meditar": min_meditar if medito else 0, "nota_meditar": nota_meditar,
            "ejercicio": ejercicio, "tipo_ejercicio": tipo_ejercicio,
            "min_ejercicio": min_ejercicio if ejercicio else 0, "nota_ejercicio": nota_ejercicio,
            "comidas_tipos": "|".join(comidas_tipos), "n_comidas": len(comidas_tipos),
            "nota_comidas": nota_comidas,
            "leyo": leyo, "paginas": paginas if leyo else 0, "nota_lectura": nota_lectura,
            "ahorro_mxn": ahorro_mxn, "nota_ahorro": nota_ahorro,
            "min_estudio": min_estudio, "nota_estudio": nota_estudio,
            "min_emprend": min_emprend, "nota_emprend": nota_emprend,
            "ingles": ingles, "aprendi_ingles": aprendi_ingles,
            "hora_dormir": hora_dormir.strftime("%H:%M"), "horas_sueno": horas, "nota_sueno": nota_sueno,
            "cumplidos": cumplidos,
        }
        resto = df[df["fecha"] != fecha_txt]
        unido = pd.DataFrame([fila]) if resto.empty else pd.concat([resto, pd.DataFrame([fila])], ignore_index=True)
        st.session_state.df = limpiar(unido)
        guardar(st.session_state.df)
        st.session_state.aviso = f"Guardado: {cumplidos} de 10 hábitos. Dormiste {horas} horas."
        st.rerun()

# ------------------------------------------------------------ AVANCES
with tab_av:
    # ---- Días registrados contra días sin registrar (de INICIO_CONTEO al 31 de dic de 2027)
    total_dias, transcurridos, registrados, sin_registrar, por_vivir = conteo_dias(df, hoy)

    st.subheader(f"📅 Mis registros ({total_dias} días en total)")
    r1, r2, r3 = st.columns(3)
    r1.metric("✅ Días registrados", registrados)
    r2.metric("❌ Días sin registrar", sin_registrar)
    r3.metric("⏳ Días por vivir", por_vivir)
    if transcurridos > 0:
        st.progress(registrados / transcurridos,
                    text=f"Has registrado el {registrados / transcurridos:.0%} de los días que ya pasaron")
    st.bar_chart(pd.DataFrame({"Días": [registrados, sin_registrar, por_vivir]},
                              index=["Registrados", "Sin registrar", "Por vivir"]))
    st.divider()

    if df.empty:
        st.write("Aún no hay registros. Guarda tu primer día en la pestaña Registro.")
    else:
        d = df
        dias_cal = len(calendario(d))

        c1, c2, c3 = st.columns(3)
        c1.metric("Racha actual", f"{racha(d)} d")
        c2.metric("Días registrados", len(d))
        c3.metric("Días sin registrar", dias_cal - len(d))

        st.subheader("Total de cada hábito")
        a1, a2, a3 = st.columns(3)
        a1.metric("Ejercicio", f"{int(d['ejercicio'].sum())} días", f"{int(d['min_ejercicio'].sum())} min")
        a2.metric("Meditar", f"{int(d['medito'].sum())} días", f"{int(d['min_meditar'].sum())} min")
        a3.metric("Estudio", f"{int((d['min_estudio'] >= MIN_ESTUDIO).sum())} días",
                  f"{int(d['min_estudio'].sum())} min")
        b1, b2, b3 = st.columns(3)
        b1.metric("Emprendimiento", f"{int((d['min_emprend'] >= MIN_EMPREND).sum())} días",
                  f"{int(d['min_emprend'].sum())} min")
        b2.metric("Lectura", f"{int(d['leyo'].sum())} días", f"{int(d['paginas'].sum())} págs")
        b3.metric("Dientes completos", f"{int((d['dientes_am'] & d['dientes_pm']).sum())} días")
        st.metric("Inglés", f"{int(d['ingles'].sum())} días")
        e1, e2, e3 = st.columns(3)
        e1.metric("Comidas", f"{int(d['n_comidas'].sum())} en total")
        e2.metric("Ahorro acumulado", f"${int(d['ahorro_mxn'].sum()):,}")
        e3.metric("Sueño promedio", f"{d['horas_sueno'].mean():.1f} h")

        st.caption("En las gráficas, un día sin registro cuenta como 0: así ves tus atrasos.")

        st.subheader("Hábitos cumplidos por día (de 10)")
        st.bar_chart(serie(d, "cumplidos"))

        st.subheader("💪 Ejercicio (minutos)")
        st.bar_chart(serie(d, "min_ejercicio"))

        st.subheader("🧘 Meditar (minutos)")
        st.bar_chart(serie(d, "min_meditar"))

        st.subheader("🎓 Estudio (minutos)")
        st.bar_chart(serie(d, "min_estudio"))

        st.subheader("🚀 Emprendimiento (minutos)")
        st.bar_chart(serie(d, "min_emprend"))

        st.subheader("🇬🇧 Inglés (1 = estudié ese día)")
        st.bar_chart(serie(d, "ingles"))

        st.subheader("📚 Lectura (páginas)")
        st.bar_chart(serie(d, "paginas"))

        st.subheader("🍽️ Comidas por día")
        st.bar_chart(serie(d, "n_comidas"))

        st.subheader("💰 Ahorro acumulado contra la meta")
        real = serie(d, "ahorro_mxn").cumsum()
        meta = pd.Series(range(1, len(real) + 1), index=real.index) * META_AHORRO
        st.line_chart(pd.DataFrame({"Ahorro real": real, "Meta": meta}))
        falta = int(meta.iloc[-1] - real.iloc[-1])
        if falta > 0:
            st.warning(f"Te faltan ${falta:,} para ir al día con tu meta de ${META_AHORRO} diarios.")
        else:
            st.success(f"Vas al día. Llevas ${-falta:,} de ventaja sobre tu meta.")

        st.subheader("🌙 Horas de sueño")
        st.line_chart(serie(d, "horas_sueno", vacio=float("nan")))
        st.caption(f"Tu meta es dormir {META_SUENO} horas o más.")

        st.subheader("🌅 Hora a la que me levanto")
        levantar = d.copy()
        levantar["fecha"] = pd.to_datetime(levantar["fecha"])
        levantar["hora"] = levantar["hora_levantar"].map(hora_decimal)
        st.line_chart(levantar.set_index("fecha")["hora"])
        st.caption("6.5 significa 6:30 a. m.")

# ------------------------------------------------------------ NOTAS
with tab_notas:
    if df.empty:
        st.write("Aún no hay notas.")
    else:
        notas = df[["fecha", "nota_levantar", "nota_dientes", "nota_meditar", "nota_ejercicio",
                    "nota_comidas", "nota_lectura", "nota_ahorro", "nota_estudio",
                    "nota_emprend", "aprendi_ingles", "nota_sueno"]].copy()
        notas.columns = ["Fecha", "Levantarme", "Dientes", "Meditar", "Ejercicio", "Comidas",
                         "Lectura", "Ahorro", "Estudio", "Emprendimiento", "Inglés (lo que aprendí)", "Sueño"]
        notas["Fecha"] = pd.to_datetime(notas["Fecha"]).dt.strftime("%d/%m/%Y")
        st.dataframe(notas.iloc[::-1], hide_index=True)

# ------------------------------------------------------------ RESPALDO
with st.sidebar:
    st.header("Respaldo")
    st.caption("Los datos pueden perderse si la app se reinicia. Descarga tu respaldo cada semana.")
    st.download_button("Descargar respaldo (CSV)", data=df.to_csv(index=False).encode("utf-8"),
                       file_name="mi_rutina.csv", mime="text/csv")
    subido = st.file_uploader("Restaurar respaldo", type="csv")
    if subido is not None and st.button("Restaurar"):
        try:
            st.session_state.df = limpiar(pd.read_csv(subido))
            guardar(st.session_state.df)
            st.session_state.aviso = "Respaldo restaurado."
            st.rerun()
        except Exception:
            st.error("No pude leer ese archivo.")
