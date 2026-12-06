<<<<<<< HEAD
import json
import os
import re
import time
import threading
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

carpeta = Path(__file__).resolve().parent
supabase_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")

supabase_public_key = os.environ.get(
    "SUPABASE_PUBLISHABLE_KEY", ""
).strip()

# Control de solicitudes
solicitudes = {}
bloqueo_solicitudes = threading.Lock()

LIMITE_CONSULTAS = 60
LIMITE_CAMBIOS = 15
VENTANA_TIEMPO = 60
MAX_CLIENTES = 5000
MAX_INTENTOS_LOGIN = 4
TIEMPO_BLOQUEO_LOGIN = 300
intentos_login = {}
bloqueo_login = threading.Lock()
COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "true").lower() != "false"
NOMBRE_COOKIE_SESION = (
    "__Host-idiomas_session" if COOKIE_SECURE else "idiomas_session"
)

campos = {
    "carrera": 80,
    "especializacion": 100,
    "idioma": 60,
    "motivo": 300
}

def validar_password(password):
    return bool(
        8 <= len(password) <= 128
        and re.search(r"[A-ZÁÉÍÓÚÑ]", password)
        and re.search(r"[a-záéíóúñ]", password)
        and re.search(r"[0-9]", password)
        and re.search(r"[#$%&^!@*?+=_-]", password)
    )


def validar_token(token):
    return isinstance(token, str) and bool(
        re.fullmatch(r"[A-Za-z0-9._~-]{1,8192}", token)
    )


def solicitar_supabase_auth(ruta, metodo="GET", datos_envio=None, token=None):
    if not supabase_public_key:
        raise RuntimeError("SUPABASE_PUBLISHABLE_KEY no está configurada.")

    cabeceras = {
        "apikey": supabase_public_key,
        "Accept": "application/json"
    }

    if token:
        cabeceras["Authorization"] = f"Bearer {token}"

    contenido = None
    if datos_envio is not None:
        cabeceras["Content-Type"] = "application/json"
        contenido = json.dumps(datos_envio).encode("utf-8")

    peticion = Request(
        f"{supabase_url}/auth/v1/{ruta}",
        data=contenido,
        headers=cabeceras,
        method=metodo
    )

    with urlopen(peticion, timeout=10) as respuesta:
        cuerpo = respuesta.read()
        return json.loads(cuerpo) if cuerpo else {}


def validar_intento_login(clave, exitoso=False):
    ahora = time.monotonic()

    with bloqueo_login:
        for registro, estado in list(intentos_login.items()):
            if (
                ahora >= estado["bloqueado_hasta"]
                and ahora - estado["inicio"] >= TIEMPO_BLOQUEO_LOGIN
            ):
                del intentos_login[registro]

        if exitoso:
            intentos_login.pop(clave, None)
            return False

        estado = intentos_login.get(clave)
        if estado and ahora < estado["bloqueado_hasta"]:
            return True

        if estado is None or ahora - estado["inicio"] >= TIEMPO_BLOQUEO_LOGIN:
            if len(intentos_login) >= MAX_CLIENTES:
                return True
            estado = {"inicio": ahora, "fallidos": 0, "bloqueado_hasta": 0}
            intentos_login[clave] = estado

        estado["fallidos"] += 1
        if estado["fallidos"] >= MAX_INTENTOS_LOGIN:
            estado["bloqueado_hasta"] = ahora + TIEMPO_BLOQUEO_LOGIN
            return True

        return False


datos = {
    "carreras": [
        {
            "carrera": "Tecnología",
            "idioma": "Inglés",
            "motivo": "Para consultar documentación y recursos de programación."
        },
        {
            "carrera": "Negocios",
            "idioma": "Portugués",
            "motivo": "Para trabajar con clientes o empresas de Brasil."
        },
        {
            "carrera": "Turismo",
            "idioma": "Inglés",
            "motivo": "Para comunicarte con visitantes que hablan inglés."
        }
    ],
    "parecidos": ["Portugués", "Italiano", "Francés"]
}

archivos = {
        "/perfil.html": ("perfil.html", "text/html; charset=utf-8"),
    "/perfil.css": ("perfil.css", "text/css; charset=utf-8"),
    "/perfil.js": ("perfil.js", "application/javascript; charset=utf-8"),
    "/acceso.html": ("acceso.html", "text/html; charset=utf-8"),
    "/registro.html": ("registro.html", "text/html; charset=utf-8"),
    "/acceso.css": ("acceso.css", "text/css; charset=utf-8"),
    "/acceso.js": ("acceso.js", "application/javascript; charset=utf-8"),
    #------------#
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/front.css": ("front.css", "text/css; charset=utf-8"),
    "/script.js": ("script.js", "text/javascript; charset=utf-8"),
    "/imagen.jpg": ("imagen.jpg", "image/jpeg"),
    "/assets/globo-terraqueo-multilingue.png": (
        "assets/globo-terraqueo-multilingue.png", "image/png"
    )
}


# Envía una petición a la tabla sugerencias de Supabase
def consultar_supabase(metodo, filtros, datos_envio=None, token=None):
    url = f"{supabase_url}/rest/v1/sugerencias?{urlencode(filtros)}"
    cabeceras = {"apikey": supabase_public_key, "Accept": "application/json"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"

    contenido = None

    if metodo != "GET":
        cabeceras["Prefer"] = "return=representation"

    if datos_envio is not None:
        cabeceras["Content-Type"] = "application/json"
        contenido = json.dumps(datos_envio).encode("utf-8")

    peticion = Request(url, data=contenido, headers=cabeceras, method=metodo)

    with urlopen(peticion, timeout=10) as respuesta:
        filas = json.load(respuesta)
        for fila in filas:
            fila["id"] = str(fila["id"])
        return filas


class PaginaIdiomas(BaseHTTPRequestHandler):

        # Tiempo máximo de espera por operación de conexión
    timeout = 10

    # Reducir información del servidor
    server_version = "ServidorWeb"
    sys_version = ""

        # Protección contra exceso de solicitudes
    def verificar_solicitudes(self):

        ip = self.client_address[0]
        ahora = time.monotonic()

        if self.command in ("GET", "HEAD"):
            grupo = "consultas"
            limite = LIMITE_CONSULTAS
        else:
            grupo = "cambios"
            limite = LIMITE_CAMBIOS

        clave = (ip, grupo)

        with bloqueo_solicitudes:

            # Eliminar registros vencidos
            for registro in list(solicitudes):
                if ahora - solicitudes[registro][0] >= VENTANA_TIEMPO:
                    del solicitudes[registro]

            if clave not in solicitudes:

                if len(solicitudes) >= MAX_CLIENTES:
                    return False

                solicitudes[clave] = [ahora, 0]

            if solicitudes[clave][1] >= limite:
                return False

            solicitudes[clave][1] += 1

        return True

        # Cabeceras de seguridad
    def end_headers(self):
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
            "style-src 'self'; img-src 'self'; connect-src 'self'"
        )

        self.send_header(
            "Referrer-Policy",
            "no-referrer"
        )

        self.send_header(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()"
        )

        self.send_header(
            "X-Content-Type-Options",
            "nosniff"
        )

        super().end_headers()

    def registrar_auditoria(self, evento, estado):
        ruta = urlsplit(self.path).path
        rutas_conocidas = {
            "/api/auth/login",
            "/api/auth/register",
            "/api/auth/logout",
            "/api/auth/session",
            "/api/idiomas"
        }

        if ruta in rutas_conocidas:
            ruta_segura = ruta
        elif re.fullmatch(r"/api/idiomas/[1-9][0-9]{0,18}", ruta):
            ruta_segura = "/api/idiomas/:id"
        else:
            ruta_segura = "/other"

        metodo = self.command if self.command in {
            "GET", "HEAD", "POST", "PATCH", "DELETE"
        } else "OTHER"
        self.log_message(
            "SECURITY event=%s status=%d method=%s route=%s",
            evento,
            estado,
            metodo,
            ruta_segura
        )

    def enviar(self, codigo, contenido, tipo, cabeceras=None):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(contenido)))

        if tipo.startswith("application/json"):
            self.send_header("Cache-Control", "no-store")

        for nombre, valor in cabeceras or []:
            self.send_header(nombre, valor)

        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(contenido)

    def enviar_json(self, codigo, respuesta, cabeceras=None):
        contenido = json.dumps(respuesta, ensure_ascii=False).encode("utf-8")
        self.enviar(
            codigo,
            contenido,
            "application/json; charset=utf-8",
            cabeceras
        )

    def leer_json(self, limite=8192):
        if self.headers.get_content_type() != "application/json":
            self.enviar_json(415, {"error": "El formulario debe enviarse como JSON."})
            return None

        try:
            longitud = int(self.headers.get("Content-Length", "0"))
            if not 0 < longitud <= limite:
                self.enviar_json(400, {"error": "Tamaño de formulario inválido."})
                return None

            formulario = json.loads(self.rfile.read(longitud).decode("utf-8"))
        except (ValueError, UnicodeDecodeError, RecursionError):
            self.enviar_json(400, {"error": "El formulario no se pudo leer."})
            return None

        if not isinstance(formulario, dict):
            self.enviar_json(400, {"error": "El formulario no es válido."})
            return None

        return formulario

    def validar_origen(self):
        origen = self.headers.get("Origin", "")
        partes = urlsplit(origen)
        host = self.headers.get("Host", "")

        if (
            partes.scheme not in ("http", "https")
            or not partes.netloc
            or partes.netloc.lower() != host.lower()
            or partes.path not in ("", "/")
            or partes.query
            or partes.fragment
        ):
            self.registrar_auditoria("access_denied", 403)
            self.enviar_json(403, {"error": "Origen de solicitud no permitido."})
            return False

        return True

    def leer_token_sesion(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None

        cookie = cookies.get(NOMBRE_COOKIE_SESION)
        token = cookie.value if cookie else None
        return token if validar_token(token) else None

    def cookie_sesion(self, token, duracion):
        atributos = [
            f"{NOMBRE_COOKIE_SESION}={token}",
            "Path=/",
            "HttpOnly",
            "SameSite=Strict",
            f"Max-Age={duracion}"
        ]
        if COOKIE_SECURE:
            atributos.append("Secure")
        return "; ".join(atributos)

    def cookie_sesion_vacia(self):
        atributos = [
            f"{NOMBRE_COOKIE_SESION}=",
            "Path=/",
            "HttpOnly",
            "SameSite=Strict",
            "Max-Age=0"
        ]
        if COOKIE_SECURE:
            atributos.append("Secure")
        return "; ".join(atributos)

    def verificar_usuario(self):
        token = self.leer_token_sesion()
        if not token:
            self.registrar_auditoria("access_denied", 401)
            self.enviar_json(401, {"error": "Inicia sesión para realizar esta operación."})
            return None

        try:
            usuario = solicitar_supabase_auth("user", token=token)
        except HTTPError as error:
            if error.code in (400, 401, 403):
                self.registrar_auditoria("access_denied", 401)
                error.close()
                self.enviar_json(
                    401,
                    {"error": "La sesión no es válida. Inicia sesión de nuevo."},
                    [("Set-Cookie", self.cookie_sesion_vacia())]
                )
                return None
            self.error_supabase(error)
            return None
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return None

        usuario_id = usuario.get("id") if isinstance(usuario, dict) else None
        confirmado = (
            usuario.get("email_confirmed_at") or usuario.get("confirmed_at")
            if isinstance(usuario, dict)
            else None
        )
        if (
            not isinstance(usuario_id, str)
            or not re.fullmatch(
                r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
                usuario_id
            )
            or not confirmado
        ):
            self.registrar_auditoria("access_denied", 401)
            self.enviar_json(
                401,
                {"error": "La sesión no es válida. Inicia sesión de nuevo."},
                [("Set-Cookie", self.cookie_sesion_vacia())]
            )
            return None

        return usuario, token

    def manejar_registro(self):
        if not self.validar_origen():
            return

        formulario = self.leer_json()
        if formulario is None:
            return

        email = formulario.get("email")
        password = formulario.get("password")
        username = formulario.get("username", "")
        if (
            not isinstance(email, str)
            or len(email) > 254
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
            or not isinstance(password, str)
            or not validar_password(password)
            or not isinstance(username, str)
            or not 1 <= len(username.strip()) <= 40
        ):
            self.registrar_auditoria("registration_rejected", 400)
            self.enviar_json(400, {
                "error": "Revisa el correo, nombre y los requisitos de contraseña."
            })
            return

        try:
            solicitar_supabase_auth(
                "signup",
                "POST",
                {
                    "email": email.strip().lower(),
                    "password": password,
                    "data": {"username": username.strip()}
                }
            )
        except HTTPError as error:
            if error.code not in (400, 409, 422):
                self.error_supabase(error)
                return
            error.close()
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return

        self.enviar_json(202, {
            "message": "Si el registro puede completarse, recibirás un correo para confirmar la cuenta."
        })

    def manejar_login(self):
        if not self.validar_origen():
            return

        formulario = self.leer_json()
        if formulario is None:
            return

        email = formulario.get("email")
        password = formulario.get("password")
        if (
            not isinstance(email, str)
            or not email.strip()
            or len(email) > 254
            or not isinstance(password, str)
            or not password
            or len(password) > 1024
        ):
            self.registrar_auditoria("auth_failure", 401)
            self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
            return

        clave_intento = (self.client_address[0], email.strip().lower())
        with bloqueo_login:
            estado = intentos_login.get(clave_intento)
            bloqueado = bool(
                estado and time.monotonic() < estado["bloqueado_hasta"]
            )
        if bloqueado:
            self.registrar_auditoria("login_rate_limited", 429)
            self.enviar_json(429, {"error": "Demasiados intentos. Intenta de nuevo en 5 minutos."})
            return

        try:
            sesion = solicitar_supabase_auth(
                "token?grant_type=password",
                "POST",
                {"email": email.strip().lower(), "password": password}
            )
        except HTTPError as error:
            if error.code in (400, 401, 403):
                error.close()
                debe_bloquear = validar_intento_login(clave_intento)
                self.registrar_auditoria("auth_failure", 401)
                if debe_bloquear:
                    self.registrar_auditoria("login_rate_limited", 429)
                    self.enviar_json(429, {
                        "error": "Demasiados intentos. Intenta de nuevo en 5 minutos."
                    })
                else:
                    self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
                return
            self.error_supabase(error)
            return
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return

        token = sesion.get("access_token") if isinstance(sesion, dict) else None
        if not validar_token(token):
            validar_intento_login(clave_intento)
            self.registrar_auditoria("auth_failure", 401)
            self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
            return

        try:
            usuario = solicitar_supabase_auth("user", token=token)
        except HTTPError as error:
            if error.code in (400, 401, 403):
                error.close()
                validar_intento_login(clave_intento)
                self.registrar_auditoria("auth_failure", 401)
                self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
                return
            self.error_supabase(error)
            return
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return

        if not (
            isinstance(usuario, dict)
            and (usuario.get("email_confirmed_at") or usuario.get("confirmed_at"))
        ):
            validar_intento_login(clave_intento)
            self.registrar_auditoria("auth_failure", 401)
            self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
            return

        validar_intento_login(clave_intento, exitoso=True)
        try:
            duracion = max(1, min(int(sesion.get("expires_in", 3600)), 86400))
        except (TypeError, ValueError):
            duracion = 3600

        self.enviar_json(
            200,
            {"message": "Sesión iniciada."},
            [("Set-Cookie", self.cookie_sesion(token, duracion))]
        )

    def manejar_logout(self):
        if not self.validar_origen():
            return

        token = self.leer_token_sesion()
        if token:
            try:
                solicitar_supabase_auth("logout?scope=local", "POST", token=token)
            except HTTPError as error:
                if error.code not in (400, 401, 403):
                    self.error_supabase(
                        error,
                        [("Set-Cookie", self.cookie_sesion_vacia())]
                    )
                    return
                error.close()
            except (URLError, TimeoutError, ValueError, RuntimeError) as error:
                self.error_supabase(
                    error,
                    [("Set-Cookie", self.cookie_sesion_vacia())]
                )
                return

        self.enviar_json(
            200,
            {"message": "Sesión cerrada."},
            [("Set-Cookie", self.cookie_sesion_vacia())]
        )

    def cambiar_clave(self):
        if not self.validar_origen():
            return
        sesion = self.verificar_usuario()
        if sesion is None:
            return
        usuario, token = sesion
        formulario = self.leer_json()
        if formulario is None:
            return
        actual, nueva = formulario.get("actual"), formulario.get("clave")
        if not isinstance(actual, str) or not 1 <= len(actual) <= 1024 or not isinstance(nueva, str) or not validar_password(nueva):
            self.enviar_json(400, {"error": "Revisa los requisitos de contraseña."})
            return
        clave_intento = (self.client_address[0], usuario["email"].lower())
        with bloqueo_login:
            estado = intentos_login.get(clave_intento)
            bloqueado = bool(estado and time.monotonic() < estado["bloqueado_hasta"])
        if bloqueado:
            self.enviar_json(429, {"error": "Espera cinco minutos."})
            return
        try:
            comprobacion = solicitar_supabase_auth("token?grant_type=password", "POST", {"email": usuario["email"], "password": actual})
        except HTTPError as error:
            if error.code in (400, 401, 403):
                error.close()
                bloqueo = validar_intento_login(clave_intento)
                self.enviar_json(429 if bloqueo else 400, {"error": "Contraseña actual incorrecta o acceso bloqueado."})
            else:
                self.error_supabase(error)
            return
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return
        try:
            nuevo_token = comprobacion.get("access_token")
            if comprobacion.get("user", {}).get("id") != usuario["id"] or not validar_token(nuevo_token):
                self.enviar_json(403, {"error": "Identidad no verificada."})
                return
            validar_intento_login(clave_intento, exitoso=True)
            solicitar_supabase_auth("user", "PUT", {"password": nueva}, nuevo_token)
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return
        try:
            solicitar_supabase_auth("logout?scope=global", "POST", token=nuevo_token)
        except (URLError, TimeoutError, ValueError, RuntimeError):
            self.registrar_auditoria("logout_unconfirmed", 502)
        self.enviar_json(200, {"mensaje": "Contraseña actualizada. Inicia sesión nuevamente."}, [("Set-Cookie", self.cookie_sesion_vacia())])

    def error_supabase(self, error, cabeceras=None):
        detalle = error.code if isinstance(error, HTTPError) else type(error).__name__
        if isinstance(error, HTTPError):
            error.close()
        self.log_error("Supabase: %s", detalle)
        self.enviar_json(502, {
            "error": "No se pudo completar la operación. Inténtalo más tarde."
        }, cabeceras)

    # Consultar sugerencias o abrir un archivo de la página
        # Consultar sugerencias o abrir un archivo de la página
    def do_GET(self):
        ruta = urlsplit(self.path).path

        if ruta in ("/api/auth/session", "/api/perfil", "/api/mis-sugerencias"):
            if not self.verificar_solicitudes():
                self.enviar_json(429, {
                    "error": "Demasiadas solicitudes. Intenta más tarde."
                })
                return

            sesion = self.verificar_usuario()
            if sesion is None:
                return
            usuario, token = sesion
            if ruta == "/api/mis-sugerencias":
                try:
                    filas = consultar_supabase("GET", {
                        "select": "id,carrera,especializacion,idioma,motivo",
                        "user_id": "eq." + usuario["id"], "order": "id.desc"
                    }, token=token)
                except (URLError, TimeoutError, ValueError) as error:
                    self.error_supabase(error)
                    return
                self.enviar_json(200, {"sugerencias": filas})
                return
            meta = usuario.get("user_metadata") or {}
            self.enviar_json(200, {
                "id": usuario["id"], "email": usuario.get("email", ""),
                "correo": usuario.get("email", ""),
                "nombre": meta.get("username") or meta.get("nombre") or ""
            })
            return

        if ruta == "/api/idiomas":

            if not self.verificar_solicitudes():
                self.enviar_json(429, {
                    "error": "Demasiadas solicitudes. Intenta más tarde."
                })
                return

            try:
                sugerencias = consultar_supabase("GET", {
                    "select": "id,carrera,especializacion,idioma,motivo",
                    "order": "id.desc"
                })
            except (URLError, TimeoutError, ValueError) as error:
                self.error_supabase(error)
                return

            self.enviar_json(200, {**datos, "sugerencias": sugerencias})
            return

        if ruta not in archivos:
            self.send_error(404, "Ruta no encontrada")
            return

        nombre, tipo = archivos[ruta]

        try:
            contenido = (carpeta / nombre).read_bytes()
        except FileNotFoundError:
            self.send_error(404, "Archivo no encontrado")
            return

        self.enviar(200, contenido, tipo)

    def do_HEAD(self):
        self.do_GET()

    # Insertar una sugerencia
    def do_POST(self):

        if not self.verificar_solicitudes():
            self.enviar_json(429, {
                "error": "Demasiadas solicitudes. Intenta más tarde."
            })
            return

        ruta = urlsplit(self.path).path
        if ruta == "/api/cambiar-clave":
            self.cambiar_clave()
            return
        if ruta == "/api/auth/register":
            self.manejar_registro()
            return
        if ruta == "/api/auth/login":
            self.manejar_login()
            return
        if ruta == "/api/auth/logout":
            self.manejar_logout()
            return
        if ruta != "/api/idiomas":
            self.enviar_json(404, {"error": "Ruta no encontrada."})
            return

        if not self.validar_origen():
            return

        sesion = self.verificar_usuario()
        if sesion is None:
            self.registrar_auditoria("unauthorized_operation", 401)
            return
        usuario, token = sesion

        self.guardar_sugerencia(
            "POST",
            {"select": "id,carrera,especializacion,idioma,motivo"},
            usuario["id"],
            token
        )

    # Actualizar o borrar una sugerencia por su ID
    def do_PATCH(self):

        if not self.verificar_solicitudes():
            self.enviar_json(429, {
                "error": "Demasiadas solicitudes. Intenta más tarde."
            })
            return

        if not self.validar_origen():
            return

        sesion = self.verificar_usuario()
        if sesion is None:
            self.registrar_auditoria("unauthorized_operation", 401)
            return
        usuario, token = sesion

        self.cambiar_sugerencia("PATCH", usuario["id"], token)

    def do_DELETE(self):

        if not self.verificar_solicitudes():
            self.enviar_json(429, {
                "error": "Demasiadas solicitudes. Intenta más tarde."
            })
            return

        if not self.validar_origen():
            return

        sesion = self.verificar_usuario()
        if sesion is None:
            self.registrar_auditoria("unauthorized_operation", 401)
            return
        usuario, token = sesion

        self.cambiar_sugerencia("DELETE", usuario["id"], token)

    def cambiar_sugerencia(self, metodo, usuario_id, token):
        ruta = urlsplit(self.path).path
        coincidencia = re.fullmatch(r"/api/idiomas/([1-9][0-9]{0,18})", ruta)

        if not coincidencia or int(coincidencia[1]) > 9223372036854775807:
            self.enviar_json(404, {"error": "Ruta no encontrada."})
            return

        filtro = {
            "id": "eq." + coincidencia[1],
            "user_id": "eq." + usuario_id,
            "select": "id,carrera,especializacion,idioma,motivo"
        }

        if metodo == "PATCH":
            self.guardar_sugerencia(metodo, filtro, usuario_id, token)
        else:
            self.enviar_cambio(metodo, filtro, token=token)

    def guardar_sugerencia(self, metodo, filtro, usuario_id, token):
        formulario = self.leer_json()
        if formulario is None:
            return

        sugerencia = {}

        for campo, limite in campos.items():
            valor = formulario.get(campo)

            if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > limite:
                self.enviar_json(400, {
                    "error": f"Revisa el campo {campo}. Máximo: {limite} caracteres."
                })
                return

            sugerencia[campo] = valor.strip()

        if metodo == "POST":
            sugerencia["user_id"] = usuario_id

        self.enviar_cambio(metodo, filtro, sugerencia, token)

    def enviar_cambio(self, metodo, filtro, sugerencia=None, token=None):
        try:
            filas = consultar_supabase(metodo, filtro, sugerencia, token)
        except (URLError, TimeoutError, ValueError) as error:
            if (
                metodo in ("PATCH", "DELETE")
                and isinstance(error, HTTPError)
                and error.code in (401, 403)
            ):
                self.registrar_auditoria("unauthorized_operation", error.code)
            self.error_supabase(error)
            return

        if not filas:
            if metodo in ("PATCH", "DELETE"):
                self.registrar_auditoria("unauthorized_operation", 404)
            self.enviar_json(404, {"error": "La sugerencia ya no existe."})
            return

        codigo = 201 if metodo == "POST" else 200
        self.enviar_json(codigo, filas[0])


if __name__ == "__main__":
    if not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", supabase_url):
        raise SystemExit("Configura SUPABASE_URL con la URL de tu proyecto.")

#    with HTTPServer(("127.0.0.1", 3000), PaginaIdiomas) as servidor:
#        print("Abre http://127.0.0.1:3000 en tu navegador", flush=True)
#        #print("https://edy-hoi.github.io/Desarrolloweb_hou/ en tu navegador", flush=True)
#    if not supabase_key.startswith("sb_secret_"):
#        raise SystemExit("Configura SUPABASE_SECRET_KEY en Codespaces.")

#    with HTTPServer(("0.0.0.0", 3000), PaginaIdiomas) as servidor:
#        print("Abre la página desde el puerto 3000 de Codespaces.", flush=True)

    if not supabase_public_key.startswith("sb_publishable_"):
        raise SystemExit("Configura SUPABASE_PUBLISHABLE_KEY.")

    try:
        puerto = int(os.environ.get("PORT", "3000"))
    except ValueError as error:
        raise SystemExit("PORT debe ser un número entero.") from error

    if not 1 <= puerto <= 65535:
        raise SystemExit("PORT debe estar entre 1 y 65535.")

    with ThreadingHTTPServer(("0.0.0.0", puerto), PaginaIdiomas) as servidor:
        print(f"Servidor iniciado en el puerto {puerto}.", flush=True)

        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")
=======
import json
import os
import re
import time
import threading
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

carpeta = Path(__file__).resolve().parent
supabase_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")

supabase_public_key = os.environ.get(
    "SUPABASE_PUBLISHABLE_KEY", ""
).strip()

# Control de solicitudes
solicitudes = {}
bloqueo_solicitudes = threading.Lock()

LIMITE_CONSULTAS = 60
LIMITE_CAMBIOS = 15
VENTANA_TIEMPO = 60
MAX_CLIENTES = 5000
MAX_INTENTOS_LOGIN = 4
TIEMPO_BLOQUEO_LOGIN = 300
intentos_login = {}
bloqueo_login = threading.Lock()
COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "true").lower() != "false"
NOMBRE_COOKIE_SESION = (
    "__Host-idiomas_session" if COOKIE_SECURE else "idiomas_session"
)

campos = {
    "carrera": 80,
    "especializacion": 100,
    "idioma": 60,
    "motivo": 300
}

def validar_password(password):
    return bool(
        len(password) >= 8
        and re.search(r"[A-ZÁÉÍÓÚÑ]", password)
        and re.search(r"[a-záéíóúñ]", password)
        and re.search(r"[0-9]", password)
        and re.search(r"[#$%&^!@*?+=_-]", password)
    )


def validar_token(token):
    return isinstance(token, str) and bool(
        re.fullmatch(r"[A-Za-z0-9._~-]{1,8192}", token)
    )


def solicitar_supabase_auth(ruta, metodo="GET", datos_envio=None, token=None):
    if not supabase_public_key:
        raise RuntimeError("SUPABASE_PUBLISHABLE_KEY no está configurada.")

    cabeceras = {
        "apikey": supabase_public_key,
        "Accept": "application/json"
    }

    if token:
        cabeceras["Authorization"] = f"Bearer {token}"

    contenido = None
    if datos_envio is not None:
        cabeceras["Content-Type"] = "application/json"
        contenido = json.dumps(datos_envio).encode("utf-8")

    peticion = Request(
        f"{supabase_url}/auth/v1/{ruta}",
        data=contenido,
        headers=cabeceras,
        method=metodo
    )

    with urlopen(peticion, timeout=10) as respuesta:
        cuerpo = respuesta.read()
        return json.loads(cuerpo) if cuerpo else {}


def validar_intento_login(clave, exitoso=False):
    ahora = time.monotonic()

    with bloqueo_login:
        for registro, estado in list(intentos_login.items()):
            if (
                ahora >= estado["bloqueado_hasta"]
                and ahora - estado["inicio"] >= TIEMPO_BLOQUEO_LOGIN
            ):
                del intentos_login[registro]

        if exitoso:
            intentos_login.pop(clave, None)
            return False

        estado = intentos_login.get(clave)
        if estado and ahora < estado["bloqueado_hasta"]:
            return True

        if estado is None or ahora - estado["inicio"] >= TIEMPO_BLOQUEO_LOGIN:
            if len(intentos_login) >= MAX_CLIENTES:
                return True
            estado = {"inicio": ahora, "fallidos": 0, "bloqueado_hasta": 0}
            intentos_login[clave] = estado

        estado["fallidos"] += 1
        if estado["fallidos"] >= MAX_INTENTOS_LOGIN:
            estado["bloqueado_hasta"] = ahora + TIEMPO_BLOQUEO_LOGIN
            return True

        return False


datos = {
    "carreras": [
        {
            "carrera": "Tecnología",
            "idioma": "Inglés",
            "motivo": "Para consultar documentación y recursos de programación."
        },
        {
            "carrera": "Negocios",
            "idioma": "Portugués",
            "motivo": "Para trabajar con clientes o empresas de Brasil."
        },
        {
            "carrera": "Turismo",
            "idioma": "Inglés",
            "motivo": "Para comunicarte con visitantes que hablan inglés."
        }
    ],
    "parecidos": ["Portugués", "Italiano", "Francés"]
}

archivos = {
        "/acceso.html": ("acceso.html", "text/html; charset=utf-8"),
    "/registro.html": ("registro.html", "text/html; charset=utf-8"),
    "/acceso.css": ("acceso.css", "text/css; charset=utf-8"),
    "/acceso.js": ("acceso.js", "application/javascript; charset=utf-8"),
    #------------#
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/front.css": ("front.css", "text/css; charset=utf-8"),
    "/script.js": ("script.js", "text/javascript; charset=utf-8"),
    "/imagen.jpg": ("imagen.jpg", "image/jpeg"),
    "/assets/globo-terraqueo-multilingue.png": (
        "assets/globo-terraqueo-multilingue.png", "image/png"
    )
}


# Envía una petición a la tabla sugerencias de Supabase
def consultar_supabase(metodo, filtros, datos_envio=None, token=None):
    url = f"{supabase_url}/rest/v1/sugerencias?{urlencode(filtros)}"
    cabeceras = {"apikey": supabase_public_key, "Accept": "application/json"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"

    contenido = None

    if metodo != "GET":
        cabeceras["Prefer"] = "return=representation"

    if datos_envio is not None:
        cabeceras["Content-Type"] = "application/json"
        contenido = json.dumps(datos_envio).encode("utf-8")

    peticion = Request(url, data=contenido, headers=cabeceras, method=metodo)

    with urlopen(peticion, timeout=10) as respuesta:
        filas = json.load(respuesta)
        for fila in filas:
            fila["id"] = str(fila["id"])
        return filas


class PaginaIdiomas(BaseHTTPRequestHandler):

        # Tiempo máximo de espera por operación de conexión
    timeout = 10

    # Reducir información del servidor
    server_version = "ServidorWeb"
    sys_version = ""

        # Protección contra exceso de solicitudes
    def verificar_solicitudes(self):

        ip = self.client_address[0]
        ahora = time.monotonic()

        if self.command == "GET":
            grupo = "consultas"
            limite = LIMITE_CONSULTAS
        else:
            grupo = "cambios"
            limite = LIMITE_CAMBIOS

        clave = (ip, grupo)

        with bloqueo_solicitudes:

            # Eliminar registros vencidos
            for registro in list(solicitudes):
                if ahora - solicitudes[registro][0] >= VENTANA_TIEMPO:
                    del solicitudes[registro]

            if clave not in solicitudes:

                if len(solicitudes) >= MAX_CLIENTES:
                    return False

                solicitudes[clave] = [ahora, 0]

            if solicitudes[clave][1] >= limite:
                return False

            solicitudes[clave][1] += 1

        return True

        # Cabeceras de seguridad
    def end_headers(self):
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
            "style-src 'self'; img-src 'self'; connect-src 'self'"
        )

        self.send_header(
            "Referrer-Policy",
            "no-referrer"
        )

        self.send_header(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()"
        )

        self.send_header(
            "X-Content-Type-Options",
            "nosniff"
        )

        super().end_headers()

    def registrar_auditoria(self, evento, estado):
        ruta = urlsplit(self.path).path
        rutas_conocidas = {
            "/api/auth/login",
            "/api/auth/register",
            "/api/auth/logout",
            "/api/auth/session",
            "/api/idiomas"
        }

        if ruta in rutas_conocidas:
            ruta_segura = ruta
        elif re.fullmatch(r"/api/idiomas/[1-9][0-9]{0,18}", ruta):
            ruta_segura = "/api/idiomas/:id"
        else:
            ruta_segura = "/other"

        metodo = self.command if self.command in {
            "GET", "HEAD", "POST", "PATCH", "DELETE"
        } else "OTHER"
        self.log_message(
            "SECURITY event=%s status=%d method=%s route=%s",
            evento,
            estado,
            metodo,
            ruta_segura
        )

    def enviar(self, codigo, contenido, tipo, cabeceras=None):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(contenido)))

        if tipo.startswith("application/json"):
            self.send_header("Cache-Control", "no-store")

        for nombre, valor in cabeceras or []:
            self.send_header(nombre, valor)

        self.end_headers()
        self.wfile.write(contenido)

    def enviar_json(self, codigo, respuesta, cabeceras=None):
        contenido = json.dumps(respuesta, ensure_ascii=False).encode("utf-8")
        self.enviar(
            codigo,
            contenido,
            "application/json; charset=utf-8",
            cabeceras
        )

    def leer_json(self, limite=8192):
        if self.headers.get_content_type() != "application/json":
            self.enviar_json(415, {"error": "El formulario debe enviarse como JSON."})
            return None

        try:
            longitud = int(self.headers.get("Content-Length", "0"))
            if not 0 < longitud <= limite:
                self.enviar_json(400, {"error": "Tamaño de formulario inválido."})
                return None

            formulario = json.loads(self.rfile.read(longitud).decode("utf-8"))
        except (ValueError, UnicodeDecodeError, RecursionError):
            self.enviar_json(400, {"error": "El formulario no se pudo leer."})
            return None

        if not isinstance(formulario, dict):
            self.enviar_json(400, {"error": "El formulario no es válido."})
            return None

        return formulario

    def validar_origen(self):
        origen = self.headers.get("Origin", "")
        partes = urlsplit(origen)
        host = self.headers.get("Host", "")

        if (
            partes.scheme not in ("http", "https")
            or not partes.netloc
            or partes.netloc.lower() != host.lower()
            or partes.path not in ("", "/")
            or partes.query
            or partes.fragment
        ):
            self.registrar_auditoria("access_denied", 403)
            self.enviar_json(403, {"error": "Origen de solicitud no permitido."})
            return False

        return True

    def leer_token_sesion(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None

        cookie = cookies.get(NOMBRE_COOKIE_SESION)
        token = cookie.value if cookie else None
        return token if validar_token(token) else None

    def cookie_sesion(self, token, duracion):
        atributos = [
            f"{NOMBRE_COOKIE_SESION}={token}",
            "Path=/",
            "HttpOnly",
            "SameSite=Strict",
            f"Max-Age={duracion}"
        ]
        if COOKIE_SECURE:
            atributos.append("Secure")
        return "; ".join(atributos)

    def cookie_sesion_vacia(self):
        atributos = [
            f"{NOMBRE_COOKIE_SESION}=",
            "Path=/",
            "HttpOnly",
            "SameSite=Strict",
            "Max-Age=0"
        ]
        if COOKIE_SECURE:
            atributos.append("Secure")
        return "; ".join(atributos)

    def verificar_usuario(self):
        token = self.leer_token_sesion()
        if not token:
            self.registrar_auditoria("access_denied", 401)
            self.enviar_json(401, {"error": "Inicia sesión para realizar esta operación."})
            return None

        try:
            usuario = solicitar_supabase_auth("user", token=token)
        except HTTPError as error:
            if error.code in (400, 401, 403):
                self.registrar_auditoria("access_denied", 401)
                error.close()
                self.enviar_json(
                    401,
                    {"error": "La sesión no es válida. Inicia sesión de nuevo."},
                    [("Set-Cookie", self.cookie_sesion_vacia())]
                )
                return None
            self.error_supabase(error)
            return None
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return None

        usuario_id = usuario.get("id") if isinstance(usuario, dict) else None
        confirmado = (
            usuario.get("email_confirmed_at") or usuario.get("confirmed_at")
            if isinstance(usuario, dict)
            else None
        )
        if (
            not isinstance(usuario_id, str)
            or not re.fullmatch(
                r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
                usuario_id
            )
            or not confirmado
        ):
            self.registrar_auditoria("access_denied", 401)
            self.enviar_json(
                401,
                {"error": "La sesión no es válida. Inicia sesión de nuevo."},
                [("Set-Cookie", self.cookie_sesion_vacia())]
            )
            return None

        return usuario, token

    def manejar_registro(self):
        if not self.validar_origen():
            return

        formulario = self.leer_json()
        if formulario is None:
            return

        email = formulario.get("email")
        password = formulario.get("password")
        username = formulario.get("username", "")
        if (
            not isinstance(email, str)
            or len(email) > 254
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
            or not isinstance(password, str)
            or not validar_password(password)
            or not isinstance(username, str)
            or not 1 <= len(username.strip()) <= 40
        ):
            self.registrar_auditoria("registration_rejected", 400)
            self.enviar_json(400, {
                "error": "Revisa el correo, nombre y los requisitos de contraseña."
            })
            return

        try:
            solicitar_supabase_auth(
                "signup",
                "POST",
                {
                    "email": email.strip().lower(),
                    "password": password,
                    "data": {"username": username.strip()}
                }
            )
        except HTTPError as error:
            if error.code not in (400, 409, 422):
                self.error_supabase(error)
                return
            error.close()
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return

        self.enviar_json(202, {
            "message": "Si el registro puede completarse, recibirás un correo para confirmar la cuenta."
        })

    def manejar_login(self):
        if not self.validar_origen():
            return

        formulario = self.leer_json()
        if formulario is None:
            return

        email = formulario.get("email")
        password = formulario.get("password")
        if (
            not isinstance(email, str)
            or not email.strip()
            or len(email) > 254
            or not isinstance(password, str)
            or not password
            or len(password) > 1024
        ):
            self.registrar_auditoria("auth_failure", 401)
            self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
            return

        clave_intento = (self.client_address[0], email.strip().lower())
        with bloqueo_login:
            estado = intentos_login.get(clave_intento)
            bloqueado = bool(
                estado and time.monotonic() < estado["bloqueado_hasta"]
            )
        if bloqueado:
            self.registrar_auditoria("login_rate_limited", 429)
            self.enviar_json(429, {"error": "Demasiados intentos. Intenta de nuevo en 5 minutos."})
            return

        try:
            sesion = solicitar_supabase_auth(
                "token?grant_type=password",
                "POST",
                {"email": email.strip().lower(), "password": password}
            )
        except HTTPError as error:
            if error.code in (400, 401, 403):
                error.close()
                debe_bloquear = validar_intento_login(clave_intento)
                self.registrar_auditoria("auth_failure", 401)
                if debe_bloquear:
                    self.registrar_auditoria("login_rate_limited", 429)
                    self.enviar_json(429, {
                        "error": "Demasiados intentos. Intenta de nuevo en 5 minutos."
                    })
                else:
                    self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
                return
            self.error_supabase(error)
            return
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return

        token = sesion.get("access_token") if isinstance(sesion, dict) else None
        if not validar_token(token):
            validar_intento_login(clave_intento)
            self.registrar_auditoria("auth_failure", 401)
            self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
            return

        try:
            usuario = solicitar_supabase_auth("user", token=token)
        except HTTPError as error:
            if error.code in (400, 401, 403):
                error.close()
                validar_intento_login(clave_intento)
                self.registrar_auditoria("auth_failure", 401)
                self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
                return
            self.error_supabase(error)
            return
        except (URLError, TimeoutError, ValueError, RuntimeError) as error:
            self.error_supabase(error)
            return

        if not (
            isinstance(usuario, dict)
            and (usuario.get("email_confirmed_at") or usuario.get("confirmed_at"))
        ):
            validar_intento_login(clave_intento)
            self.registrar_auditoria("auth_failure", 401)
            self.enviar_json(401, {"error": "Correo o contraseña incorrectos."})
            return

        validar_intento_login(clave_intento, exitoso=True)
        try:
            duracion = max(1, min(int(sesion.get("expires_in", 3600)), 86400))
        except (TypeError, ValueError):
            duracion = 3600

        self.enviar_json(
            200,
            {"message": "Sesión iniciada."},
            [("Set-Cookie", self.cookie_sesion(token, duracion))]
        )

    def manejar_logout(self):
        if not self.validar_origen():
            return

        token = self.leer_token_sesion()
        if token:
            try:
                solicitar_supabase_auth("logout", "POST", token=token)
            except HTTPError as error:
                if error.code not in (400, 401, 403):
                    self.error_supabase(
                        error,
                        [("Set-Cookie", self.cookie_sesion_vacia())]
                    )
                    return
                error.close()
            except (URLError, TimeoutError, ValueError, RuntimeError) as error:
                self.error_supabase(
                    error,
                    [("Set-Cookie", self.cookie_sesion_vacia())]
                )
                return

        self.enviar_json(
            200,
            {"message": "Sesión cerrada."},
            [("Set-Cookie", self.cookie_sesion_vacia())]
        )

    def error_supabase(self, error, cabeceras=None):
        detalle = error.code if isinstance(error, HTTPError) else type(error).__name__
        if isinstance(error, HTTPError):
            error.close()
        self.log_error("Supabase: %s", detalle)
        self.enviar_json(502, {
            "error": "No se pudo completar la operación. Inténtalo más tarde."
        }, cabeceras)

    # Consultar sugerencias o abrir un archivo de la página
        # Consultar sugerencias o abrir un archivo de la página
    def do_GET(self):
        ruta = urlsplit(self.path).path

        if ruta == "/api/auth/session":
            if not self.verificar_solicitudes():
                self.enviar_json(429, {
                    "error": "Demasiadas solicitudes. Intenta más tarde."
                })
                return

            sesion = self.verificar_usuario()
            if sesion is None:
                return
            usuario, _ = sesion
            self.enviar_json(200, {
                "id": usuario["id"],
                "email": usuario.get("email", "")
            })
            return

        if ruta == "/api/idiomas":

            if not self.verificar_solicitudes():
                self.enviar_json(429, {
                    "error": "Demasiadas solicitudes. Intenta más tarde."
                })
                return

            try:
                sugerencias = consultar_supabase("GET", {
                    "select": "id,carrera,especializacion,idioma,motivo",
                    "order": "id.desc"
                })
            except (URLError, TimeoutError, ValueError) as error:
                self.error_supabase(error)
                return

            self.enviar_json(200, {**datos, "sugerencias": sugerencias})
            return

        if ruta not in archivos:
            self.send_error(404, "Ruta no encontrada")
            return

        nombre, tipo = archivos[ruta]

        try:
            contenido = (carpeta / nombre).read_bytes()
        except FileNotFoundError:
            self.send_error(404, "Archivo no encontrado")
            return

        self.enviar(200, contenido, tipo)

    def do_HEAD(self):
        class OmitirCuerpo:
            def __init__(self, salida):
                self.salida = salida
                self.cabeceras_enviadas = False

            def write(self, contenido):
                if not self.cabeceras_enviadas:
                    self.cabeceras_enviadas = True
                    return self.salida.write(contenido)
                return len(contenido)

            def flush(self):
                self.salida.flush()

        salida_original = self.wfile
        comando_original = self.command
        self.wfile = OmitirCuerpo(salida_original)
        self.command = "GET"

        try:
            self.do_GET()
        finally:
            self.wfile = salida_original
            self.command = comando_original

    # Insertar una sugerencia
    def do_POST(self):

        if not self.verificar_solicitudes():
            self.enviar_json(429, {
                "error": "Demasiadas solicitudes. Intenta más tarde."
            })
            return

        ruta = urlsplit(self.path).path
        if ruta == "/api/auth/register":
            self.manejar_registro()
            return
        if ruta == "/api/auth/login":
            self.manejar_login()
            return
        if ruta == "/api/auth/logout":
            self.manejar_logout()
            return
        if ruta != "/api/idiomas":
            self.enviar_json(404, {"error": "Ruta no encontrada."})
            return

        if not self.validar_origen():
            return

        sesion = self.verificar_usuario()
        if sesion is None:
            self.registrar_auditoria("unauthorized_operation", 401)
            return
        usuario, token = sesion

        self.guardar_sugerencia(
            "POST",
            {"select": "id,carrera,especializacion,idioma,motivo"},
            usuario["id"],
            token
        )

    # Actualizar o borrar una sugerencia por su ID
    def do_PATCH(self):

        if not self.verificar_solicitudes():
            self.enviar_json(429, {
                "error": "Demasiadas solicitudes. Intenta más tarde."
            })
            return

        if not self.validar_origen():
            return

        sesion = self.verificar_usuario()
        if sesion is None:
            self.registrar_auditoria("unauthorized_operation", 401)
            return
        usuario, token = sesion

        self.cambiar_sugerencia("PATCH", usuario["id"], token)

    def do_DELETE(self):

        if not self.verificar_solicitudes():
            self.enviar_json(429, {
                "error": "Demasiadas solicitudes. Intenta más tarde."
            })
            return

        if not self.validar_origen():
            return

        sesion = self.verificar_usuario()
        if sesion is None:
            self.registrar_auditoria("unauthorized_operation", 401)
            return
        usuario, token = sesion

        self.cambiar_sugerencia("DELETE", usuario["id"], token)

    def cambiar_sugerencia(self, metodo, usuario_id, token):
        ruta = urlsplit(self.path).path
        coincidencia = re.fullmatch(r"/api/idiomas/([1-9][0-9]{0,18})", ruta)

        if not coincidencia or int(coincidencia[1]) > 9223372036854775807:
            self.enviar_json(404, {"error": "Ruta no encontrada."})
            return

        filtro = {
            "id": "eq." + coincidencia[1],
            "user_id": "eq." + usuario_id,
            "select": "id,carrera,especializacion,idioma,motivo"
        }

        if metodo == "PATCH":
            self.guardar_sugerencia(metodo, filtro, usuario_id, token)
        else:
            self.enviar_cambio(metodo, filtro, token=token)

    def guardar_sugerencia(self, metodo, filtro, usuario_id, token):
        formulario = self.leer_json()
        if formulario is None:
            return

        sugerencia = {}

        for campo, limite in campos.items():
            valor = formulario.get(campo)

            if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > limite:
                self.enviar_json(400, {
                    "error": f"Revisa el campo {campo}. Máximo: {limite} caracteres."
                })
                return

            sugerencia[campo] = valor.strip()

        if metodo == "POST":
            sugerencia["user_id"] = usuario_id

        self.enviar_cambio(metodo, filtro, sugerencia, token)

    def enviar_cambio(self, metodo, filtro, sugerencia=None, token=None):
        try:
            filas = consultar_supabase(metodo, filtro, sugerencia, token)
        except (URLError, TimeoutError, ValueError) as error:
            if (
                metodo in ("PATCH", "DELETE")
                and isinstance(error, HTTPError)
                and error.code in (401, 403)
            ):
                self.registrar_auditoria("unauthorized_operation", error.code)
            self.error_supabase(error)
            return

        if not filas:
            if metodo in ("PATCH", "DELETE"):
                self.registrar_auditoria("unauthorized_operation", 404)
            self.enviar_json(404, {"error": "La sugerencia ya no existe."})
            return

        codigo = 201 if metodo == "POST" else 200
        self.enviar_json(codigo, filas[0])


if __name__ == "__main__":
    if not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", supabase_url):
        raise SystemExit("Configura SUPABASE_URL con la URL de tu proyecto.")

#<<<<<<< HEAD
#    with HTTPServer(("127.0.0.1", 3000), PaginaIdiomas) as servidor:
#        print("Abre http://127.0.0.1:3000 en tu navegador", flush=True)
#        #print("https://edy-hoi.github.io/Desarrolloweb_hou/ en tu navegador", flush=True)
#=======
#    if not supabase_key.startswith("sb_secret_"):
#        raise SystemExit("Configura SUPABASE_SECRET_KEY en Codespaces.")

#    with HTTPServer(("0.0.0.0", 3000), PaginaIdiomas) as servidor:
#        print("Abre la página desde el puerto 3000 de Codespaces.", flush=True)
#>>>>>>> 4ba7589 (Corrige servidor web y soporte HEAD)

    if not supabase_public_key.startswith("sb_publishable_"):
        raise SystemExit("Configura SUPABASE_PUBLISHABLE_KEY.")

    try:
        puerto = int(os.environ.get("PORT", "3000"))
    except ValueError as error:
        raise SystemExit("PORT debe ser un número entero.") from error

    if not 1 <= puerto <= 65535:
        raise SystemExit("PORT debe estar entre 1 y 65535.")

    with ThreadingHTTPServer(("0.0.0.0", puerto), PaginaIdiomas) as servidor:
        print(f"Servidor iniciado en el puerto {puerto}.", flush=True)

#=======
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")
>>>>>>> origin/main
