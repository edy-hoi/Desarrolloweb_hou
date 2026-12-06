
const registro = document.getElementById("registro");
const login = document.getElementById("login");
const clave = document.getElementById("clave");
const confirmar = document.getElementById("confirmar");
const mensajeRegistro = document.getElementById("mensajeRegistro");

// Validar contraseña
function validarClave(password) {
    return {
        longitud: password.length >= 8,
        mayuscula: /[A-ZÁÉÍÓÚÑ]/.test(password),
        minuscula: /[a-záéíóúñ]/.test(password),
        simbolo: /[#$%&^!@*?+=_-]/.test(password)
    };
}

// Actualizar requisitos
function actualizarRequisito(id, cumple, texto) {
    const elemento = document.getElementById(id);

    elemento.classList.toggle("correcto", cumple);
    elemento.textContent = (cumple ? "✓ " : "✗ ") + texto;
}

// Enviar datos al servidor
async function enviarDatos(ruta, datos) {
    const respuesta = await fetch(ruta, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(datos)
    });

    const resultado = await respuesta.json();

    if (!respuesta.ok) {
        throw new Error(resultado.error || "Ocurrió un error.");
    }

    return resultado;
}

// Registro de usuarios
if (registro) {

    clave.addEventListener("input", function () {
        const requisitos = validarClave(clave.value);

        actualizarRequisito(
            "longitud",
            requisitos.longitud,
            "Mínimo 8 caracteres"
        );

        actualizarRequisito(
            "mayuscula",
            requisitos.mayuscula,
            "Una letra mayúscula"
        );

        actualizarRequisito(
            "minuscula",
            requisitos.minuscula,
            "Una letra minúscula"
        );

        actualizarRequisito(
            "simbolo",
            requisitos.simbolo,
            "Un símbolo especial"
        );
    });

    registro.addEventListener("submit", async function (evento) {
        evento.preventDefault();

        const requisitos = validarClave(clave.value);
        const boton = registro.querySelector("button");

        mensajeRegistro.classList.remove("exito");

        if (!Object.values(requisitos).every(Boolean)) {
            mensajeRegistro.textContent =
                "Debes cumplir todos los requisitos.";
            return;
        }

        if (clave.value !== confirmar.value) {
            mensajeRegistro.textContent =
                "Las contraseñas no coinciden.";
            return;
        }

        boton.disabled = true;
        mensajeRegistro.textContent = "Creando cuenta...";

        try {
            const resultado = await enviarDatos("/api/registro", {
                nombre: document.getElementById("nombre").value.trim(),
                correo: document.getElementById("correo").value.trim(),
                clave: clave.value
            });

            mensajeRegistro.classList.add("exito");
            mensajeRegistro.textContent = resultado.mensaje;

            registro.reset();

            clave.dispatchEvent(new Event("input"));

        } catch (error) {
            mensajeRegistro.textContent = error.message;
        } finally {
            boton.disabled = false;
        }
    });
}

// Inicio de sesión
if (login) {

    login.addEventListener("submit", async function (evento) {
        evento.preventDefault();

        const mensaje = document.getElementById("mensajeLogin");
        const boton = document.getElementById("botonLogin");

        boton.disabled = true;
        mensaje.textContent = "Iniciando sesión...";

        try {
            const sesion = await enviarDatos("/api/login", {
                correo: document.getElementById("usuarioLogin").value.trim(),
                clave: document.getElementById("claveLogin").value
            });

            if (!sesion.access_token) {
                throw new Error("No se pudo obtener la sesión.");
            }

            sessionStorage.setItem(
                "access_token",
                sesion.access_token
            );

            mensaje.textContent = "Sesión iniciada correctamente.";

            window.location.href = "/";

        } catch (error) {
            mensaje.textContent = error.message;
        } finally {
            boton.disabled = false;
        }
    });
}
