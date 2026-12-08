async function enviarMensagem() {

    let input = document.getElementById("mensagem");
    let chatBox = document.getElementById("chat-box");

    let texto = input.value;

    if (texto.trim() === "") {
        return;
    }

    input.value = "";

    // Mensagem do usuário
    chatBox.innerHTML += `
        <div style="text-align:right; margin-top:15px;">
            <span style="
                background:#2563eb;
                color:white;
                padding:10px;
                border-radius:8px;
                display:inline-block;
            ">
                ${texto}
            </span>
        </div>
    `;

    // Indicador digitando
    chatBox.innerHTML += `
        <div id="digitando" style="margin-top:15px;">
            <span style="
                background:#e2e8f0;
                padding:10px;
                border-radius:8px;
                display:inline-block;
            ">
                Helpdesk IA está digitando...
            </span>
        </div>
    `;

    const respostaServidor = await fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            mensagem: texto
        })
    });

    const dados = await respostaServidor.json();

    document.getElementById("digitando").remove();

    // Resposta do bot
    chatBox.innerHTML += `
        <div style="margin-top:15px;">
            <span style="
                background:#e2e8f0;
                padding:10px;
                border-radius:8px;
                display:inline-block;
            ">
                ${dados.resposta}
            </span>
        </div>
    `;

    chatBox.scrollTop = chatBox.scrollHeight;
}

document
    .getElementById("mensagem")
    .addEventListener("keypress", function(event) {

        if (event.key === "Enter") {
            enviarMensagem();
        }

    });

function abrirChat() {

    document.querySelector(".welcome-card").style.display = "none";

    document.querySelector(".chat-content").style.display = "block";

}