import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
TECH = ["problema_audio", "problema_video", "travamento", "sincronizacao"]
LABELS = dict(zip(TECH + ["feedback_transmissao", "reacao_partida", "oportunidade_conteudo", "outros"],
                  ["Áudio", "Vídeo", "Travamento", "Sincronização", "Feedback da transmissão", "Reação à partida", "Oportunidade de conteúdo", "Outros"]))
COLORS = dict(zip(LABELS.values(), ["#F59E0B", "#38BDF8", "#F87171", "#A78BFA", "#34D399", "#64748B", "#2DD4BF", "#94A3B8"]))


def load_data(root=ROOT):
    folder = root / "results/monitor_ia"
    def csv(name):
        return pd.read_csv(folder / f"{name}.csv", keep_default_na=False)
    tables = {name: csv(name) for name in ("windows", "alerts", "alert_events", "alert_evidence", "incident_evaluation")}
    dates = {"windows": ["window_start", "window_end"], "alerts": ["detected_at", "closed_at"],
             "alert_events": ["event_at"], "alert_evidence": ["published_at"],
             "incident_evaluation": ["expected_start", "expected_end", "detected_at", "closed_at"]}
    for name, cols in dates.items():
        for col in cols:
            tables[name][col] = pd.to_datetime(tables[name][col].replace("", None), format="ISO8601", utc=True)
    messages = pd.read_csv(root / "data/processed/broadcast_classified.csv", keep_default_na=False)
    messages["published_at"] = pd.to_datetime(messages["published_at"], format="ISO8601", utc=True)
    metrics = json.loads((folder / "monitor_metrics.json").read_text(encoding="utf-8"))
    comparison = pd.read_csv(root / "results/metrics.csv")
    control = json.loads((root / "results/monitor_controlado/monitor_metrics.json").read_text(encoding="utf-8"))
    if metrics["mode"] != "ia" or len(messages) != metrics["messages"]:
        raise ValueError("Resultados incompatíveis com o modo IA.")
    return tables, messages, metrics, comparison, control


def replay(tables, messages, minute):
    start = tables["windows"]["window_start"].min()
    cutoff = start + pd.Timedelta(minutes=minute)
    visible = messages[messages["published_at"] < cutoff]
    windows = tables["windows"][tables["windows"]["window_end"] <= cutoff].copy()
    events = tables["alert_events"][tables["alert_events"]["event_at"] <= cutoff].copy()
    opened = events[events["event"] == "abertura"]
    closed = set(events.loc[events["event"] == "encerramento", "alert_id"])
    active = opened[~opened["alert_id"].isin(closed)]
    evidence = tables["alert_evidence"][tables["alert_evidence"]["published_at"] < cutoff]
    evidence = evidence[evidence["alert_id"].isin(opened["alert_id"])]
    return start, visible, windows, events, opened, active, evidence


def fmt_elapsed(ts, start):
    if pd.isna(ts):
        return "—"
    seconds = int((ts - start).total_seconds())
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def main():
    st.set_page_config(page_title="LivePulse AI", page_icon="📡", layout="wide")
    st.markdown("""<style>
    .block-container {max-width: 1550px; padding-top: 4.5rem; padding-bottom: 1.5rem;}
    [data-testid="stMetric"] {border: 1px solid #2B3D52; border-radius: 10px; padding: 10px 14px; background: #101C2B;}
    [data-testid="stVerticalBlock"] {gap: .65rem;}
    h1,h2,h3 {letter-spacing: -0.025em;}
    .lp-header {display:flex; align-items:center; gap:14px; padding:7px 0 9px;}
    .lp-symbol {display:flex; align-items:center; justify-content:center; width:46px; height:46px; border:1px solid #286251; border-radius:10px; background:#142D2D; flex-shrink:0;}
    .lp-brand {font-size:30px; line-height:1.12; letter-spacing:-1px; font-weight:750; color:#F1F5F9;}
    .lp-brand span {color:#34D399;}
    .lp-subtitle {font-size:11px; letter-spacing:1.3px; color:#A4B5C8; margin-top:5px;}
    .lp-badge {margin-left:auto; padding:6px 10px; border:1px solid #40566F; border-radius:6px; color:#C2D4E7; font-size:10px; font-weight:700; letter-spacing:1px; white-space:nowrap;}
    .lp-replay {padding:8px 12px; border-left:3px solid #64748B; background:#142235; border-radius:4px; color:#B9C9DC; font-size:12px; line-height:1.5;}
    @media(max-width:700px) {.lp-badge {display:none;} .lp-brand {font-size:25px;} .lp-subtitle {letter-spacing:.4px;}}

    </style>""", unsafe_allow_html=True)
    st.markdown("""<div class="lp-header">
      <div class="lp-symbol"><svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><path d="M2 16 H8 L12 8 L17 24 L22 12 L25 16 H30" fill="none" stroke="#34D399" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
      <div><div class="lp-brand">LivePulse <span>AI</span></div><div class="lp-subtitle">BROADCAST INTELLIGENCE · MONITORAMENTO OPERACIONAL</div></div>
      <div class="lp-badge">PROVA DE CONCEITO</div>
    </div>
    <div class="lp-replay"><strong>REPLAY OFFLINE</strong> · Dados integralmente sintéticos · Classificações obtidas pelo Gemini · Não é uma transmissão ao vivo.</div>""", unsafe_allow_html=True)
    try:
        tables, messages, metrics, comparison, control = load_data()
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Não foi possível carregar os resultados: {exc}")
        st.stop()
    monitor_tab, history_tab, test_tab = st.tabs(["Monitor operacional", "Alertas e evidências", "Validação experimental"])
    with st.sidebar:
        st.header("Controle da simulação")
        st.caption("TRANSMISSÃO SINTÉTICA · REPLAY")
        duration = int((tables["windows"]["window_end"].max() - tables["windows"]["window_start"].min()).total_seconds() / 60)
        minute = st.slider("Minutos concluídos", 0, duration, min(13, duration))
        st.progress(minute / duration, text=f"{minute:02d}:00 / {duration:02d}:00")
        st.caption("Avance o controle para reproduzir as janelas já classificadas. Não há chamadas à API.")
        st.divider()
        st.subheader("Regra de alerta")
        st.write(f"**{metrics['min_reports']} relatos** da mesma categoria e **{metrics['min_share']:.0%}** das mensagens da janela de 1 minuto.")
        st.caption("A redução dos relatos encerra o alerta, mas não confirma a resolução técnica.")
    start, visible, windows, events, opened, active, evidence = replay(tables, messages, minute)
    with monitor_tab:
        st.subheader(f"Visão operacional · {minute:02d}:00 / {duration:02d}:00")
        cols = st.columns(4)
        cols[0].metric("Mensagens analisadas", f"{len(visible):,}".replace(",", "."))
        cols[1].metric("Relatos técnicos", int(visible["predicted_category"].isin(TECH).sum()))
        cols[2].metric("Alertas ativos", len(active))
        cols[3].metric("Alertas emitidos", len(opened))
        if len(active):
            for row in active.itertuples():
                st.warning(f"Possível incidente de {LABELS[row.category].lower()} · {row.alert_id} · aberto em {fmt_elapsed(row.event_at, start)}. Recomenda-se investigação técnica.")
        elif minute == 0:
            st.info("Replay ainda não iniciado. Avance o controle para analisar a primeira janela.")
        else:
            st.success("Nenhum alerta ativo neste ponto do replay. Isso não confirma a ausência de falhas técnicas.")
        if windows.empty:
            st.caption("Avance pelo menos um minuto para visualizar os indicadores.")
        else:
            windows["Categoria"] = windows["category"].map(LABELS)
            windows["Percentual"] = 100 * windows["report_share"]
            windows["Minuto concluído"] = windows["minute"] + 1
            fig = px.line(windows, x="Minuto concluído", y="Percentual", color="Categoria", markers=True,
                          color_discrete_map=COLORS, labels={"Percentual":"Relatos na janela (%)", "technical_reports":"Relatos técnicos", "total_messages":"Total de mensagens"},
                          hover_data={"technical_reports":True,"total_messages":True})
            fig.add_hline(y=100*metrics["min_share"], line_dash="dash", line_color="#94A3B8", annotation_text="Limite percentual")
            fig.update_layout(height=300, legend=dict(orientation="h", y=1.10, title_text=""), margin=dict(t=35,b=15,l=10,r=10))
            fig.update_xaxes(range=[0,duration], dtick=5)
            st.markdown("#### Monitoramento de relatos técnicos")
            st.plotly_chart(fig, use_container_width=True)
            st.caption("O percentual é apenas uma das condições. O alerta também exige o número mínimo de relatos.")
            left, right = st.columns(2)
            volume = windows.drop_duplicates("minute")
            with left:
                st.markdown("#### Volume do chat")
                fig = px.bar(volume, x="Minuto concluído", y="total_messages", labels={"total_messages":"Mensagens"}, color_discrete_sequence=["#64748B"])
                fig.update_xaxes(range=[0,duration], dtick=5)
                fig.update_layout(height=270, margin=dict(t=10,b=10,l=10,r=10))
                st.plotly_chart(fig, use_container_width=True)
            with right:
                st.markdown("#### Categorias identificadas")
                counts = visible["predicted_category"].map(LABELS).value_counts().rename_axis("Categoria").reset_index(name="Mensagens")
                fig = px.bar(counts.sort_values("Mensagens"), x="Mensagens", y="Categoria", orientation="h", color="Categoria", color_discrete_map=COLORS)
                fig.update_layout(height=270, showlegend=False, margin=dict(t=10,b=10,l=10,r=10))
                st.plotly_chart(fig, use_container_width=True)
    with history_tab:
        st.subheader("Alertas registrados até o minuto selecionado")
        if opened.empty:
            st.write("Nenhum alerta emitido neste ponto do replay.")
        else:
            selected = st.selectbox("Selecione o alerta", opened["alert_id"].tolist(), format_func=lambda i: f"{i} · {LABELS[opened.loc[opened['alert_id']==i,'category'].iloc[0]]}")
            history = events[events["alert_id"] == selected].copy()
            history["Horário simulado"] = history["event_at"].map(lambda ts: fmt_elapsed(ts,start))
            history["Evento"] = history["event"].map({"abertura":"Abertura","manutencao":"Manutenção","encerramento":"Encerramento"})
            history["Proporção"] = history["report_share"].map(lambda v: f"{v:.1%}".replace(".", ","))
            if selected in set(active["alert_id"]):
                st.warning("Estado: ativo · investigação técnica recomendada.")
            else:
                st.success("Estado: encerrado · relatos abaixo dos critérios; resolução técnica não confirmada.")
            st.dataframe(history[["Horário simulado","Evento","technical_reports","Proporção"]].rename(columns={"technical_reports":"Relatos"}), hide_index=True, use_container_width=True)
            st.markdown("#### Evidências textuais")
            proof = evidence[evidence["alert_id"] == selected].copy()
            proof["Horário simulado"] = proof["published_at"].map(lambda ts: fmt_elapsed(ts,start))
            st.dataframe(proof[["Horário simulado","message_id","message"]].rename(columns={"message_id":"ID","message":"Mensagem sintética"}), hide_index=True, use_container_width=True)
            st.caption("Amostras de relatos classificados pela IA. Investigação humana é necessária antes de confirmar uma falha.")
    with test_tab:
        st.subheader("Resultados completos dos experimentos")
        st.caption("Esta aba é retrospectiva e não acompanha o minuto do replay. O gabarito é usado apenas para avaliação.")
        cols = st.columns(3)
        cols[0].metric("Incidentes detectados", f"{metrics['detected_incidents']}/{metrics['planned_incidents']}")
        cols[1].metric("Alertas sem correspondência", metrics["unmatched_alerts"])
        delay = metrics["mean_detection_delay_seconds"]
        cols[2].metric("Atraso médio simulado", f"{delay:.0f} s" if delay is not None else "—")
        st.markdown("#### Classificação semântica × palavras-chave")
        keys = {"accuracy":"Acurácia", "f1_macro":"F1 macro", "technical_precision":"Precisão técnica", "technical_recall":"Recall técnico", "technical_f1":"F1 técnico"}
        comp = comparison.melt(id_vars="method", value_vars=list(keys), var_name="Métrica", value_name="Valor")
        comp["Métrica"] = comp["Métrica"].map(keys)
        comp["method"] = comp["method"].replace({"Baseline": "Palavras-chave"})
        fig = px.bar(comp, x="Métrica", y="Valor", color="method", barmode="group", color_discrete_map={"Gemini":"#34D399", "Palavras-chave":"#64748B"}, labels={"method":"Método"})
        fig.update_yaxes(tickformat=".0%", range=[0,1.12], title=None)
        fig.update_xaxes(title=None)
        fig.update_traces(texttemplate="%{y:.1%}", textposition="outside", cliponaxis=False)
        fig.update_layout(height=310, legend=dict(orientation="h", y=1.12, title_text=""), margin=dict(t=35,b=15,l=10,r=10), separators=",.")
        st.plotly_chart(fig, use_container_width=True)
        st.caption("200 mensagens sintéticas balanceadas; baseline simples e comparação exploratória. Sentimento não foi avaliado quantitativamente.")
        st.markdown("#### Monitoramento controlado × integrado")
        names = {"detected_incidents":"Incidentes detectados", "alerts_generated":"Alertas gerados", "unmatched_alerts":"Alertas sem correspondência", "false_positive_windows":"Janelas falso-positivas", "false_negative_windows":"Janelas falso-negativas", "mean_detection_delay_seconds":"Atraso médio simulado (s)"}
        st.dataframe(pd.DataFrame([{"Indicador":label,"Controlado":control[key],"IA":metrics[key]} for key,label in names.items()]), hide_index=True, use_container_width=True)
        inc = tables["incident_evaluation"].copy()
        inc["Categoria"] = inc["category"].map(LABELS)
        for col in ["expected_start","expected_end","detected_at","closed_at"]:
            inc[col] = inc[col].map(lambda ts: fmt_elapsed(ts,start))
        st.dataframe(inc[["incident_id","Categoria","expected_start","expected_end","detected_at","closed_at"]].rename(columns={"incident_id":"Incidente", "expected_start":"Início planejado", "expected_end":"Fim planejado", "detected_at":"Detecção", "closed_at":"Encerramento"}), hide_index=True, use_container_width=True)
        st.caption("Teste com 2.000 mensagens e 105 textos distintos. Atrasos simulados não incluem latência da API. Não há validação operacional em uma live real.")


if __name__ == "__main__":
    main()
