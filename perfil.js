
const token = sessionStorage.getItem("access_token");

const misSugerencias = document.getElementById("misSugerencias");
const mensajeSugerencias = document.getElementById("mensajeSugerencias");
const formularioClave = document.getElementById("formulario-clave");
const formularioEditar = document.getElementById("formulario-editar");
const seccionEditar = document.getElementById("seccion-editar");

// Cerrar sesión local
async function cerrarSesion() {

    const sesion = sessionStorage.getItem("access_token");

    try {
        if (sesion) {
            const respuesta = await fetch("/api/logout", {
                method: "POST",
                headers: {
                    "Authorization": "Bearer " + sesion
                }
            });

            if (!respuesta.ok && respuesta.status !== 401) {
                throw new Error("No se pudo revocar la sesión.");
            }
        }

    } catch (error) {
        alert("Se cerrará la sesión local, pero no se pudo confirmar el cierre en Supabase.");

    } finally {
        sessionStorage.removeItem("access_token");
        window.location.replace("/acceso.html");
    }
}

document.getElementById("cerrarSesion")
    .addEventListener("click", cerrarSesion);

// Conexión con el servidor
async function consultarAPI(ruta, metodo = "GET", datos = null) {

    if (!token) {
        cerrarSesion();
        throw new Error("Debes iniciar sesión.");
    }

    const opciones = {
        method: metodo,
        headers: {
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json"
        }
    };

    if (datos !== null) {
        opciones.body = JSON.stringify(datos);
    }

    const respuesta = await fetch(ruta, opciones);

    if (respuesta.status === 401) {
        cerrarSesion();
        throw new Error("Tu sesión ha vencido.");
    }

    const resultado = await respuesta.json();

    if (!respuesta.ok) {
        throw new Error(resultado.error || "Ocurrió un error.");
    }

    return resultado;
}

// Cargar información del usuario
async function cargarPerfil() {
    try {
        const perfil = await consultarAPI("/api/perfil");

        document.getElementById("correoPerfil").textContent =
            perfil.correo;

        if (perfil.nombre) {
            document.querySelector(".perfil-titulo h1").textContent =
                "Hola, " + perfil.nombre;
        }

    } catch (error) {
        document.getElementById("correoPerfil").textContent =
            error.message;
    }
}

// Crear tarjeta de sugerencia
function crearTarjeta(dato) {

    const tarjeta = document.createElement("article");
    tarjeta.className = "sugerencia-personal";

    const titulo = document.createElement("h3");
    titulo.textContent = dato.carrera;

    const especializacion = document.createElement("p");
    especializacion.textContent =
        "Especialización: " + dato.especializacion;

    const idioma = document.createElement("p");
    idioma.textContent = "Idioma: " + dato.idioma;

    const motivo = document.createElement("p");
    motivo.textContent = "Motivo: " + dato.motivo;

    const acciones = document.createElement("div");
    acciones.className = "acciones-sugerencia";

    const editar = document.createElement("button");
    editar.textContent = "Editar";
    editar.addEventListener("click", () => editarSugerencia(dato));

    const eliminar = document.createElement("button");
    eliminar.textContent = "Eliminar";
    eliminar.className = "boton-eliminar";

    eliminar.addEventListener("click", async () => {
        eliminar.disabled = true;

        try {
            await eliminarSugerencia(dato.id);
        } finally {
            eliminar.disabled = false;
        }
    });

    acciones.append(editar, eliminar);

    tarjeta.append(
        titulo,
        especializacion,
        idioma,
        motivo,
        acciones
    );

    return tarjeta;
}

// Consultar sugerencias personales
async function cargarSugerencias() {

    try {
        const datos = await consultarAPI("/api/mis-sugerencias");

        misSugerencias.replaceChildren();

        if (datos.sugerencias.length === 0) {
            mensajeSugerencias.textContent =
                "Todavía no tienes sugerencias.";
            return;
        }

        mensajeSugerencias.textContent = "";

        datos.sugerencias.forEach(dato => {
            misSugerencias.appendChild(crearTarjeta(dato));
        });

    } catch (error) {
        mensajeSugerencias.textContent = error.message;
    }
}

// Abrir formulario de edición
function editarSugerencia(dato) {

    document.getElementById("editarId").value = dato.id;
    document.getElementById("editarCarrera").value = dato.carrera;
    document.getElementById("editarEspecializacion").value =
        dato.especializacion;
    document.getElementById("editarIdioma").value = dato.idioma;
    document.getElementById("editarMotivo").value = dato.motivo;

    document.getElementById("mensajeEdicion").textContent = "";

    seccionEditar.hidden = false;
    seccionEditar.scrollIntoView();
}

// Guardar cambios
formularioEditar.addEventListener("submit", async evento => {

    evento.preventDefault();

    const id = document.getElementById("editarId").value;
    const mensaje = document.getElementById("mensajeEdicion");
    const boton = formularioEditar.querySelector("button[type='submit']");

    boton.disabled = true;

    try {
        await consultarAPI("/api/idiomas/" + id, "PATCH", {
            carrera: document.getElementById("editarCarrera").value,
            especializacion:
                document.getElementById("editarEspecializacion").value,
            idioma: document.getElementById("editarIdioma").value,
            motivo: document.getElementById("editarMotivo").value
        });

        seccionEditar.hidden = true;

        await cargarSugerencias();

    } catch (error) {
        mensaje.textContent = error.message;
    } finally {
        boton.disabled = false;
    }
});

// Cancelar edición
document.getElementById("cancelarEdicion")
    .addEventListener("click", () => {
        seccionEditar.hidden = true;
        formularioEditar.reset();
    });

// Eliminar sugerencia
async function eliminarSugerencia(id) {

    if (!confirm("¿Deseas eliminar esta sugerencia?")) {
        return;
    }

    try {
        await consultarAPI("/api/idiomas/" + id, "DELETE");

        seccionEditar.hidden = true;

        await cargarSugerencias();

    } catch (error) {
        mensajeSugerencias.textContent = error.message;
    }
}

// Cambiar contraseña
formularioClave.addEventListener("submit", async evento => {

    evento.preventDefault();

    const actual = document.getElementById("claveActual").value;
    const nueva = document.getElementById("nuevaClave").value;
    const confirmar = document.getElementById("confirmarClave").value;
    const mensaje = document.getElementById("mensajeClave");
    const boton = formularioClave.querySelector("button");

    if (nueva !== confirmar) {
        mensaje.textContent = "Las contraseñas no coinciden.";
        return;
    }

    if (
        nueva.length < 8 ||
        !/[A-ZÁÉÍÓÚÑ]/.test(nueva) ||
        !/[a-záéíóúñ]/.test(nueva) ||
        !/[#$%&^!@*?+=_-]/.test(nueva)
    ) {
        mensaje.textContent =
            "La contraseña no cumple los requisitos.";
        return;
    }

    boton.disabled = true;

    try {
        const resultado = await consultarAPI(
            "/api/cambiar-clave",
            "POST",
            {
                actual: actual,
                clave: nueva
            }
        );

        formularioClave.reset();

        alert(resultado.mensaje + " Inicia sesión nuevamente.");

        cerrarSesion();

    } catch (error) {
        mensaje.textContent = error.message;
    } finally {
        boton.disabled = false;
    }
});

// Iniciar página
if (!token) {
    cerrarSesion();
} else {
    cargarPerfil();
    cargarSugerencias();
}
