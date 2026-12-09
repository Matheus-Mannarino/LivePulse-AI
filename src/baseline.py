import re
import unicodedata


def normalizar(texto):
    texto = texto.lower()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    return texto


REGRAS = {
    "sincronizacao": [
        "delay", "atraso", "atrasado", "adiantado",
        "sincronia", "sincronizacao", "fora de sincronia"
    ],

    "travamento": [
        "travou", "travando", "travado", "congelou",
        "congelada", "congelamento", "carregando",
        "buffering", "emperrando", "engasgadas",
        "parou", "interrompe"
    ],

    "problema_audio": [
        "audio", "som", "microfone", "chiado",
        "ruido", "eco", "volume", "mudo",
        "inaudivel", "zumbido", "sem voz"
    ],

    "problema_video": [
        "imagem", "pixelada", "resolucao",
        "borrada", "desfocada", "tela preta",
        "granulado", "embaçado", "nitidez"
    ],

    "oportunidade_conteudo": [
        "faz um corte", "compilado", "postem",
        "publiquem", "reels", "short", "podcast",
        "documentario", "facam um video",
        "queria um video", "melhores momentos"
    ],

    "feedback_transmissao": [
        "narrador", "narracao", "comentarista",
        "comentaristas", "reporter", "transmissao",
        "cobertura", "equipe de transmissao",
        "analise", "propaganda"
    ],

    "reacao_partida": [
        "gol", "golaco", "jogador", "goleiro",
        "atacante", "penalti", "arbitro", "juiz",
        "impedimento", "chute", "defesa",
        "time", "torcida", "zaga", "drible"
    ]
}


def classificar_palavras_chave(mensagem):
    mensagem = normalizar(mensagem)

    for categoria, palavras in REGRAS.items():
        for palavra in palavras:

            padrao = (
                r"\b" +
                re.escape(normalizar(palavra)) +
                r"\b"
            )

            if re.search(padrao, mensagem):
                return categoria

    return "outros"