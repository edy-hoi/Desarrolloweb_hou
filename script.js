
const formulario = document.getElementById("formulario-sugerencia");
const boton = formulario.querySelector("button");
const estado = document.getElementById("estado");
const listaGuardadas = document.getElementById("lista-guardadas");
const sinSugerencias = document.getElementById("sin-sugerencias");

// Obtener la sesión
const token = sessionStorage.getItem("access_token");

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

    boton.disabled = true;

    try {
        const respuesta = await fetch("/api/idiomas");

        if (!respuesta.ok) {
            throw new Error("No se pudieron consultar las sugerencias.");
        }

        const datos = await respuesta.json();

        listaGuardadas.replaceChildren(
            ...datos.sugerencias.map(crearSugerencia)
        );

        sinSugerencias.hidden = datos.sugerencias.length > 0;

        boton.disabled = !token;

        if (!token) {
            estado.textContent =
                "Inicia sesión para guardar una sugerencia.";
        }

    } catch {
        estado.textContent =
            "No se pudieron cargar las sugerencias.";
    }
}

// Guardar sugerencias personales
formulario.addEventListener("submit", async (evento) => {

    evento.preventDefault();

    if (!token) {
        window.location.href = "/acceso.html";
        return;
    }

    boton.disabled = true;
    estado.textContent = "Guardando sugerencia...";

    const datos = Object.fromEntries(
        new FormData(formulario)
    );

    try {
        const respuesta = await fetch("/api/idiomas", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify(datos)
        });

        if (respuesta.status === 401) {
            sessionStorage.removeItem("access_token");
            window.location.href = "/acceso.html";
            return;
        }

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
        boton.disabled =
            !sessionStorage.getItem("access_token");
    }
});

cargarSugerencias();



// Actualizar botones de acceso
async function actualizarBarra() {

    const botones = document.getElementById("botones-acceso");

    if (!botones || !token) {
        return;
    }

    try {
        const respuesta = await fetch("/api/perfil", {
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        if (respuesta.status === 401) {
            sessionStorage.removeItem("access_token");
            window.location.reload();
            return;
        }

        if (!respuesta.ok) {
            return;
        }

        const perfil = await respuesta.json();

        const nombre = document.createElement("span");

        nombre.textContent = perfil.nombre || perfil.correo;
        nombre.className = "nombre-usuario";

        const salir = document.createElement("button");

        salir.textContent = "Cerrar sesión";

        salir.className = "boton-salir";

        salir.addEventListener("click", async function () {

            salir.disabled = true;

            try {
                const respuesta = await fetch("/api/logout", {
                    method: "POST",
                    headers: {
                        "Authorization": "Bearer " + token
                    }
                });

                if (!respuesta.ok && respuesta.status !== 401) {
                    throw new Error("Error al cerrar sesión.");
                }

            } catch (error) {
                alert("No se pudo confirmar el cierre en Supabase.");

            } finally {
                sessionStorage.removeItem("access_token");
                window.location.replace("/");
            }
        });

        botones.replaceChildren(nombre, salir);

    } catch (error) {
        console.error("No se pudo consultar la sesión.");
    }
}

actualizarBarra();
