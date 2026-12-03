const formulario = document.getElementById("formulario-sugerencia");
const boton = formulario.querySelector("button");
const estado = document.getElementById("estado");
const listaGuardadas = document.getElementById("lista-guardadas");
const sinSugerencias = document.getElementById("sin-sugerencias");
const estadoAutenticacion = document.getElementById("estado-autenticacion");
const enlaceLogin = document.getElementById("enlace-login");
const enlaceRegistro = document.getElementById("enlace-registro");
const usuarioSesion = document.getElementById("usuario-sesion");
const botonLogout = document.getElementById("boton-logout");
let sesionAutenticada = false;

function crearSugerencia(dato) {
    const elemento = document.createElement("li");
    const titulo = document.createElement("strong");

    if (dato.especializacion) {
        titulo.textContent = dato.carrera + " (" + dato.especializacion + "): ";
    } else {
        titulo.textContent = dato.carrera + ": ";
    }

    elemento.append(titulo, dato.idioma + ". " + dato.motivo);
    return elemento;
}

async function cargarSugerencias() {
    try {
        const respuesta = await fetch("/api/idiomas");

        if (!respuesta.ok) {
            throw new Error("No se pudieron consultar las sugerencias.");
        }

        const datos = await respuesta.json();
        listaGuardadas.replaceChildren(...datos.sugerencias.map(crearSugerencia));
        sinSugerencias.hidden = datos.sugerencias.length > 0;

        const listaCarreras = document.getElementById("lista-carreras");
        const idiomasParecidos = document.getElementById("idiomas-parecidos");

        if (listaCarreras) {
            listaCarreras.replaceChildren(...datos.carreras.map(crearSugerencia));
        }

        if (idiomasParecidos) {
            idiomasParecidos.textContent = datos.parecidos.join(", ") +
                " comparten raíces latinas con el español.";
        }
    } catch {
        estado.textContent = "No se pudo conectar con el servidor local.";
    }
}

async function cargarSesion() {
    try {
        const respuesta = await fetch("/api/auth/session");
        if (!respuesta.ok) {
            throw new Error("Sesión no disponible.");
        }

        const usuario = await respuesta.json();
        sesionAutenticada = true;
        enlaceLogin.hidden = true;
        enlaceRegistro.hidden = true;
        usuarioSesion.hidden = false;
        usuarioSesion.textContent = usuario.email;
        botonLogout.hidden = false;
    } catch {
        sesionAutenticada = false;
        enlaceLogin.hidden = false;
        enlaceRegistro.hidden = false;
        usuarioSesion.hidden = true;
        botonLogout.hidden = true;
        estadoAutenticacion.hidden = false;
        estadoAutenticacion.textContent = "Inicia sesión para guardar sugerencias.";
    }
}

botonLogout.addEventListener("click", async () => {
    botonLogout.disabled = true;

    try {
        const respuesta = await fetch("/api/auth/logout", { method: "POST" });
        if (!respuesta.ok) {
            const sesion = await fetch("/api/auth/session");
            if (sesion.status === 401) {
                window.location.assign("/");
                return;
            }
            estadoAutenticacion.hidden = false;
            estadoAutenticacion.textContent = "No se pudo cerrar la sesión. Inténtalo de nuevo.";
            return;
        }

        window.location.assign("/");
    } catch {
        estadoAutenticacion.hidden = false;
        estadoAutenticacion.textContent = "No se pudo conectar con el servidor.";
    } finally {
        botonLogout.disabled = false;
    }
});

formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    boton.disabled = true;

    if (!sesionAutenticada) {
        estado.textContent = "Inicia sesión antes de guardar una sugerencia.";
        boton.disabled = false;
        return;
    }

    estado.textContent = "Guardando sugerencia…";
    const datos = Object.fromEntries(new FormData(formulario));

    try {
        const respuesta = await fetch("/api/idiomas", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(datos)
        });
        const sugerencia = await respuesta.json();

        if (!respuesta.ok) {
            estado.textContent = sugerencia.error;
            return;
        }

        listaGuardadas.prepend(crearSugerencia(sugerencia));
        sinSugerencias.hidden = true;
        formulario.reset();
        estado.textContent = "Sugerencia guardada.";
    } catch {
        estado.textContent = "No se pudo confirmar el guardado. Actualiza la página para comprobarlo.";
    } finally {
        boton.disabled = !sesionAutenticada;
    }
});

Promise.all([cargarSugerencias(), cargarSesion()]).then(() => {
    boton.disabled = !sesionAutenticada;
});
