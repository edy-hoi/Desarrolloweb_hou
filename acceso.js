<<<<<<< HEAD

const registro = document.getElementById("registro");
const login = document.getElementById("login");
const clave = document.getElementById("clave");
const confirmar = document.getElementById("confirmar");
const mensajeRegistro = document.getElementById("mensajeRegistro");

// Validar contraseña
=======
const registro = document.getElementById("registro");
const login = document.getElementById("login");

>>>>>>> origin/main
function validarClave(password) {
    return {
        longitud: password.length >= 8 && password.length <= 128,
        numero: /[0-9]/.test(password),
        mayuscula: /[A-ZÁÉÍÓÚÑ]/.test(password),
        minuscula: /[a-záéíóúñ]/.test(password),
        numero: /[0-9]/.test(password),
        simbolo: /[#$%&^!@*?+=_-]/.test(password)
    };
}

<<<<<<< HEAD
// Actualizar requisitos
function actualizarRequisito(id, cumple, texto) {
    const elemento = document.getElementById(id);

=======
function actualizarRequisito(id, cumple, texto) {
    const elemento = document.getElementById(id);
>>>>>>> origin/main
    elemento.classList.toggle("correcto", cumple);
    elemento.textContent = (cumple ? "✓ " : "✗ ") + texto;
}

<<<<<<< HEAD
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
=======
>>>>>>> origin/main
if (registro) {
    const clave = document.getElementById("clave");
    const confirmar = document.getElementById("confirmar");
    const mensaje = document.getElementById("mensajeRegistro");
    const boton = registro.querySelector("button");

<<<<<<< HEAD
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

        actualizarRequisito("numero", requisitos.numero, "Un número");
        actualizarRequisito(
            "simbolo",
            requisitos.simbolo,
            "Un símbolo especial"
        );
    });

    registro.addEventListener("submit", async function (evento) {
=======
    clave.addEventListener("input", () => {
        const requisitos = validarClave(clave.value);
        actualizarRequisito("longitud", requisitos.longitud, "Mínimo 8 caracteres");
        actualizarRequisito("mayuscula", requisitos.mayuscula, "Una letra mayúscula");
        actualizarRequisito("minuscula", requisitos.minuscula, "Una letra minúscula");
        actualizarRequisito("numero", requisitos.numero, "Un número");
        actualizarRequisito("simbolo", requisitos.simbolo, "Un símbolo (# $ % & ^)");
    });

    registro.addEventListener("submit", async (evento) => {
>>>>>>> origin/main
        evento.preventDefault();
        mensaje.classList.remove("exito");

<<<<<<< HEAD
        const requisitos = validarClave(clave.value);
        const boton = registro.querySelector("button");

        mensajeRegistro.classList.remove("exito");

        if (!Object.values(requisitos).every(Boolean)) {
            mensajeRegistro.textContent =
                "Debes cumplir todos los requisitos.";
=======
        if (!Object.values(validarClave(clave.value)).every(Boolean)) {
            mensaje.textContent = "Debes cumplir todos los requisitos de contraseña.";
>>>>>>> origin/main
            return;
        }

        if (clave.value !== confirmar.value) {
<<<<<<< HEAD
            mensajeRegistro.textContent =
                "Las contraseñas no coinciden.";
=======
            mensaje.textContent = "Las contraseñas no coinciden.";
>>>>>>> origin/main
            return;
        }

        boton.disabled = true;
<<<<<<< HEAD
        mensajeRegistro.textContent = "Creando cuenta...";

        try {
            const resultado = await enviarDatos("/api/auth/register", {
                username: document.getElementById("nombre").value.trim(),
                email: document.getElementById("correo").value.trim(),
                password: clave.value
            });

            mensajeRegistro.classList.add("exito");
            mensajeRegistro.textContent = resultado.message;

            registro.reset();

            clave.dispatchEvent(new Event("input"));

        } catch (error) {
            mensajeRegistro.textContent = error.message;
=======
        mensaje.textContent = "Enviando solicitud…";

        try {
            const respuesta = await fetch("/api/auth/register", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    username: document.getElementById("nombre").value,
                    email: document.getElementById("correo").value,
                    password: clave.value
                })
            });
            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                mensaje.textContent = resultado.error || "No se pudo completar el registro.";
                return;
            }

            mensaje.classList.add("exito");
            mensaje.textContent = resultado.message;
        } catch {
            mensaje.textContent = "No se pudo conectar con el servidor.";
>>>>>>> origin/main
        } finally {
            boton.disabled = false;
        }
    });
}

<<<<<<< HEAD
// Inicio de sesión
=======
>>>>>>> origin/main
if (login) {
    const clave = document.getElementById("claveLogin");
    const mensaje = document.getElementById("mensajeLogin");
    const boton = document.getElementById("botonLogin");

<<<<<<< HEAD
    login.addEventListener("submit", async function (evento) {
=======
    login.addEventListener("submit", async (evento) => {
>>>>>>> origin/main
        evento.preventDefault();
        mensaje.classList.remove("exito");
        boton.disabled = true;
        mensaje.textContent = "Verificando…";

<<<<<<< HEAD
        const mensaje = document.getElementById("mensajeLogin");
        const boton = document.getElementById("botonLogin");

        boton.disabled = true;
        mensaje.textContent = "Iniciando sesión...";

        try {
            const sesion = await enviarDatos("/api/auth/login", {
                email: document.getElementById("usuarioLogin").value.trim(),
                password: document.getElementById("claveLogin").value
            });

            sessionStorage.removeItem("access_token");

            mensaje.textContent = "Sesión iniciada correctamente.";

            window.location.href = "/";

        } catch (error) {
            mensaje.textContent = error.message;
=======
        try {
            const respuesta = await fetch("/api/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    email: document.getElementById("usuarioLogin").value,
                    password: clave.value
                })
            });
            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                mensaje.textContent = resultado.error || "Correo o contraseña incorrectos.";
                return;
            }

            window.location.assign("/");
        } catch {
            mensaje.textContent = "No se pudo conectar con el servidor.";
>>>>>>> origin/main
        } finally {
            boton.disabled = false;
        }
    });
}
