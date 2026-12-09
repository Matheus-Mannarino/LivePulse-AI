import pandas as pd
from pathlib import Path

pasta = Path("data/raw")

arquivos = list(pasta.glob("messages_*.csv"))

if not arquivos:
    raise FileNotFoundError("Nenhum arquivo CSV encontrado.")

arquivo = max(arquivos, key=lambda x: x.stat().st_mtime)

df = pd.read_csv(arquivo)

print(f"Arquivo: {arquivo.name}")
print(f"Total de registros: {len(df)}")

print("\nEstrutura da base:")
df.info()

print("\nValores ausentes:")
print(df.isnull().sum())

print("\nIDs duplicados:")
print(df["message_id"].duplicated().sum())