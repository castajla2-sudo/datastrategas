import streamlit as st
import sqlite3
import bcrypt
import time
import json
import os

from google_auth_oauthlib.flow import Flow
from google.oauth2 import id_token
from google.auth.transport import requests


# ============================================================
# CONFIGURACIÓN GOOGLE OAUTH2
# ============================================================

GOOGLE_CLIENT_SECRETS = "client_secret.json"   # Debes colocar tu archivo aquí
GOOGLE_REDIRECT_URI = "http://localhost:8501"  # Streamlit local
GOOGLE_SCOPES = ["openid", "email", "profile"]


# ============================================================
# CONEXIÓN A BASE DE DATOS
# ============================================================

def conectar():
    return sqlite3.connect("usuarios.db")


# ============================================================
# VALIDAR LOGIN LOCAL
# ============================================================

def login_local():
    usuario = st.text_input("Usuario")
    password = st.text_input("Contraseña", type="password")

    if st.button("Ingresar"):
        if validar_usuario_local(usuario, password):
            iniciar_sesion(usuario)
            st.experimental_rerun()
        else:
            st.error("Usuario o contraseña incorrectos")


def validar_usuario_local(usuario, password):
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT password FROM usuarios WHERE usuario = ?", (usuario,))
    row = c.fetchone()
    conn.close()

    if row:
        return bcrypt.checkpw(password.encode(), row[0])
    return False


# ============================================================
# LOGIN CON GOOGLE
# ============================================================

def login_google():
    if st.button("Iniciar sesión con Google"):
        flow = Flow.from_client_secrets_file(
            GOOGLE_CLIENT_SECRETS,
            scopes=GOOGLE_SCOPES,
            redirect_uri=GOOGLE_REDIRECT_URI
        )

        auth_url, _ = flow.authorization_url(prompt="consent")

        st.markdown(f"""
            <meta http-equiv="refresh" content="0; url={auth_url}">
        """, unsafe_allow_html=True)


    # Si Google redirige con código
    if "code" in st.query_params:
        code = st.query_params["code"]

        flow = Flow.from_client_secrets_file(
            GOOGLE_CLIENT_SECRETS,
            scopes=GOOGLE_SCOPES,
            redirect_uri=GOOGLE_REDIRECT_URI
        )

        flow.fetch_token(code=code)

        credentials = flow.credentials
        request_session = requests.Request()

        try:
            info = id_token.verify_oauth2_token(
                credentials.id_token,
                request_session,
                flow.client_config["client_id"]
            )

            email = info["email"]

            if validar_usuario_google(email):
                iniciar_sesion(email)
                st.experimental_rerun()
            else:
                st.error("Tu correo no está autorizado.")

        except Exception as e:
            st.error(f"Error en autenticación Google: {e}")


def validar_usuario_google(email):
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT usuario FROM usuarios WHERE usuario = ?", (email,))
    row = c.fetchone()
    conn.close()
    return row is not None


# ============================================================
# SESIÓN + EXPIRACIÓN
# ============================================================

def iniciar_sesion(usuario):
    st.session_state["usuario"] = usuario
    st.session_state["expira"] = time.time() + 3600  # 1 hora
    registrar_log(usuario, "Inicio de sesión")


def validar_sesion():
    if "usuario" not in st.session_state:
        return False

    if time.time() > st.session_state["expira"]:
        cerrar_sesion()
        return False

    return True


def cerrar_sesion():
    if "usuario" in st.session_state:
        registrar_log(st.session_state["usuario"], "Sesión expirada")
    st.session_state.clear()


# ============================================================
# OBTENER ROL
# ============================================================

def obtener_rol():
    usuario = st.session_state.get("usuario", None)
    if not usuario:
        return None

    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT rol FROM usuarios WHERE usuario = ?", (usuario,))
    row = c.fetchone()
    conn.close()

    if row:
        return row[0]
    return None


# ============================================================
# LOGS
# ============================================================

def registrar_log(usuario, accion):
    conn = conectar()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT,
            accion TEXT,
            fecha INTEGER
        )
    """)
    conn.commit()

    c.execute("INSERT INTO logs (usuario, accion, fecha) VALUES (?, ?, ?)",
              (usuario, accion, int(time.time())))
    conn.commit()
    conn.close()
