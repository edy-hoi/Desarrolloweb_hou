const registro = document.getElementById("registro");
const login = document.getElementById("login");

function validarClave(password) {
    return {
        longitud: password.length >= 8,
        mayuscula: /[A-ZÁÉÍÓÚÑ]/.test(password),
        minuscula: /[a-záéíóúñ]/.test(password),
        numero: /[0-9]/.test(password),
        simbolo: /[#$%&^!@*?+=_-]/.test(password)
    };
}

function actualizarRequisito(id, cumple, texto) {
    const elemento = document.getElementById(id);
    elemento.classList.toggle("correcto", cumple);
    elemento.textContent = (cumple ? "✓ " : "✗ ") + texto;
}

if (registro) {
    const clave = document.getElementById("clave");
    const confirmar = document.getElementById("confirmar");
    const mensaje = document.getElementById("mensajeRegistro");
    const boton = registro.querySelector("button");

    clave.addEventListener("input", () => {
        const requisitos = validarClave(clave.value);
        actualizarRequisito("longitud", requisitos.longitud, "Mínimo 8 caracteres");
        actualizarRequisito("mayuscula", requisitos.mayuscula, "Una letra mayúscula");
        actualizarRequisito("minuscula", requisitos.minuscula, "Una letra minúscula");
        actualizarRequisito("numero", requisitos.numero, "Un número");
        actualizarRequisito("simbolo", requisitos.simbolo, "Un símbolo (# $ % & ^)");
    });

    registro.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        mensaje.classList.remove("exito");

        if (!Object.values(validarClave(clave.value)).every(Boolean)) {
            mensaje.textContent = "Debes cumplir todos los requisitos de contraseña.";
            return;
        }

        if (clave.value !== confirmar.value) {
            mensaje.textContent = "Las contraseñas no coinciden.";
            return;
        }

        boton.disabled = true;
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
        } finally {
            boton.disabled = false;
        }
    });
}

if (login) {
    const clave = document.getElementById("claveLogin");
    const mensaje = document.getElementById("mensajeLogin");
    const boton = document.getElementById("botonLogin");

    login.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        mensaje.classList.remove("exito");
        boton.disabled = true;
        mensaje.textContent = "Verificando…";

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
        } finally {
            boton.disabled = false;
        }
    });
}
