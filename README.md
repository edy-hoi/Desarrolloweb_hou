# Idiomas y tu futuro

Sitio informativo en español para orientar a estudiantes y personas que están
explorando cómo aprender otro idioma puede relacionarse con sus intereses,
estudios y metas profesionales.

## Archivos

- `index.html`: contenido y estructura semántica de la página.
- `front.css`: estilos adaptables para escritorio y dispositivos móviles.
- `assets/globo-terraqueo-multilingue.png`: imagen incluida localmente para que
  también se muestre en el sitio publicado.

## Ejecutar localmente

La autenticación y las sugerencias requieren el servidor Python y un proyecto
Supabase. Configura estas variables en el entorno local, sin guardar claves en
el repositorio:

- `SUPABASE_URL`: URL HTTPS del proyecto.
- `SUPABASE_PUBLISHABLE_KEY`: clave publicable `sb_publishable_...`.
- `SESSION_COOKIE_SECURE`: debe ser `true` en despliegues HTTPS. Para probar
  exclusivamente en `localhost` por HTTP, puede establecerse en `false`.

La aplicación no necesita `SUPABASE_SECRET_KEY`: las operaciones protegidas
usan el token del usuario junto con la clave publicable y las políticas RLS.
No agregues la clave secreta al frontend ni a este repositorio.

En Supabase, habilita la confirmación de correo electrónico. Antes de usar las
operaciones de sugerencias, revisa y aplica manualmente la migración
`supabase/migrations/20261202210000_add_sugerencias_owner.sql`. La migración
añade una columna nullable para conservar las sugerencias existentes; no se
ejecuta automáticamente.

Con las variables configuradas, inicia el servidor con `python server.py` y
abre `http://localhost:3000`. Las contraseñas y sesiones no se guardan en
`localStorage`; el servidor mantiene la sesión en una cookie `HttpOnly`,
`SameSite=Strict` y, en producción, `Secure`.
En Render, el servidor escucha en el puerto indicado por la variable `PORT`;
localmente usa `3000` si no se define.

Las pruebas locales que no requieren credenciales reales se ejecutan con:

```sh
python -m unittest discover -s tests -v
```

## Publicar en GitHub Pages

El flujo `.github/workflows/pages.yml` publica el sitio al subir cambios a la
rama `main` y habilita GitHub Pages mediante GitHub Actions. El repositorio debe
permitir GitHub Actions y GitHub Pages en su configuración.

Después de subir el proyecto, revisa **Actions** para confirmar que el flujo
terminó correctamente. GitHub mostrará la URL activa en **Settings → Pages**.

El punto de entrada del sitio es `index.html`. El flujo de GitHub Pages publica
archivos estáticos y no ejecuta `server.py`; para usar autenticación y API se
requiere un despliegue que ejecute el servidor Python, configurado con las
variables anteriores.
