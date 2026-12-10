import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SYNTHETIC = ROOT / 'data' / 'synthetic'
PROCESSED = ROOT / 'data' / 'processed'
RESULTS = ROOT / 'results'
TECHNICAL = ['problema_audio', 'problema_video', 'travamento', 'sincronizacao']
CATEGORIES = TECHNICAL + ['feedback_transmissao', 'reacao_partida', 'oportunidade_conteudo', 'outros']
MIN_REPORTS = 10
MIN_SHARE = 0.10
STEP = pd.Timedelta(minutes=1)


def load_input(mode):
    messages = pd.read_csv(SYNTHETIC / 'broadcast_simulation.csv', dtype=str, keep_default_na=False)
    if not messages['message_id'].is_unique or not messages['video_id'].eq('SIMULACAO_001').all():
        raise ValueError('Base sintética inválida.')
    if mode == 'controlado':
        labels = pd.read_csv(SYNTHETIC / 'simulation_ground_truth.csv', dtype=str)
        labels = labels.rename(columns={'expected_category': 'input_category'})
    else:
        path = PROCESSED / 'broadcast_classified.csv'
        if not path.exists():
            raise FileNotFoundError('Classificação da simulação pela IA ainda não disponível.')
        labels = pd.read_csv(path, dtype=str, keep_default_na=False)
        check = messages.merge(labels, on=['message_id', 'video_id', 'published_at', 'message'], validate='one_to_one')
        if len(check) != len(messages) or len(labels) != len(messages):
            raise ValueError('Classificações não correspondem à simulação atual.')
        labels = labels.rename(columns={'predicted_category': 'input_category'})
    if not labels['message_id'].is_unique or set(labels['message_id']) != set(messages['message_id']):
        raise ValueError('IDs das classificações incompatíveis com a simulação.')
    df = messages.merge(labels[['message_id', 'input_category']], on='message_id', validate='one_to_one')
    if not df['input_category'].isin(CATEGORIES).all():
        raise ValueError('Categoria ausente ou inválida.')
    df['published_at'] = pd.to_datetime(df['published_at'], format='ISO8601', utc=True)
    if df['published_at'].isna().any():
        raise ValueError('Horários inválidos.')
    return df.sort_values('published_at')


def monitor(df, min_reports=MIN_REPORTS, min_share=MIN_SHARE):
    if df.empty:
        raise ValueError('Não há mensagens para monitorar.')
    df = df.copy()
    df['window_start'] = df['published_at'].dt.floor('min')
    start = df['window_start'].min()
    end = df['window_start'].max() + STEP
    windows, alerts, events, evidence = [], [], [], []
    active = {}
    for window_start in pd.date_range(start, end, freq='min', inclusive='left'):
        window_end = window_start + STEP
        batch = df[df['window_start'].eq(window_start)]
        total = len(batch)
        for category in TECHNICAL:
            reports = batch[batch['input_category'].eq(category)]
            count = len(reports)
            share = count / total if total else 0.0
            triggered = count >= min_reports and share >= min_share
            alert = active.get(category)
            event = 'sem_alerta'

            if not total:
                event = 'sem_dados'
            elif triggered:
                if alert is None:
                    alert = {'alert_id': f'ALT{len(alerts) + 1:03d}', 'category': category,
                             'first_window_start': window_start, 'detected_at': window_end,
                             'last_triggered_window_end': window_end, 'closed_at': pd.NaT,
                             'status': 'aberto', 'triggered_windows': 0, 'peak_reports': 0,
                             'peak_share': 0.0}
                    alerts.append(alert)
                    active[category] = alert
                    event = 'abertura'
                else:
                    event = 'manutencao'
                alert['last_triggered_window_end'] = window_end
                alert['triggered_windows'] += 1
                alert['peak_reports'] = max(alert['peak_reports'], count)
                alert['peak_share'] = max(alert['peak_share'], share)
                for row in reports.itertuples(index=False):
                    evidence.append({'alert_id': alert['alert_id'], 'message_id': row.message_id,
                                     'published_at': row.published_at, 'message': row.message})
            elif alert is not None:
                alert['closed_at'] = window_end
                alert['status'] = 'encerrado'
                del active[category]
                event = 'encerramento'
            windows.append({'window_start': window_start, 'window_end': window_end,
                            'minute': int((window_start - start) / STEP), 'category': category,
                            'total_messages': total, 'technical_reports': count,
                            'report_share': share, 'triggered': triggered,
                            'event': event, 'alert_id': alert['alert_id'] if alert else ''})
            if event in {'abertura', 'manutencao', 'encerramento'}:
                events.append({'alert_id': alert['alert_id'], 'category': category, 'event': event,
                               'event_at': window_end, 'technical_reports': count, 'report_share': share})
    for alert in active.values():
        alert['status'] = 'aberto_ao_final'
    return (pd.DataFrame(windows), pd.DataFrame(alerts, columns=['alert_id','category','first_window_start','detected_at','last_triggered_window_end','closed_at','status','triggered_windows','peak_reports','peak_share']),
            pd.DataFrame(events, columns=['alert_id','category','event','event_at','technical_reports','report_share']),
            pd.DataFrame(evidence, columns=['alert_id','message_id','published_at','message']))


def evaluate(windows, alerts):
    truth = pd.read_csv(SYNTHETIC / 'simulation_incidents.csv')
    truth['start_at'] = pd.to_datetime(truth['start_at'], format='ISO8601', utc=True)
    truth['end_at'] = pd.to_datetime(truth['end_at'], format='ISO8601', utc=True)
    matched = set()
    rows = []
    for incident in truth.itertuples(index=False):
        candidates = alerts[(alerts['category'] == incident.category) &
                            (alerts['detected_at'] > incident.start_at) &
                            (alerts['detected_at'] <= incident.end_at) &
                            (~alerts['alert_id'].isin(matched))].sort_values('detected_at')
        if candidates.empty:
            rows.append({'incident_id': incident.incident_id, 'category': incident.category,
                         'expected_start': incident.start_at, 'expected_end': incident.end_at,
                         'detected': False, 'alert_id': '', 'detected_at': pd.NaT,
                         'detection_delay_seconds': None, 'closed_at': pd.NaT, 'closure_delay_seconds': None})
        else:
            a = candidates.iloc[0]
            matched.add(a['alert_id'])
            rows.append({'incident_id': incident.incident_id, 'category': incident.category,
                         'expected_start': incident.start_at, 'expected_end': incident.end_at,
                         'detected': True, 'alert_id': a['alert_id'], 'detected_at': a['detected_at'],
                         'detection_delay_seconds': (a['detected_at'] - incident.start_at).total_seconds(),
                         'closed_at': a['closed_at'], 'closure_delay_seconds': (a['closed_at'] - incident.end_at).total_seconds() if pd.notna(a['closed_at']) else None})
    eval_df = pd.DataFrame(rows)
    
    expected = pd.Series(False, index=windows.index)
    for i in truth.itertuples(index=False):
        expected |= (windows['category'].eq(i.category) & (windows['window_start'] >= i.start_at) & (windows['window_start'] < i.end_at))
    windows = windows.copy()
    windows['expected_trigger'] = expected
    pred = windows['triggered']
    delays = eval_df['detection_delay_seconds'].dropna()
    metrics = {'planned_incidents': len(truth), 'detected_incidents': len(matched),
               'missed_incidents': len(truth)-len(matched), 'alerts_generated': len(alerts),
               'unmatched_alerts': len(alerts)-len(matched),
               'mean_detection_delay_seconds': float(delays.mean()) if len(delays) else None,
               'false_positive_windows': int((pred & ~expected).sum()),
               'false_negative_windows': int((~pred & expected).sum()),
               'true_positive_windows': int((pred & expected).sum()),
               'true_negative_windows': int((~pred & ~expected).sum())}
    return windows, eval_df, metrics


def run(mode):
    df = load_input(mode)
    windows, alerts, events, evidence = monitor(df)
    windows, incidents, metrics = evaluate(windows, alerts)
    metrics = {'mode': mode, 'input_source': 'rotulos_de_referencia' if mode == 'controlado' else 'classificacoes_da_ia',
               'messages': len(df), 'min_reports': MIN_REPORTS, 'min_share': MIN_SHARE, **metrics}
    folder = RESULTS / f'monitor_{mode}'
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in [('windows', windows), ('alerts', alerts), ('alert_events', events), ('alert_evidence', evidence), ('incident_evaluation', incidents)]:
        table.to_csv(folder / f'{name}.csv', index=False, encoding='utf-8-sig')
    (folder / 'monitor_metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Modo: {mode} | Fonte: {metrics["input_source"]}')
    print(f'Mensagens analisadas: {len(df)}')
    print(f'Incidentes detectados: {metrics["detected_incidents"]}/{metrics["planned_incidents"]}')
    print(f'Alertas gerados: {metrics["alerts_generated"]} | Alertas sem correspondência: {metrics["unmatched_alerts"]}')
    print(f'Janelas falso-positivas: {metrics["false_positive_windows"]} | Janelas falso-negativas: {metrics["false_negative_windows"]}')
    print(f'Atraso médio simulado de detecção (s): {metrics["mean_detection_delay_seconds"]}')
    print('\n', incidents[['incident_id','category','detected','detection_delay_seconds','closure_delay_seconds']].to_string(index=False))
    print(f'\nResultados salvos em: {folder}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--controlado', action='store_true')
    group.add_argument('--ia', action='store_true')
    args = parser.parse_args()
    run('controlado' if args.controlado else 'ia')
