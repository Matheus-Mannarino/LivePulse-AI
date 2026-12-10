import os
import json
import time
import sys
from pathlib import Path
from typing import Literal

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai import errors
from pydantic import BaseModel, TypeAdapter


ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

BATCH_SIZE = 20

if not API_KEY or not MODEL:
    raise ValueError("Configuração do Gemini incompleta.")

client = genai.Client(api_key=API_KEY)


class Classification(BaseModel):
    message_id: str

    predicted_category: Literal[
        "problema_audio",
        "problema_video",
        "travamento",
        "sincronizacao",
        "feedback_transmissao",
        "reacao_partida",
        "oportunidade_conteudo",
        "outros"
    ]

    sentiment: Literal[
        "positivo",
        "negativo",
        "neutro"
    ]


def carregar_prompt():
    arquivo = ROOT / "prompts/classification.txt"

    return arquivo.read_text(encoding="utf-8")


def _classificar_lote(mensagens):
    prompt = carregar_prompt()

    entrada = mensagens[
        ["message_id", "message"]
    ].to_dict(orient="records")

    inicio = time.perf_counter()

    resposta = client.models.generate_content(
        model=MODEL,
        contents=json.dumps(
            entrada,
            ensure_ascii=False
        ),
        config=types.GenerateContentConfig(
            system_instruction=prompt,
            response_mime_type="application/json",
            response_schema=list[Classification],
            temperature=0
        )
    )

    duracao = time.perf_counter() - inicio

    classificacoes = TypeAdapter(
        list[Classification]
    ).validate_json(resposta.text)

    resultados = [
        item.model_dump()
        for item in classificacoes
    ]

    ids_esperados = mensagens["message_id"].tolist()

    ids_retornados = [
        item["message_id"]
        for item in resultados
    ]

    if sorted(ids_esperados) != sorted(ids_retornados):
        raise ValueError(
            "IDs retornados não correspondem ao lote."
        )

    return resultados, duracao

def classificar_lote(mensagens, max_tentativas=4):
    for tentativa in range(max_tentativas):
        try:
            return _classificar_lote(mensagens)

        except errors.APIError as erro:
            if erro.code != 503:
                raise

            if tentativa == max_tentativas - 1:
                raise

            espera = 5 * (2 ** tentativa)

            print(
                f"Gemini temporariamente indisponível. "
                f"Nova tentativa em {espera}s..."
            )

            time.sleep(espera)

def classificar_base():
    arquivo = ROOT / "data/synthetic/classification_test.csv"

    df = pd.read_csv(
        arquivo,
        usecols=["message_id", "message"],
        dtype=str
    )

    if df.isna().any().any():
        raise ValueError("Existem valores ausentes na base.")

    if df["message_id"].duplicated().any():
        raise ValueError("Existem IDs duplicados na base.")

    total = len(df)
    resultados = []
    tempo_total = 0

    pasta = ROOT / "data/processed"
    pasta.mkdir(parents=True, exist_ok=True)

    arquivo_saida = pasta / "classified_messages.csv"
    arquivo_parcial = pasta / "classified_messages_partial.csv"

    print(f"Modelo: {MODEL}")
    print(f"Total de mensagens: {total}")
    print(f"Tamanho do lote: {BATCH_SIZE}\n")

    for inicio in range(0, total, BATCH_SIZE):
        lote = df.iloc[inicio:inicio + BATCH_SIZE]

        classificacoes, duracao = classificar_lote(lote)

        resultados.extend(classificacoes)
        tempo_total += duracao

        pd.DataFrame(resultados).to_csv(
            arquivo_parcial,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"Classificadas: {len(resultados)}/{total} | "
            f"Tempo do lote: {duracao:.2f}s"
        )

    df_resultados = pd.DataFrame(resultados)

    df_final = df.merge(
        df_resultados,
        on="message_id",
        validate="one_to_one"
    )

    df_final.to_csv(
        arquivo_saida,
        index=False,
        encoding="utf-8-sig"
    )

    arquivo_parcial.unlink(missing_ok=True)

    print("\nClassificação finalizada!")
    print(f"Mensagens classificadas: {len(df_final)}")
    print(f"Tempo total de requisições: {tempo_total:.2f}s")
    print(f"Arquivo salvo em: {arquivo_saida}")


def testar_classificador():
    df = pd.DataFrame([
        {
            "message_id": "EX001",
            "message": "Aqui sumiu o som da narração."
        },
        {
            "message_id": "EX002",
            "message": "O atacante travou na hora de finalizar."
        },
        {
            "message_id": "EX003",
            "message": "A imagem ficou congelada no replay."
        },
        {
            "message_id": "EX004",
            "message": "Excelente trabalho da equipe de transmissão."
        }
    ])

    resultados, duracao = classificar_lote(df)

    print(json.dumps(
        resultados,
        ensure_ascii=False,
        indent=4
    ))

    print(f"\nTempo da requisição: {duracao:.2f}s")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        testar_classificador()
    else:
        classificar_base()