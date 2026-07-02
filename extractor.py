import streamlit as st
import pandas as pd
import time
import io
import re
from concurrent.futures import ThreadPoolExecutor
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# =====================================================================
# CORE ENGINE: CONFIGURACIÓN OPTIMIZADA DEL NAVEGADOR
# =====================================================================
def crear_driver():
    options = Options()
    options.add_argument("--headless=new")  # Ejecución invisible e independiente por hilo
    options.add_argument("--window-size=1200,800")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--blink-settings=imagesEnabled=false")  # Bloquea imágenes para duplicar velocidad
    return webdriver.Chrome(options=options)

# =====================================================================
# QA SANITIZER: BLINDAJE CONTRA CARACTERES INVISIBLES DE GOOGLE
# =====================================================================
def limpiar_texto_unicode(texto):
    if not isinstance(texto, str):
        return texto
    # Borra caracteres ocultos del rango privado de iconos de Google (\ue000-\uf8ff)
    texto = re.sub(r'[\uE000-\uF8FF]', '', texto)
    return texto.strip()

# =====================================================================
# STAGE 1: SCRAPER SIEM (EXTRACCIÓN DINÁMICA DE EMPRESAS)
# =====================================================================
def obtener_empresas_siem(keyword):
    driver = crear_driver()
    empresas = []
    
    try:
        url = "https://siem.economia.gob.mx/ui/pubconsultaestablecimientos"
        driver.get(url)
        wait = WebDriverWait(driver, 15)

        # Espera a que cargue algún botón (en vez de solo sleep)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "button")))

        # Cierre forzado del Pop-up legal
        botones = driver.find_elements(By.TAG_NAME, "button")
        for b in botones:
            if "acuerdo" in b.text.lower():
                driver.execute_script("arguments[0].click();", b)
                break
        time.sleep(1)

        # Inyección reactiva simulando el envío del formulario del portal
        driver.execute_script(f"""
            let input = document.querySelector('input[placeholder="Nombre Comercial"]');
            if (input) {{
                input.value = "{keyword}";
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
            }}
        """)
        time.sleep(1)

        # Ejecución del botón Buscar vía JavaScript nativo
        driver.execute_script("""
            document.querySelectorAll('button').forEach(function(b){
                if (b.innerText.toLowerCase().includes('buscar')){
                    b.click();
                }
            });
        """)

        # Espera a que aparezca la tabla de resultados
        wait.until(EC.presence_of_element_located((By.XPATH, "//table//tbody//tr")))
        time.sleep(2)

        filas = driver.find_elements(By.XPATH, "//table//tbody//tr")
        
        for fila in filas:
            texto_fila = fila.text.strip()
            texto_fila = limpiar_texto_unicode(texto_fila)
            
            # Filtros sanitarios de exclusión de menús
            if not texto_fila or len(texto_fila) < 15:
                continue
            if any(w in texto_fila for w in [
                "Se prohíbe", "Manual de usuario", "Limpiar",
                "Tramites", "Nombre Comercial", "Razon Social"
            ]):
                continue
                
            empresas.append(texto_fila)
            
    except Exception as e:
        st.error(f"Error en extracción SIEM: {e}")
    finally:
        driver.quit()
        
    # Elimina duplicados
    return list(set(empresas))

# =====================================================================
# STAGE 2: ENRIQUECIMIENTO PARALELO CON MULTI-HILOS
# =====================================================================
def enriquecer_empresa_google(datos_crudos):
    driver = crear_driver()
    
    componentes = datos_crudos.split("\n")
    nombre_comercial = componentes[0] if len(componentes) > 0 else datos_crudos
    giro = componentes[1] if len(componentes) > 1 else "No disponible"
    direccion = componentes[2] if len(componentes) > 2 else "No disponible"
    
    telefono = "No disponible"
    web = "No disponible"

    try:
        url_busqueda = "https://www.google.com/search?q=" + nombre_comercial.replace(" ", "+")
        driver.get(url_busqueda)
        time.sleep(3)

        texto_google = driver.find_element(By.TAG_NAME, "body").text
        texto_google = limpiar_texto_unicode(texto_google)

        for linea in texto_google.split("\n"):
            linea = limpiar_texto_unicode(linea)
            linea_low = linea.lower()

            # Búsqueda de teléfono mediante coincidencia numérica comercial
            if any(c.isdigit() for c in linea) and 7 <= len(linea) <= 20 and telefono == "No disponible":
                if any(ext in linea_low for ext in ["tel", "phone", "+52", "01"]):
                    telefono = linea

            # Búsqueda de sitio web corporativo
            if (".com" in linea_low or ".mx" in linea_low) and "google" not in linea_low and web == "No disponible":
                if " " not in linea.strip():
                    web = linea
                    
    except Exception:
        pass
    finally:
        driver.quit()

    if web == "No disponible":
        web = "https://www.google.com/search?q=" + nombre_comercial.replace(" ", "+")

    return {
        "Empresa / Razon Social": limpiar_texto_unicode(nombre_comercial),
        "Giro / Actividad": limpiar_texto_unicode(giro),
        "Teléfono": limpiar_texto_unicode(telefono),
        "Sitio Web / Busqueda": limpiar_texto_unicode(web),
        "Dirección / Ubicación": limpiar_texto_unicode(direccion)
    }

# =====================================================================
# STAGE 3: INTERFAZ GRÁFICA DE USUARIO (STREAMLIT UI)
# =====================================================================
st.set_page_config(page_title="Lead Generator PRO", page_icon="🚀", layout="wide")

st.title("🚀 Lead Generator PRO - Extractor de Leads B2B Automatizado")
st.write("Herramienta comercial para la generación estructurada de clientes potenciales.")

keyword_input = st.text_input("Ingresa la palabra clave o sector industrial a buscar:", "HIELO")

if st.button("Iniciar Extracción de Leads"):
    if keyword_input.strip() == "":
        st.warning("Por favor introduce una palabra clave válida.")
    else:
        with st.spinner("Conectando de forma segura con el SIEM..."):
            registros_crudos = obtener_empresas_siem(keyword_input)

        if registros_crudos:
            st.success(f"✔ Se han identificado {len(registros_crudos)} empresas potenciales.")
            
            total_enriquecer = min(len(registros_crudos), 10)
            target_leads = registros_crudos[:total_enriquecer]
            
            st.info(f"Iniciando ejecución paralela acelerada para {total_enriquecer} registros...")
            
            # --- PROCESAMIENTO MULTI-HILOS (MÁXIMA VELOCIDAD) ---
            with st.spinner("Ejecutando motores de búsqueda simultáneos en segundo plano..."):
                with ThreadPoolExecutor(max_workers=4) as executor:
                    resultados_finales = list(executor.map(enriquecer_empresa_google, target_leads))
            
            st.success("Estructuración y enriquecimiento finalizado.")
            
            # Creación de tabla final
            df_leads = pd.DataFrame(resultados_finales)
            st.subheader("Base de Datos Generada Lista para Acciones Comerciales")
            st.dataframe(df_leads, use_container_width=True)
            
            # EXPORTACIÓN A EXCEL REAL (.XLSX) CON LIMPIEZA DE UNICODE
            try:
                # Limpia cualquier carácter problemático antes de exportar
                df_leads = df_leads.applymap(limpiar_texto_unicode)

                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                    df_leads.to_excel(writer, index=False, sheet_name='Leads B2B')
                
                buffer.seek(0)

                st.download_button(
                    label="📥 Descargar Base de Datos (Formato Excel Nativo .xlsx)",
                    data=buffer.getvalue(),
                    file_name=f"Leads_SIEM_{keyword_input}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            except Exception as e_excel:
                st.error(f"Falla al escribir el archivo de Excel: {e_excel}")
        else:
            st.error("La consulta no devolvió registros en esta corrida. Intenta con otra palabra clave.")
