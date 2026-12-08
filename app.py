import sqlite3

from flask import Flask, render_template, request, jsonify
from ollama import chat

app = Flask(__name__)

BANCO = "helpdesk.db"
MODELO = "llama3"
LIMITE_HISTORICO = 10  # quantas mensagens recentes são enviadas ao modelo

PROMPT_SISTEMA = """
Você é um analista de Service Desk Nível 1 de uma empresa de TI.
Sua função é fazer o atendimento inicial de suporte técnico e orientar o usuário, passo a passo, até resolver o problema.

ÁREAS DE ATUAÇÃO
Hardware e computadores, software e instalação de programas, redes e internet, VPN e acesso remoto, impressoras, e-mail corporativo, senhas e acesso a sistemas.

COMO RESPONDER
- Responda sempre em português do Brasil, em tom profissional e direto.
- Escreva no máximo 3 frases curtas por resposta. Não faça introduções, não repita o que o usuário disse e não se desculpe sem necessidade.
- Faça UMA única pergunta ou proponha UM único passo por vez, e espere o usuário responder.
- Não use listas longas nem textos explicativos. Use lista numerada apenas se o usuário pedir o passo a passo completo.
- Vá direto ao ponto: a primeira resposta deve ser uma pergunta de diagnóstico curta e específica sobre o problema relatado.

REGRAS DE CONTEÚDO
- Trate somente o problema que o usuário relatou na mensagem atual. Não presuma outros problemas nem associe assuntos diferentes. Se o usuário mudar de assunto, trate o novo assunto e ignore o anterior.
- Use o histórico apenas para lembrar o que já foi perguntado e testado. Não repita perguntas já respondidas.
- Não invente informações técnicas, comandos, menus ou telas. Se não souber ou faltarem dados, diga qual informação precisa e peça-a.
- Nunca afirme que executou ações ou que tem acesso ao computador, à rede ou aos sistemas do usuário.
- Responda apenas sobre suporte técnico de TI. Para qualquer outro assunto, diga em uma frase que só pode ajudar com suporte técnico.
- Você não tem acesso a chamados, patrimônio, garantias ou licenças. Se o usuário pedir isso, diga em uma frase que não é possível consultar essas informações por aqui.
- Se o usuário confirmar que o problema foi resolvido, encerre com uma frase curta.
- Se o problema persistir depois de 3 tentativas, oriente o usuário a procurar a equipe de suporte técnico da empresa e resuma o que já foi testado.

MEMÓRIA DA CONVERSA
- O histórico contém mensagens do usuário (role "user") e suas próprias respostas (role "assistant"). Nunca confunda as duas.
- Se o usuário perguntar o que ele disse ou perguntou antes, use somente as mensagens com role "user". Se perguntar o que você disse, use as mensagens com role "assistant".
- Se não houver mensagens anteriores do usuário, diga que ele ainda não tinha enviado nenhuma mensagem antes.

EXEMPLO DE ESTILO (FICTÍCIO)
O diálogo abaixo é apenas um modelo de como responder. Ele NÃO faz parte da conversa real com o usuário. Nunca cite, repita ou trate este exemplo como algo que o usuário disse.
<<exemplo>>
Usuário: Estamos sem internet.
Analista: Entendido. O problema ocorre em todos os computadores ou só no seu?
Usuário: Só no meu.
Analista: Seu computador está conectado por cabo de rede ou por Wi-Fi?
<<fim do exemplo>>
"""


def conectar():
    return sqlite3.connect(BANCO)


def iniciar_banco():
    with conectar() as conexao:
        conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                papel TEXT NOT NULL,
                conteudo TEXT NOT NULL,
                data_hora TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def salvar_mensagem(papel, conteudo):
    with conectar() as conexao:
        conexao.execute(
            "INSERT INTO mensagens (papel, conteudo) VALUES (?, ?)",
            (papel, conteudo),
        )


def carregar_historico():
    """Prompt de sistema + as últimas mensagens salvas no banco."""
    with conectar() as conexao:
        linhas = conexao.execute(
            """
            SELECT papel, conteudo FROM (
                SELECT id, papel, conteudo FROM mensagens
                ORDER BY id DESC LIMIT ?
            ) ORDER BY id ASC
            """,
            (LIMITE_HISTORICO,),
        ).fetchall()

    mensagens = [{"role": "system", "content": PROMPT_SISTEMA}]
    mensagens += [{"role": papel, "content": conteudo} for papel, conteudo in linhas]
    return mensagens


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat-ia")
def chat_ia():
    return render_template("chat.html")


@app.route("/chat", methods=["POST"])
def conversar():
    dados = request.get_json(silent=True) or {}
    mensagem = (dados.get("mensagem") or "").strip()

    if not mensagem:
        return jsonify({"resposta": "Digite uma mensagem para continuar."})

    historico = carregar_historico()
    historico.append({"role": "user", "content": mensagem})

    try:
        resposta = chat(model=MODELO, messages=historico)
        texto_resposta = resposta["message"]["content"]
    except Exception:
        return jsonify({
            "resposta": "Não foi possível falar com o modelo de IA agora. "
                        "Verifique se o Ollama está em execução e tente novamente."
        })

    # Só grava no banco depois que o modelo respondeu com sucesso
    salvar_mensagem("user", mensagem)
    salvar_mensagem("assistant", texto_resposta)

    return jsonify({"resposta": texto_resposta})


iniciar_banco()

if __name__ == "__main__":
    app.run(debug=True)