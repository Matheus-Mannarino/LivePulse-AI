from pathlib import Path

import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

from baseline import classificar_palavras_chave


ROOT = Path(__file__).resolve().parent.parent

CATEGORIAS = [
    "problema_audio",
    "problema_video",
    "travamento",
    "sincronizacao",
    "feedback_transmissao",
    "reacao_partida",
    "oportunidade_conteudo",
    "outros"
]

CATEGORIAS_TECNICAS = {
    "problema_audio",
    "problema_video",
    "travamento",
    "sincronizacao"
}


def calcular_metricas(esperado, previsto):
    esperado_tecnico = esperado.isin(
        CATEGORIAS_TECNICAS
    )

    previsto_tecnico = previsto.isin(
        CATEGORIAS_TECNICAS
    )

    return {
        "accuracy": accuracy_score(
            esperado, previsto
        ),

        "precision_macro": precision_score(
            esperado, previsto,
            labels=CATEGORIAS,
            average="macro",
            zero_division=0
        ),

        "recall_macro": recall_score(
            esperado, previsto,
            labels=CATEGORIAS,
            average="macro",
            zero_division=0
        ),

        "f1_macro": f1_score(
            esperado, previsto,
            labels=CATEGORIAS,
            average="macro",
            zero_division=0
        ),

        "technical_precision": precision_score(
            esperado_tecnico,
            previsto_tecnico,
            zero_division=0
        ),

        "technical_recall": recall_score(
            esperado_tecnico,
            previsto_tecnico,
            zero_division=0
        ),

        "technical_f1": f1_score(
            esperado_tecnico,
            previsto_tecnico,
            zero_division=0
        )
    }


def avaliar():
    base_original = pd.read_csv(
        ROOT / "data/synthetic/classification_test.csv",
        dtype=str
    )

    base_ia = pd.read_csv(
        ROOT / "data/processed/classified_messages.csv",
        dtype=str
    )

    if (
        base_original["message_id"].duplicated().any()
        or base_ia["message_id"].duplicated().any()
    ):
        raise ValueError("Existem IDs duplicados.")

    if set(base_original["message_id"]) != set(
        base_ia["message_id"]
    ):
        raise ValueError("Os IDs das bases são diferentes.")

    df = base_original.merge(
        base_ia[
            ["message_id", "message",
             "predicted_category", "sentiment"]
        ],
        on=["message_id", "message"],
        validate="one_to_one"
    )

    if len(df) != len(base_original):
        raise ValueError("Mensagens incompatíveis.")

    if not df["expected_category"].isin(CATEGORIAS).all():
        raise ValueError("Rótulos esperados inválidos.")

    if not df["predicted_category"].isin(CATEGORIAS).all():
        raise ValueError("Classificações da IA inválidas.")

    df["baseline_category"] = df["message"].apply(
        classificar_palavras_chave
    )

    df["correct_ai"] = (
        df["expected_category"] ==
        df["predicted_category"]
    )

    df["correct_baseline"] = (
        df["expected_category"] ==
        df["baseline_category"]
    )

    pasta = ROOT / "results"
    pasta.mkdir(parents=True, exist_ok=True)

    metricas = []

    metodos = {
        "Gemini": "predicted_category",
        "Baseline": "baseline_category"
    }

    for metodo, coluna in metodos.items():

        resultado = calcular_metricas(
            df["expected_category"],
            df[coluna]
        )

        resultado["method"] = metodo
        metricas.append(resultado)

        print(f"\n{'=' * 50}")
        print(f"MÉTODO: {metodo}")
        print("=" * 50)

        for metrica, valor in resultado.items():
            if metrica != "method":
                print(f"{metrica}: {valor:.2%}")

        relatorio = classification_report(
            df["expected_category"],
            df[coluna],
            labels=CATEGORIAS,
            zero_division=0,
            output_dict=True
        )

        pd.DataFrame(relatorio).transpose().to_csv(
            pasta / f"report_{metodo.lower()}.csv"
        )

        matriz = confusion_matrix(
            df["expected_category"],
            df[coluna],
            labels=CATEGORIAS
        )

        pd.DataFrame(
            matriz,
            index=CATEGORIAS,
            columns=CATEGORIAS
        ).to_csv(
            pasta / f"confusion_{metodo.lower()}.csv"
        )

    df_metricas = pd.DataFrame(metricas)

    df_metricas.to_csv(
        pasta / "metrics.csv",
        index=False
    )

    df.to_csv(
        pasta / "comparison.csv",
        index=False,
        encoding="utf-8-sig"
    )

    erros_ia = df[~df["correct_ai"]]

    erros_ia.to_csv(
        pasta / "errors_ai.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nERROS DA INTELIGÊNCIA ARTIFICIAL:")

    print(erros_ia[
        [
            "message_id",
            "message",
            "expected_category",
            "predicted_category"
        ]
    ].to_string(index=False))

    print("\nAvaliação finalizada!")
    print(f"Resultados salvos em: {pasta}")


if __name__ == "__main__":
    avaliar()