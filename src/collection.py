import os
import requests
from dotenv import load_dotenv
import csv
import time
from pathlib import Path
from datetime import datetime, timezone

load_dotenv()

API_KEY = os.getenv("YOUTUBE_API_KEY")
BASE_URL = "https://www.googleapis.com/youtube/v3"

if not API_KEY:
    raise ValueError("Chave da API não encontrada no .env")


def obter_informacoes_video(video_id):
    url = f"{BASE_URL}/videos"

    parametros = {
        "part": "snippet,liveStreamingDetails",
        "id": video_id,
        "key": API_KEY
    }

    resposta = requests.get(
        url, params=parametros, timeout=30
    )

    if resposta.status_code != 200:
        print(f"Erro na requisição: {resposta.status_code}")
        print(resposta.json())
        return None

    dados = resposta.json()

    if not dados["items"]:
        print("Vídeo não encontrado.")
        return None

    video = dados["items"][0]

    informacoes = {
        "titulo": video["snippet"]["title"],
        "canal": video["snippet"]["channelTitle"],
        "status": video["snippet"]["liveBroadcastContent"],
        "live_chat_id": video.get(
            "liveStreamingDetails", {}
        ).get("activeLiveChatId")
    }

    return informacoes

def coletar_mensagens(video_id, live_chat_id, limite=200):
    url = f"{BASE_URL}/liveChat/messages"

    parametros = {
        "part": "snippet",
        "liveChatId": live_chat_id,
        "maxResults": 200,
        "key": API_KEY
    }

    pasta = Path("data/raw")
    pasta.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    arquivo = pasta / f"messages_{video_id}_{timestamp}.csv"

    campos = [
        "message_id",
        "video_id",
        "published_at",
        "message"
    ]

    ids_coletados = set()
    total = 0

    print("\nIniciando coleta de mensagens...")
    print("Pressione Ctrl+C para interromper.\n")

    with open(
        arquivo, "w", newline="", encoding="utf-8-sig"
    ) as csvfile:

        escritor = csv.DictWriter(csvfile, fieldnames=campos)
        escritor.writeheader()

        try:
            while total < limite:
                resposta = requests.get(
                    url, params=parametros, timeout=30
                )

                if resposta.status_code != 200:
                    erro = resposta.json().get("error", {})
                    print(f"Erro HTTP: {resposta.status_code}")
                    print(erro.get("message", "Erro desconhecido"))
                    break

                dados = resposta.json()

                for item in dados.get("items", []):
                    message_id = item["id"]
                    snippet = item["snippet"]

                    if snippet["type"] != "textMessageEvent":
                        continue

                    if message_id in ids_coletados:
                        continue

                    mensagem = snippet.get(
                        "textMessageDetails", {}
                    ).get("messageText", "")

                    if not mensagem.strip():
                        continue

                    escritor.writerow({
                        "message_id": message_id,
                        "video_id": video_id,
                        "published_at": snippet["publishedAt"],
                        "message": mensagem
                    })

                    ids_coletados.add(message_id)
                    total += 1

                    if total >= limite:
                        break

                csvfile.flush()

                print(f"Mensagens coletadas: {total}/{limite}")

                if total >= limite or dados.get("offlineAt"):
                    break

                proxima_pagina = dados.get("nextPageToken")

                if not proxima_pagina:
                    break

                parametros["pageToken"] = proxima_pagina

                intervalo = dados.get(
                    "pollingIntervalMillis", 5000
                ) / 1000

                time.sleep(intervalo)

        except KeyboardInterrupt:
            print("\nColeta interrompida pelo usuário.")

        except requests.RequestException:
            print("\nFalha de comunicação com a API.")

    print("\nColeta finalizada!")
    print(f"Total de mensagens: {total}")
    print(f"Arquivo salvo em: {arquivo}")

    return arquivo

if __name__ == "__main__":
    video_id = input("Insira o ID do vídeo: ").strip()

    informacoes = obter_informacoes_video(video_id)

    if informacoes:
        print("\nInformações do vídeo:")

        for chave, valor in informacoes.items():
            print(f"{chave}: {valor}")

        live_chat_id = informacoes["live_chat_id"]

        if live_chat_id:
            coletar_mensagens(
                video_id,
                live_chat_id,
                limite=1000
            )
        else:
            print("\nNão há um chat ativo nesta transmissão.")