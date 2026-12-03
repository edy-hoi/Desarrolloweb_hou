import io
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import server


USER_ID = "2c8869b8-d9e8-4ed1-8c56-b1484eab9901"
USER = {
    "id": USER_ID,
    "email": "persona@example.test",
    "email_confirmed_at": "2026-01-01T00:00:00Z"
}
SUGERENCIA = {
    "id": 73,
    "carrera": "Tecnología",
    "especializacion": "Robótica",
    "idioma": "Alemán",
    "motivo": "Para acceder a documentación."
}


class HandlerSinLogs(server.PaginaIdiomas):
    def log_message(self, formato, *args):
        pass


class RespuestaSupabaseFalsa:
    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, traza):
        return False

    def read(self):
        return b'[{"id":73}]'


class SeguridadApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), HandlerSinLogs)
        cls.hilo = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.hilo.start()
        cls.base_url = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.hilo.join()

    def setUp(self):
        with server.bloqueo_solicitudes:
            server.solicitudes.clear()
        with server.bloqueo_login:
            server.intentos_login.clear()

    def solicitar(self, ruta, metodo="GET", cuerpo=None, autenticado=False):
        datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
        cabeceras = {
            "Origin": self.base_url,
            "Content-Type": "application/json"
        }
        if autenticado:
            cabeceras["Cookie"] = f"{server.NOMBRE_COOKIE_SESION}=token-prueba"

        request = Request(
            self.base_url + ruta,
            data=datos,
            headers=cabeceras,
            method=metodo
        )
        try:
            respuesta = urlopen(request, timeout=3)
        except HTTPError as error:
            respuesta = error

        contenido = respuesta.read()
        cuerpo_json = json.loads(contenido) if contenido else {}
        resultado = (respuesta.status, respuesta.headers, cuerpo_json)
        respuesta.close()
        return resultado

    def test_password_policy_requires_all_categories(self):
        self.assertTrue(server.validar_password("ClaveSegura8!"))
        for password in (
            "clavesegura8!",
            "CLAVESEGURA8!",
            "ClaveSegura!",
            "ClaveSegura8"
        ):
            with self.subTest(password=password):
                self.assertFalse(server.validar_password(password))

    def test_all_write_methods_reject_missing_session(self):
        calls = (
            ("/api/idiomas", "POST", SUGERENCIA),
            ("/api/idiomas/7", "PATCH", SUGERENCIA),
            ("/api/idiomas/7", "DELETE", None)
        )
        with patch.object(server, "consultar_supabase") as consulta:
            for ruta, metodo, cuerpo in calls:
                status, _, respuesta = self.solicitar(ruta, metodo, cuerpo)
                self.assertEqual(status, 401)
                self.assertIn("error", respuesta)
            consulta.assert_not_called()

    def test_post_sets_owner_from_verified_user(self):
        with (
            patch.object(server, "solicitar_supabase_auth", return_value=USER),
            patch.object(server, "consultar_supabase", return_value=[SUGERENCIA]) as consulta
        ):
            status, _, _ = self.solicitar(
                "/api/idiomas",
                "POST",
                SUGERENCIA,
                autenticado=True
            )

        self.assertEqual(status, 201)
        payload = consulta.call_args.args[2]
        self.assertEqual(payload["user_id"], USER_ID)
        self.assertNotIn("user_id", consulta.call_args.args[1])
        self.assertEqual(consulta.call_args.args[3], "token-prueba")

    def test_crud_uses_publishable_key_and_verified_user_token(self):
        with (
            patch.object(server, "supabase_public_key", "sb_publishable_test"),
            patch.object(server, "urlopen", return_value=RespuestaSupabaseFalsa()) as llamada
        ):
            server.consultar_supabase(
                "PATCH",
                {"id": "eq.73", "user_id": f"eq.{USER_ID}"},
                SUGERENCIA,
                "token-prueba"
            )

        peticion = llamada.call_args.args[0]
        self.assertEqual(peticion.get_header("Apikey"), "sb_publishable_test")
        self.assertEqual(peticion.get_header("Authorization"), "Bearer token-prueba")

    def test_registration_uses_supabase_auth_and_returns_generic_message(self):
        with patch.object(server, "solicitar_supabase_auth", return_value={}) as registro:
            status, _, respuesta = self.solicitar(
                "/api/auth/register",
                "POST",
                {
                    "username": "Persona",
                    "email": USER["email"],
                    "password": "ClaveSegura8!"
                }
            )

        self.assertEqual(status, 202)
        self.assertNotIn(USER["email"], respuesta["message"])
        self.assertEqual(registro.call_args.args[0], "signup")

    def test_unconfirmed_login_does_not_create_session_cookie(self):
        def supabase_auth(ruta, metodo="GET", datos_envio=None, token=None):
            if ruta == "token?grant_type=password":
                return {"access_token": "token-prueba", "expires_in": 900}
            return {"id": USER_ID, "email_confirmed_at": None, "confirmed_at": None}

        with patch.object(server, "solicitar_supabase_auth", side_effect=supabase_auth):
            status, headers, respuesta = self.solicitar(
                "/api/auth/login",
                "POST",
                {"email": USER["email"], "password": "ClaveSegura8!"}
            )

        self.assertEqual(status, 401)
        self.assertNotIn("Set-Cookie", headers)
        self.assertEqual(respuesta["error"], "Correo o contraseña incorrectos.")

    def test_logout_clears_cookie_even_if_supabase_is_unavailable(self):
        with patch.object(
            server,
            "solicitar_supabase_auth",
            side_effect=server.URLError("offline")
        ):
            status, headers, _ = self.solicitar(
                "/api/auth/logout",
                "POST",
                autenticado=True
            )

        self.assertEqual(status, 502)
        self.assertIn("Max-Age=0", headers["Set-Cookie"])

    def test_patch_and_delete_filter_by_verified_owner(self):
        for method in ("PATCH", "DELETE"):
            with self.subTest(method=method):
                with (
                    patch.object(server, "solicitar_supabase_auth", return_value=USER),
                    patch.object(server, "consultar_supabase", return_value=[SUGERENCIA]) as consulta
                ):
                    status, _, _ = self.solicitar(
                        "/api/idiomas/73",
                        method,
                        SUGERENCIA if method == "PATCH" else None,
                        autenticado=True
                    )

                self.assertEqual(status, 200)
                filtros = consulta.call_args.args[1]
                self.assertEqual(filtros["id"], "eq.73")
                self.assertEqual(filtros["user_id"], f"eq.{USER_ID}")
                self.assertEqual(consulta.call_args.args[3], "token-prueba")

    def test_foreign_record_is_not_found_for_authenticated_user(self):
        with (
            patch.object(server, "solicitar_supabase_auth", return_value=USER),
            patch.object(server, "consultar_supabase", return_value=[]) as consulta
        ):
            status, _, respuesta = self.solicitar(
                "/api/idiomas/99",
                "DELETE",
                autenticado=True
            )

        self.assertEqual(status, 404)
        self.assertIn("user_id", consulta.call_args.args[1])
        self.assertEqual(respuesta["error"], "La sugerencia ya no existe.")

    def test_login_locks_after_four_failed_attempts(self):
        error_login = HTTPError(
            "https://supabase.example/auth",
            400,
            "invalid credentials",
            {},
            io.BytesIO(b"{}")
        )
        with patch.object(
            server,
            "solicitar_supabase_auth",
            side_effect=error_login
        ) as autenticar:
            statuses = [
                self.solicitar(
                    "/api/auth/login",
                    "POST",
                    {"email": "persona@example.test", "password": "incorrecta"}
                )[0]
                for _ in range(5)
            ]

        self.assertEqual(statuses, [401, 401, 401, 429, 429])
        self.assertEqual(autenticar.call_count, 4)

    def test_failed_login_lock_expires_after_five_minutes(self):
        with patch("server.time.monotonic", side_effect=[100, 101, 102, 103, 402, 403]):
            self.assertEqual(
                [server.validar_intento_login(("127.0.0.1", "persona@example.test"))
                 for _ in range(4)],
                [False, False, False, True]
            )
            self.assertTrue(
                server.validar_intento_login(("127.0.0.1", "persona@example.test"))
            )
            self.assertFalse(
                server.validar_intento_login(("127.0.0.1", "persona@example.test"))
            )

    def test_login_sets_http_only_same_site_cookie_without_returning_token(self):
        def supabase_auth(ruta, metodo="GET", datos_envio=None, token=None):
            if ruta == "token?grant_type=password":
                return {"access_token": "token-prueba", "expires_in": 900}
            return USER

        with patch.object(server, "solicitar_supabase_auth", side_effect=supabase_auth):
            status, headers, respuesta = self.solicitar(
                "/api/auth/login",
                "POST",
                {"email": USER["email"], "password": "ClaveSegura8!"}
            )

        cookie = headers["Set-Cookie"]
        self.assertEqual(status, 200)
        self.assertNotIn("token-prueba", json.dumps(respuesta))
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertIn("Max-Age=900", cookie)
        self.assertEqual("Secure" in cookie, server.COOKIE_SECURE)

    def test_rejects_cross_origin_write(self):
        with patch.object(server, "solicitar_supabase_auth") as autenticar:
            request = Request(
                self.base_url + "/api/idiomas",
                data=json.dumps(SUGERENCIA).encode("utf-8"),
                headers={
                    "Origin": "https://attacker.example",
                    "Host": f"127.0.0.1:{self.httpd.server_port}",
                    "Content-Type": "application/json",
                    "Cookie": f"{server.NOMBRE_COOKIE_SESION}=token-prueba"
                },
                method="POST"
            )
            try:
                respuesta = urlopen(request, timeout=3)
            except HTTPError as error:
                respuesta = error

        self.assertEqual(respuesta.status, 403)
        respuesta.close()
        autenticar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
