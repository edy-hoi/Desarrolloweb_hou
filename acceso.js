// Variables del registro

const registro = document.getElementById("registro");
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


// Cambiar color de los requisitos

function actualizarRequisito(id, cumple, texto) {

    const elemento = document.getElementById(id);

    if (cumple) {

        elemento.classList.add("correcto");
        elemento.textContent = "✓ " + texto;

    } else {

        elemento.classList.remove("correcto");
        elemento.textContent = "✗ " + texto;

    }
}


// Validación en tiempo real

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


    // Comprobar datos al registrarse

    registro.addEventListener("submit", function (evento) {

        evento.preventDefault();

        const requisitos = validarClave(clave.value);

        mensajeRegistro.classList.remove("exito");

        if (!Object.values(requisitos).every(Boolean)) {

            alert("La contraseña no cumple los requisitos.");

            mensajeRegistro.textContent =
                "Debes cumplir todos los requisitos.";

        } else if (clave.value !== confirmar.value) {

            alert("Las contraseñas no coinciden.");

            mensajeRegistro.textContent =
                "Las contraseñas no coinciden.";

        } else {

            mensajeRegistro.classList.add("exito");

            mensajeRegistro.textContent =
                "Validación completada correctamente.";

        }

    });

}


// Evitar enviar el formulario de inicio de sesión
// mientras todavía no está conectado al servidor

const login = document.getElementById("login");

if (login) {

    login.addEventListener("submit", function (evento) {

        evento.preventDefault();

        document.getElementById("mensajeLogin").textContent =
            "El inicio de sesión todavía no está conectado.";

    });

}