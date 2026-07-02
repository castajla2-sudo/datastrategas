import streamlit as st
import pandas as pd
import time
import re

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from webdriver_manager.chrome import ChromeDriverManager


def limpiar_unicode(texto):
    if not isinstance(texto, str):
        return texto
    texto = re.sub(r'[\U0001F600-\U0001F64F]', '', texto)
    texto = re.sub(r'[\U0001F300-\U0001F5FF]', '', texto)
    texto = re.sub(r'[\U0001F680-\U0001F6FF]', '', texto)
    texto = re.sub(r'[\U0001F700-\U0001F77F]', '', texto)
    texto = re.sub(r'[\uE000-\uF8FF]', '', texto)
    texto = re.sub(r'[\U000F0000-\U000FFFFD]', '', texto)
    texto = re.sub(r'[\U00100000-\U0010FFFD]', '', texto)
    return texto.strip()


def crear_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def obtener_empresas(keyword):
    driver = crear_driver()
    driver.get("https://siem.economia.gob.mx/ui/pubconsultaestablecimientos")
    time.sleep(5)

    for b in driver.find_elements(By.TAG_NAME, "button"):
        if "acuerdo" in b.text.lower():
            b.click()
            break

    time.sleep(5)

    driver.execute_script(f"""
    let input = document.querySelector('input[placeholder="Nombre Comercial"]');
    if(input){{
        input.value = "{keyword}";
        input.dispatchEvent(new Event('input', {{bubbles:true}}));
    }}
    """)

    time.sleep(3)

    driver.execute_script("""
    document.querySelectorAll('button').forEach(function(b){
        if(b.innerText.toLowerCase().includes('buscar')){
            b.click();
        }
    });
    """)

    time.sleep(10)

    texto = driver.execute_script("return document.body.innerText;")
    driver.quit()

    empresas = []

    for l in texto.split("\n"):
        l = limpiar_unicode(l.strip())
        if len(l) > 5 and keyword.lower() in l.lower():
            empresas.append(l)

    return list(set(empresas))


def enriquecer_empresa(nombre):
    driver = crear_driver()

    telefono = ""
    web = ""
    direccion = ""

    try:
        url_maps = "https://www.google.com/maps/search/" + nombre.replace(" ", "+")
        driver.get(url_maps)
        time.sleep(6)

        texto_maps = driver.find_element(By.TAG_NAME, "body").text

        for linea in texto_maps.split("\n"):
            linea = limpiar_unicode(linea)
            l = linea.lower()
            if any(c.isdigit() for c in linea) and 7 <= len(linea) <= 20:
                telefono = linea
            if "calle" in l or "col" in l:
                direccion = linea
    except:
        pass

    try:
        url_busqueda = "https://www.google.com/search?q=" + nombre.replace(" ", "+")
        driver.get(url_busqueda)
        time.sleep(5)

        texto = driver.find_element(By.TAG_NAME, "body").text

        for linea in texto.split("\n"):
            linea = limpiar_unicode(linea)
            if ".com" in linea or ".mx" in linea:
                web = linea
    except:
        pass

    driver.quit()

    if direccion == "":
        direccion = "https://www.google.com/search?q=" + nombre.replace(" ", "+")

    return {
        "Empresa": limpiar_unicode(nombre),
        "Teléfono": limpiar_unicode(telefono),
        "Web": limpiar_unicode(web),
        "Dirección": limpiar_unicode(direccion)
    }


st.set_page_config(page_title="DataEstrategas Lead Generator", page_icon="📊", layout="wide")

# 🔒 Ocultar barra de herramientas (incluye botón Deploy)
st.markdown(
    """
    <style>
    [data-testid="stToolbar"] {display: none !important;}
    [data-testid="stDecoration"] {display: none !important;}
    [data-testid="stStatusWidget"] {display: none !important;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <style>
    html, body, [class^="css"] {
        font-family: "Poppins", sans-serif;
        background-color: #ffffff;
        color: #0F172A;
    }
    .stButton>button {
        background-color: #38BDF8;
        color: #0F172A;
        border-radius: 8px;
        border: none;
        padding: 0.6rem 1.4rem;
        font-weight: 600;
    }
    .stButton>button:hover {
        background-color: #0ea5e9;
        color: #ffffff;
    }
    .stTextInput>div>div>input {
        border-radius: 6px;
        border: 1px solid #38BDF8;
        background-color: #ffffff;
        color: #0F172A;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

col_logo, col_title = st.columns([1, 3])

with col_logo:
    st.image("logo_datastrategas.png", width=180)

with col_title:
    st.markdown(
        "<h1 style='margin-bottom:0.2rem;color:#0F172A;font-family:Poppins;'>DataEstrategas Lead Generator PRO</h1>",
        unsafe_allow_html=True,
    )

keyword = st.text_input("Palabra clave", "HIELO")

if st.button("Generar Leads"):

    st.info("Extrayendo empresas (SIEM)...")
    empresas = obtener_empresas(keyword)

    st.success(f"{len(empresas)} empresas encontradas")

    resultados = []

    st.info("Enriqueciendo datos...")

    for e in empresas[:8]:
        resultados.append(enriquecer_empresa(e))

    df = pd.DataFrame(resultados)

    st.dataframe(df)

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "📥 Descargar Excel",
        data=csv,
        file_name="leads_pro.csv",
        mime="text/csv"
    )
