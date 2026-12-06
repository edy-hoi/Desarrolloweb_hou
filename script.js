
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

// Obtener la sesión
sessionStorage.removeItem("access_token");
let autenticado = false;

// Mostrar sugerencias
function crearSugerencia(dato) {
    const elemento = document.createElement("li");
    const titulo = document.createElement("strong");

    if (dato.especializacion) {
        titulo.textContent =
            dato.carrera + " (" + dato.especializacion + "): ";
    } else {
        titulo.textContent = dato.carrera + ": ";
    }

    elemento.append(titulo, dato.idioma + ". " + dato.motivo);

    return elemento;
}

// Consultar sugerencias globales
async function cargarSugerencias() {
<<<<<<< HEAD

    boton.disabled = true;

=======
>>>>>>> origin/main
    try {
        const respuesta = await fetch("/api/idiomas");

        if (!respuesta.ok) {
            throw new Error("No se pudieron consultar las sugerencias.");
        }

        const datos = await respuesta.json();
<<<<<<< HEAD

        listaGuardadas.replaceChildren(
            ...datos.sugerencias.map(crearSugerencia)
        );

=======
        listaGuardadas.replaceChildren(...datos.sugerencias.map(crearSugerencia));
>>>>>>> origin/main
        sinSugerencias.hidden = datos.sugerencias.length > 0;

        boton.disabled = !autenticado;

        if (!autenticado) {
            estado.textContent =
                "Inicia sesión para guardar una sugerencia.";
        }

<<<<<<< HEAD
    } catch {
        estado.textContent =
            "No se pudieron cargar las sugerencias.";
    }
}

// Guardar sugerencias personales
formulario.addEventListener("submit", async (evento) => {

    evento.preventDefault();

    if (!autenticado) {
        window.location.href = "/acceso.html";
        return;
    }

    boton.disabled = true;
    estado.textContent = "Guardando sugerencia...";

    const datos = Object.fromEntries(
        new FormData(formulario)
    );
=======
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
>>>>>>> origin/main

    try {
        const respuesta = await fetch("/api/idiomas", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(datos)
        });
<<<<<<< HEAD

        if (respuesta.status === 401) {
            sessionStorage.removeItem("access_token");
            window.location.href = "/acceso.html";
            return;
        }

=======
>>>>>>> origin/main
        const sugerencia = await respuesta.json();

        if (!respuesta.ok) {
            throw new Error(
                sugerencia.error || "No se pudo guardar."
            );
        }

        listaGuardadas.prepend(
            crearSugerencia(sugerencia)
        );

        sinSugerencias.hidden = true;
        formulario.reset();

        estado.textContent =
            "Sugerencia guardada correctamente.";

    } catch (error) {
        estado.textContent = error.message;

    } finally {
<<<<<<< HEAD
        boton.disabled =
            !autenticado;
    }
});





// Actualizar botones de acceso
async function actualizarBarra() {

    const botones = document.getElementById("botones-acceso");

    if (!botones) {
        return;
    }

    try {
        const respuesta = await fetch("/api/perfil");
        if (respuesta.status === 401) return;
        if (!respuesta.ok) {
            return;
        }

        const perfil = await respuesta.json();
        autenticado = true;

        const nombre = document.createElement("span");

        nombre.textContent = perfil.nombre || perfil.correo;
        nombre.className = "nombre-usuario";

        const salir = document.createElement("button");

        salir.textContent = "Cerrar sesión";

        salir.className = "boton-salir";

        salir.addEventListener("click", async function () {

            salir.disabled = true;

            try {
                const respuesta = await fetch("/api/auth/logout", {method: "POST"});
                if (!respuesta.ok && respuesta.status !== 401) {
                    throw new Error("Error al cerrar sesión.");
                }

            } catch (error) {
                alert("No se pudo confirmar el cierre en Supabase.");

                salir.disabled = false;
                return;
            }
            window.location.replace("/");
        });

        botones.replaceChildren(nombre, salir);

    } catch (error) {
        console.error("No se pudo consultar la sesión.");
    }
}

actualizarBarra().then(cargarSugerencias);
=======
        boton.disabled = !sesionAutenticada;
    }
});

Promise.all([cargarSugerencias(), cargarSesion()]).then(() => {
    boton.disabled = !sesionAutenticada;
});
>>>>>>> origin/main
