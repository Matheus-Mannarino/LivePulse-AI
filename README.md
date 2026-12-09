# LivePulse AI

**Inteligência artificial aplicada ao monitoramento operacional de transmissões esportivas.**

## Sobre o projeto

O LivePulse AI é uma prova de conceito que propõe transformar mensagens de chats de transmissões esportivas em inteligência operacional, utilizando processamento de linguagem natural e inteligência artificial generativa.

A solução busca auxiliar equipes de tecnologia na identificação de potenciais incidentes técnicos relatados pela audiência, complementando os mecanismos tradicionais de monitoramento.

## Tecnologias

- Python
- Pandas
- YouTube Data API v3
- Google Gemini 3.1 Flash-Lite
- Pydantic
- Scikit-learn
- Streamlit (planejado)
- Plotly (planejado)

## Funcionalidades implementadas

- Integração com a API oficial do YouTube.
- Identificação de transmissões e chats ativos.
- Coleta e validação estrutural de mensagens.
- Classificação semântica em oito categorias.
- Análise de sentimento.
- Processamento em lotes e respostas estruturadas em JSON.
- Classificador de referência baseado em palavras-chave.
- Avaliação quantitativa e comparação entre os métodos.

## Resultados preliminares

Experimento realizado com 200 mensagens sintéticas, distribuídas igualmente entre oito categorias.

| Métrica | Gemini | Palavras-chave |
|---|---:|---:|
| Acurácia | 98,50% | 51,50% |
| Precisão macro | 98,59% | 62,79% |
| Recall macro | 98,50% | 51,50% |
| F1-score macro | 98,50% | 52,25% |
| Precisão técnica | 100,00% | 78,67% |
| Recall técnico | 99,00% | 59,00% |
| F1-score técnico | 99,50% | 67,43% |

Os resultados são restritos ao conjunto sintético avaliado e não representam uma validação do desempenho em transmissões reais. A comparação possui caráter exploratório.

## Privacidade e governança

As mensagens reais coletadas foram utilizadas para validação da integração com o YouTube. Os experimentos de inteligência artificial foram conduzidos exclusivamente com dados sintéticos.

A utilização operacional de dados reais está condicionada às permissões e políticas aplicáveis.

## Roadmap

- [x] Definição da proposta e dos requisitos
- [x] Integração com a API do YouTube
- [x] Validação da coleta de dados
- [x] Integração com o Gemini
- [x] Classificação semântica
- [x] Avaliação comparativa
- [ ] Simulação de transmissões
- [ ] Motor de detecção de incidentes
- [ ] Dashboard operacional
- [ ] Testes integrados
- [ ] Documentação final

## Status

Em desenvolvimento — Prova de conceito.