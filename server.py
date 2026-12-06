import json
import os
import time
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

carpeta = Path(__file__).resolve().parent
supabase_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
supabase_key = os.environ.get("SUPABASE_SECRET_KEY", "").strip()
supabase_public = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()

campos = {
    "carrera": 80,
    "especializacion": 100,
    "idioma": 60,
    "motivo": 300
}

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

# Conexión con Supabase Auth
def consultar_auth(ruta, metodo="GET", datos_envio=None, token=None):
    url = f"{supabase_url}/auth/v1/{ruta}"

    cabeceras = {
        "apikey": supabase_public,
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    if token:
        cabeceras["Authorization"] = f"Bearer {token}"

    contenido = None

    if datos_envio is not None:
        contenido = json.dumps(datos_envio).encode("utf-8")

    peticion = Request(
        url,
        data=contenido,
        headers=cabeceras,
        method=metodo
    )

    with urlopen(peticion, timeout=10) as respuesta:
        contenido = respuesta.read()
        return json.loads(contenido) if contenido else {}


# Verificar la identidad del usuario
def verificar_usuario(token):
    if not token:
        return None

    try:
        usuario = consultar_auth("user", token=token)
        return usuario.get("id")

    except (URLError, TimeoutError, ValueError):
        return None

# Consultar sugerencias respetando los permisos del usuario
def consultar_supabase(metodo, filtros, datos_envio=None, token=None):

    url = f"{supabase_url}/rest/v1/sugerencias?{urlencode(filtros)}"

    cabeceras = {
        "apikey": supabase_public,
        "Accept": "application/json"
    }

    if token:
        cabeceras["Authorization"] = f"Bearer {token}"

    contenido = None

    if metodo != "GET":
        cabeceras["Prefer"] = "return=representation"

    if datos_envio is not None:
        cabeceras["Content-Type"] = "application/json"
        contenido = json.dumps(datos_envio).encode("utf-8")

    peticion = Request(
        url,
        data=contenido,
        headers=cabeceras,
        method=metodo
    )

    with urlopen(peticion, timeout=10) as respuesta:
        filas = json.load(respuesta)

        for fila in filas:
            fila["id"] = str(fila["id"])

        return filas


class PaginaIdiomas(BaseHTTPRequestHandler):

    # Seguridad de inicio de sesión

    intentos_fallidos = {}

    MAX_INTENTOS = 4
    TIEMPO_BLOQUEO = 300

    def enviar(self, codigo, contenido, tipo):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(contenido)))
        self.send_header("X-Content-Type-Options", "nosniff")

        if tipo.startswith("application/json"):
            self.send_header("Cache-Control", "no-store")

        self.end_headers()
        self.wfile.write(contenido)

    def consultar_perfil(self):
        token = self.obtener_token()

        if not token:
            self.enviar_json(401, {
                "error": "Debes iniciar sesión."
            })
            return

        try:
            usuario = consultar_auth("user", token=token)

            self.enviar_json(200, {
                "correo": usuario.get("email", ""),
                "nombre": usuario.get("user_metadata", {}).get("nombre", "")
            })

        except HTTPError:
            self.enviar_json(401, {
                "error": "Sesión inválida o vencida."
            })

        except (URLError, TimeoutError, ValueError):
            self.enviar_json(502, {
                "error": "No se pudo consultar el perfil."
            })

        # Obtener el token del usuario
    def obtener_token(self):
        autorizacion = self.headers.get("Authorization", "")

        if autorizacion.startswith("Bearer "):
            return autorizacion[7:].strip()

        return None

    # Leer datos JSON
    def leer_json(self):
        try:
            longitud = int(self.headers.get("Content-Length", "0"))

            if not 0 < longitud <= 8192:
                return None

            datos = json.loads(
                self.rfile.read(longitud).decode("utf-8")
            )

            return datos if isinstance(datos, dict) else None

        except (ValueError, RecursionError):
            return None

    # Validar contraseña
    def validar_clave(self, clave):
        return (
            isinstance(clave, str)
            and 8 <= len(clave) <= 128
            and re.search(r"[A-ZÁÉÍÓÚÑ]", clave)
            and re.search(r"[a-záéíóúñ]", clave)
            and re.search(r"[#$%&^!@*?+=_-]", clave)
        )

    # Registrar usuario
    def registrar_usuario(self):
        formulario = self.leer_json()

        if formulario is None:
            self.enviar_json(400, {"error": "Datos inválidos."})
            return

        nombre = formulario.get("nombre", "")
        correo = formulario.get("correo", "")
        clave = formulario.get("clave", "")

        if (
            not isinstance(nombre, str)
            or not nombre.strip()
            or len(nombre) > 80
            or not isinstance(correo, str)
            or "@" not in correo
            or len(correo) > 254
            or not self.validar_clave(clave)
        ):
            self.enviar_json(400, {
                "error": "Revisa los datos y la contraseña."
            })
            return

        try:
            consultar_auth("signup", "POST", {
                "email": correo.strip(),
                "password": clave,
                "data": {"nombre": nombre.strip()}
            })

            self.enviar_json(201, {
                "mensaje": "Revisa tu correo para confirmar tu cuenta."
            })

        except HTTPError as error:
            self.enviar_json(
                429 if error.code == 429 else 400,
                {"error": "No se pudo completar el registro."}
            )

        except (URLError, TimeoutError, ValueError):
            self.enviar_json(502, {
                "error": "No se pudo conectar con Supabase."
            })

        def cerrar_sesion(self):

            token = self.obtener_token()

        if not token:
            self.enviar_json(401, {
                "error": "No hay una sesión activa."
            })
            return

        try:
            consultar_auth(
                "logout?scope=local",
                "POST",
                token=token
            )

            self.enviar_json(200, {
                "mensaje": "Sesión cerrada correctamente."
            })

        except HTTPError as error:
            self.enviar_json(
                401 if error.code == 401 else 502,
                {"error": "No se pudo cerrar la sesión."}
            )

        except (URLError, TimeoutError, ValueError):
            self.enviar_json(502, {
                "error": "Error de conexión."
            })

    # Iniciar sesión
    
    def iniciar_sesion(self):

        formulario = self.leer_json()

        if formulario is None:
            self.enviar_json(400, {
                "error": "Datos inválidos."
            })
            return

        correo = formulario.get("correo", "")
        clave = formulario.get("clave", "")

        if not isinstance(correo, str) or not isinstance(clave, str):
            self.enviar_json(400, {
                "error": "Datos inválidos."
            })
            return

        correo = correo.strip().lower()
        ahora = time.monotonic()

        if not correo or len(correo) > 254 or not clave:
            self.enviar_json(400, {
                "error": "Revisa tus datos."
            })
            return

        # Limpiar registros vencidos
        for cuenta, registro in list(intentos_fallidos.items()):
            if ahora >= registro["vence"]:
                intentos_fallidos.pop(cuenta, None)

        # Consultar intentos anteriores
        registro = intentos_fallidos.get(correo, {
            "intentos": 0,
            "vence": ahora + TIEMPO_BLOQUEO
        })

        # Comprobar bloqueo
        if registro["intentos"] >= MAX_INTENTOS:

            segundos = max(1, int(registro["vence"] - ahora) + 1)

            self.enviar_json(429, {
                "error": f"Acceso bloqueado. Espera {segundos} segundos."
            })
            return

        try:

            sesion = consultar_auth(
                "token?grant_type=password",
                "POST",
                {
                    "email": correo,
                    "password": clave
                }
            )

            # Eliminar intentos si inicia sesión correctamente
            intentos_fallidos.pop(correo, None)

            self.enviar_json(200, sesion)

        except HTTPError as error:

            if error.code == 429:
                self.enviar_json(429, {
                    "error": "Demasiados intentos. Intenta más tarde."
                })
                return

            if error.code not in (400, 401):
                self.enviar_json(502, {
                    "error": "No se pudo completar el acceso."
                })
                return

            registro["intentos"] += 1

            restantes = MAX_INTENTOS - registro["intentos"]

            if restantes <= 0:

                registro["vence"] = time.monotonic() + TIEMPO_BLOQUEO
                intentos_fallidos[correo] = registro

                self.enviar_json(429, {
                    "error": "Cuenta bloqueada durante 5 minutos."
                })

            else:

                intentos_fallidos[correo] = registro

                self.enviar_json(401, {
                    "error": f"Acceso incorrecto. Intentos restantes: {restantes}."
                })

        except (URLError, TimeoutError, ValueError):

            self.enviar_json(502, {
                "error": "No se pudo conectar con Supabase."
            })


    # Cambiar contraseña
    
    def cambiar_clave(self):

        token = self.obtener_token()
        usuario = verificar_usuario(token)

        if not usuario:
            self.enviar_json(401, {
                "error": "Debes iniciar sesión."
            })
            return

        formulario = self.leer_json()

        if formulario is None:
            self.enviar_json(400, {
                "error": "Datos inválidos."
            })
            return

        actual = formulario.get("actual", "")
        clave = formulario.get("clave", "")

        if not isinstance(actual, str) or not actual:
            self.enviar_json(400, {
                "error": "Ingresa tu contraseña actual."
            })
            return

        if not self.validar_clave(clave):
            self.enviar_json(400, {
                "error": "La nueva contraseña no cumple los requisitos."
            })
            return

        try:
            perfil = consultar_auth("user", token=token)

            # Comprobar contraseña actual
            comprobacion = consultar_auth(
                "token?grant_type=password",
                "POST",
                {
                    "email": perfil["email"],
                    "password": actual
                }
            )

            # Verificar identidad
            if comprobacion.get("user", {}).get("id") != usuario:
                self.enviar_json(403, {
                    "error": "No se pudo verificar la identidad."
                })
                return

            # Actualizar contraseña
            consultar_auth(
                "user",
                "PUT",
                {"password": clave},
                comprobacion["access_token"]
            )

            self.enviar_json(200, {
                "mensaje": "Contraseña actualizada correctamente."
            })

        except HTTPError as error:
            self.enviar_json(
                429 if error.code == 429 else 400,
                {"error": "No se pudo cambiar la contraseña. Revisa tus datos."}
            )

        except (URLError, TimeoutError, ValueError, KeyError):
            self.enviar_json(502, {
                "error": "No se pudo completar la operación."
            })


    def enviar_json(self, codigo, respuesta):
        contenido = json.dumps(respuesta, ensure_ascii=False).encode("utf-8")
        self.enviar(codigo, contenido, "application/json; charset=utf-8")

    def error_supabase(self, error):
        detalle = error.code if isinstance(error, HTTPError) else type(error).__name__
        self.log_error("Supabase: %s", detalle)
        self.enviar_json(502, {
            "error": "Supabase no pudo completar la operación. Revisa la terminal."
        })

    # Consultar sugerencias o abrir un archivo de la página
    def do_GET(self):
        ruta = urlsplit(self.path).path

        if ruta == "/api/idiomas":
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

        if ruta == "/api/mis-sugerencias":
            self.mis_sugerencias()
            return

    def consultar_perfil(self):
        token = self.obtener_token()

        if not token:
            self.enviar_json(401, {
                "error": "Debes iniciar sesión."
            })
            return

        try:
            usuario = consultar_auth("user", token=token)

            self.enviar_json(200, {
                "correo": usuario.get("email", ""),
                "nombre": usuario.get("user_metadata", {}).get("nombre", "")
            })

        except HTTPError:
            self.enviar_json(401, {
                "error": "Sesión inválida o vencida."
            })

        except (URLError, TimeoutError, ValueError):
            self.enviar_json(502, {
                "error": "No se pudo consultar el perfil."
            })
    # Insertar una sugerencia
    def do_POST(self):
        ##--------------------------##
        ruta = urlsplit(self.path).path

        if ruta == "/api/perfil":
            self.consultar_perfil()
            return

        if ruta == "/api/logout":
            self.cerrar_sesion()
            return
        ##---------------------------##
        
        if ruta == "/api/registro":
            self.registrar_usuario()

        elif ruta == "/api/login":
            self.iniciar_sesion()

        elif ruta == "/api/cambiar-clave":
            self.cambiar_clave()

        elif ruta == "/api/idiomas":
            self.guardar_sugerencia("POST", {})

        else:
            self.enviar_json(404, {
                "error": "Ruta no encontrada."
            })

    # Actualizar o borrar una sugerencia por su ID
    def do_PATCH(self):
        self.cambiar_sugerencia("PATCH")

    def do_DELETE(self):
        self.cambiar_sugerencia("DELETE")

    def cambiar_sugerencia(self, metodo):
        ruta = urlsplit(self.path).path
        coincidencia = re.fullmatch(r"/api/idiomas/([1-9][0-9]{0,18})", ruta)

        if not coincidencia or int(coincidencia[1]) > 9223372036854775807:
            self.enviar_json(404, {"error": "Ruta no encontrada."})
            return

        filtro = {"id": "eq." + coincidencia[1]}

        if metodo == "PATCH":
            self.guardar_sugerencia(metodo, filtro)
        else:
            self.enviar_cambio(metodo, filtro)

    def guardar_sugerencia(self, metodo, filtro):
        if self.headers.get_content_type() != "application/json":
            self.enviar_json(415, {"error": "El formulario debe enviarse como JSON."})
            return

        try:
            longitud = int(self.headers.get("Content-Length", "0"))

            if not 0 < longitud <= 8192:
                self.enviar_json(400, {"error": "Tamaño de formulario inválido."})
                return

            formulario = json.loads(self.rfile.read(longitud).decode("utf-8"))
        except (ValueError, RecursionError):
            self.enviar_json(400, {"error": "El formulario no se pudo leer."})
            return

        if not isinstance(formulario, dict):
            self.enviar_json(400, {"error": "El formulario no es válido."})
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

        self.enviar_cambio(metodo, filtro, sugerencia)

    def enviar_cambio(self, metodo, filtro, sugerencia=None):

        token = self.obtener_token()
        usuario = verificar_usuario(token)

        if not usuario:
            self.enviar_json(401, {
                "error": "Debes iniciar sesión."
            })
            return

        if metodo == "POST":
            sugerencia["user_id"] = usuario

        elif metodo in ("PATCH", "DELETE"):
            filtro["user_id"] = "eq." + usuario

        try:
            filas = consultar_supabase(
                metodo,
                filtro,
                sugerencia,
                token
            )

        except (URLError, TimeoutError, ValueError) as error:
            self.error_supabase(error)
            return

        if not filas:
            self.enviar_json(404, {
                "error": "La sugerencia no existe o no te pertenece."
            })
            return

        codigo = 201 if metodo == "POST" else 200

        self.enviar_json(codigo, filas[0])

        # Consultar sugerencias del usuario
    def mis_sugerencias(self):

        token = self.obtener_token()
        usuario = verificar_usuario(token)

        if not usuario:
            self.enviar_json(401, {
                "error": "Debes iniciar sesión."
            })
            return

        try:
            sugerencias = consultar_supabase(
                "GET",
                {
                    "select": "id,carrera,especializacion,idioma,motivo",
                    "user_id": "eq." + usuario,
                    "order": "id.desc"
                },
                token=token
            )

            self.enviar_json(200, {
                "sugerencias": sugerencias
            })

        except (URLError, TimeoutError, ValueError) as error:
            self.error_supabase(error)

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

    if not supabase_key.startswith("sb_secret_"):
        raise SystemExit("Configura SUPABASE_SECRET_KEY en Codespaces.")

    with HTTPServer(("0.0.0.0", 3000), PaginaIdiomas) as servidor:
        print("Abre la página desde el puerto 3000 de Codespaces.", flush=True)

#=======
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")