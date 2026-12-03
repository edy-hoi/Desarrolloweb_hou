# Revisión e implementación de seguridad

Fecha de revisión: 2026-12-02

## Alcance

La auditoría inicial fue estática. La implementación de esta fase cubre
autenticación Supabase y autorización por propietario para las operaciones de
sugerencias. Las pruebas fueron locales y usaron respuestas simuladas; no se
usaron credenciales reales ni se hicieron cambios en Supabase o Render.

## Hallazgos identificados

| Severidad | Estado inicial | Hallazgo |
|---|---|---|
| Media | Corregido en la aplicación; migración pendiente | `PATCH` y `DELETE` aceptaban un ID sin autenticar al usuario ni validar la propiedad del registro. |

La auditoría no pudo confirmar la configuración de RLS, los permisos reales, el
ajuste de confirmación de correo, las claves configuradas ni el despliegue de
Render porque esos recursos no están versionados en el repositorio. También
detectó que la autenticación no estaba conectada y que `POST` no requería
autenticación; ambos puntos se han cubierto en esta fase.

## Protecciones implementadas

- Registro e inicio/cierre de sesión conectados con Supabase Auth desde el
  servidor. Los mensajes de autenticación no revelan si el correo está
  registrado.
- Política de contraseña comprobada en JavaScript y Python: mínimo ocho
  caracteres, mayúscula, minúscula, número y símbolo.
- Confirmación de correo comprobada al validar el usuario. Supabase también
  debe tener habilitada la confirmación de correo en la configuración del
  proyecto.
- Bloqueo del lado servidor durante cinco minutos al alcanzar cuatro intentos
  fallidos para la combinación de IP y correo.
- Sesión en cookie `HttpOnly`, `SameSite=Strict` y `Secure` por defecto. Para
  pruebas únicamente en `localhost` HTTP, `SESSION_COOKIE_SECURE=false` cambia
  el nombre de cookie y desactiva `Secure`.
- No se guarda contraseña ni token en `localStorage`. El servidor valida el
  token con Supabase Auth en cada solicitud protegida.
- `POST`, `PATCH` y `DELETE` exigen sesión confirmada y validación de origen.
  `POST` asigna `user_id` en el servidor; `PATCH` y `DELETE` filtran por el ID
  del registro y el propietario autenticado.
- Las operaciones de datos usan la clave publicable junto con el token del
  usuario, no la clave secreta privilegiada. Así RLS puede aplicarse también a
  las solicitudes de escritura.
- Se preparó una migración aditiva en
  `supabase/migrations/20261202210000_add_sugerencias_owner.sql`. Añade el
  propietario nullable, conserva las filas existentes, mantiene lectura
  pública y define políticas de escritura por propietario. **No se ejecutó.**
- Los errores mostrados al usuario son genéricos; la respuesta de Auth no se
  registra con contraseñas, tokens ni claves.

## Pruebas y resultados

Ejecutado localmente:

```text
python -W error::ResourceWarning -m unittest discover -s tests -v
Ran 13 tests — OK
python -m py_compile server.py tests/test_server_security.py — OK
node --check acceso.js — OK
node --check script.js — OK
git diff --check (respetando CRLF existente) — OK
```

Las pruebas cubren rechazo de escrituras sin sesión, creación con propietario
verificado, filtros de propietario en `PATCH` y `DELETE`, ausencia de acceso a
un registro ajeno, clave publicable más token del usuario en CRUD, política de
contraseña, errores genéricos, correo sin confirmar, cookie de sesión, CSRF por
origen y bloqueo/expiración de intentos.

No se ejecutaron pruebas contra una instancia real de Supabase ni pruebas de
penetración. La migración SQL solo se revisó estáticamente.

## Riesgos y tareas pendientes

- **Antes del despliegue:** revisar el esquema y las políticas existentes,
  después aplicar la migración manualmente. Hasta entonces, `user_id` puede no
  existir y las escrituras autenticadas pueden fallar. No se debe asumir que
  RLS quedó configurado solo por tener este archivo.
- Las sugerencias anteriores quedan con `user_id = NULL`; se conservan, pero
  ningún usuario podrá modificarlas o eliminarlas hasta que se asigne un
  propietario mediante un procedimiento validado.
- Habilitar y comprobar confirmación de correo en Supabase, y verificar el
  correo de prueba en el entorno académico.
- El bloqueo de login y el rate limiting existentes se guardan en memoria del
  proceso. Se reinician al reiniciar el servidor y no se comparten entre varias
  instancias.
- La dirección usada para limitar intentos es `client_address`. Debe verificarse
  el comportamiento real detrás del proxy de Render; no se confía en
  `X-Forwarded-For`.
- No se añadieron registros de auditoría específicos para intentos fallidos,
  accesos denegados ni modificaciones/eliminaciones; los logs actuales cubren
  errores de Supabase sin registrar credenciales.
- La CSP y una revisión automatizada de dependencias siguen pendientes. Se
  añadieron pruebas focales locales, pero no se probaron servicios reales.
  El servidor usa el puerto `PORT` cuando está definido (y `3000` localmente),
  pero no se validó el despliegue Render ni si `ThreadingHTTPServer` es adecuado
  como servidor de producción.
- GitHub Pages solo publica archivos estáticos y no ejecuta la API Python.
  Autenticación y CRUD requieren un despliegue backend compatible.

Esta implementación mejora controles concretos, pero no permite afirmar que la
aplicación sea completamente segura.
