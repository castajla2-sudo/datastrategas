import streamlit as st
import sqlite3
import bcrypt
import time


# ============================================================
# CONEXIÓN A BASE DE DATOS
# ============================================================

def conectar():
    return sqlite3.connect("usuarios.db")


# ============================================================
# OBTENER LISTA DE USUARIOS
# ============================================================

def obtener_usuarios():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT id, usuario, rol FROM usuarios ORDER BY usuario ASC")
    datos = c.fetchall()
    conn.close()
    return datos


# ============================================================
# CREAR USUARIO
# ============================================================

def crear_usuario(usuario, password, rol):
    conn = conectar()
    c = conn.cursor()

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    try:
        c.execute("INSERT INTO usuarios (usuario, password, rol) VALUES (?, ?, ?)",
                  (usuario, hashed, rol))
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False


# ============================================================
# ELIMINAR USUARIO
# ============================================================

def eliminar_usuario(id_usuario):
    conn = conectar()
    c = conn.cursor()
    c.execute("DELETE FROM usuarios WHERE id = ?", (id_usuario,))
    conn.commit()
    conn.close()


# ============================================================
# CAMBIAR ROL
# ============================================================

def cambiar_rol(id_usuario, nuevo_rol):
    conn = conectar()
    c = conn.cursor()
    c.execute("UPDATE usuarios SET rol = ? WHERE id = ?", (nuevo_rol, id_usuario))
    conn.commit()
    conn.close()


# ============================================================
# LOGS (AUDITORÍA)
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


def obtener_logs():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT usuario, accion, fecha FROM logs ORDER BY fecha DESC LIMIT 50")
    datos = c.fetchall()
    conn.close()
    return datos


# ============================================================
# PANEL ADMINISTRATIVO
# ============================================================

def panel_admin():
    st.markdown("## 🛠 Panel de Administración")

    tabs = st.tabs(["Usuarios", "Crear Usuario", "Roles", "Logs"])

    # ============================================================
    # TAB 1: LISTA DE USUARIOS
    # ============================================================
    with tabs[0]:
        st.markdown("### 👥 Usuarios Registrados")

        usuarios = obtener_usuarios()

        if usuarios:
            for uid, usuario, rol in usuarios:
                col1, col2, col3, col4 = st.columns([3, 2, 2, 2])

                with col1:
                    st.write(f"**{usuario}**")

                with col2:
                    st.write(f"Rol: **{rol}**")

                with col3:
                    if st.button(f"Eliminar {usuario}", key=f"del_{uid}"):
                        eliminar_usuario(uid)
                        registrar_log("admin", f"Eliminó usuario {usuario}")
                        st.experimental_rerun()

                with col4:
                    nuevo_rol = st.selectbox(
                        f"Rol de {usuario}",
                        ["admin", "usuario"],
                        index=0 if rol == "admin" else 1,
                        key=f"rol_{uid}"
                    )
                    if st.button(f"Actualizar rol {usuario}", key=f"upd_{uid}"):
                        cambiar_rol(uid, nuevo_rol)
                        registrar_log("admin", f"Cambió rol de {usuario} a {nuevo_rol}")
                        st.experimental_rerun()
        else:
            st.info("No hay usuarios registrados.")

    # ============================================================
    # TAB 2: CREAR USUARIO
    # ============================================================
    with tabs[1]:
        st.markdown("### ➕ Crear Nuevo Usuario")

        nuevo_usuario = st.text_input("Usuario nuevo")
        nueva_pass = st.text_input("Contraseña", type="password")
        nuevo_rol = st.selectbox("Rol", ["admin", "usuario"])

        if st.button("Crear usuario"):
            if crear_usuario(nuevo_usuario, nueva_pass, nuevo_rol):
                registrar_log("admin", f"Creó usuario {nuevo_usuario}")
                st.success("Usuario creado correctamente.")
            else:
                st.error("El usuario ya existe.")

    # ============================================================
    # TAB 3: ROLES
    # ============================================================
    with tabs[2]:
        st.markdown("### 🔐 Roles del Sistema")
        st.write("""
        - **admin**: acceso total  
        - **usuario**: acceso al Lead Generator  
        """)

    # ============================================================
    # TAB 4: LOGS
    # ============================================================
    with tabs[3]:
        st.markdown("### 📜 Logs del Sistema")

        logs = obtener_logs()

        if logs:
            for usuario, accion, fecha in logs:
                fecha_fmt = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(fecha))
                st.write(f"**{fecha_fmt}** — {usuario}: {accion}")
        else:
            st.info("No hay logs registrados.")
