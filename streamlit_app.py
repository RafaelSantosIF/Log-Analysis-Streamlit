import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.ticker as ticker
import plotly.express as px
import plotly.graph_objects as go


@st.cache_data
def load_data(path_or_buffer):
    df = pd.read_csv(path_or_buffer, dtype=str)
    df['Date'] = df.get('Date', pd.Series([], dtype=str)).fillna('').astype(str)
    df['Time'] = df.get('Time', pd.Series([], dtype=str)).fillna('00:00:00')
    df['Month'] = df.get('Month', pd.Series([], dtype=str)).fillna('')
    df['EventTemplate'] = df.get('EventTemplate', pd.Series([], dtype=str))
    df['Content'] = df.get('Content', pd.Series([], dtype=str))
    df['EventTemplate'] = df['EventTemplate'].fillna(df['Content']).astype(str)
    datetime_str = df['Month'].str.strip() + ' ' + df['Date'].str.strip() + ' ' + df['Time'].str.strip() + ' 2005'
    df['datetime'] = pd.to_datetime(datetime_str, format='%b %d %H:%M:%S %Y', errors='coerce')
    df['hour'] = df['datetime'].dt.hour
    return df


def sidebar_filters(df):
    st.sidebar.header('Filtros')
    # Date range (start empty)
    date_range = None
    if df['datetime'].notna().any():
        min_date = df['datetime'].min().date()
        max_date = df['datetime'].max().date()
        # user can select a range; default is empty list to indicate no filtering
        date_range = st.sidebar.date_input('Período (data)', [], min_value=min_date, max_value=max_date)

    # Component filter (empty means all)
    components = sorted(df.get('Component', pd.Series([], dtype=str)).dropna().unique())
    selected_components = st.sidebar.multiselect('Componente', options=components, default=[])

    # EventTemplate filter (grouped by two-word prefix, empty means all)
    # compute counts to identify singletons
    template_counts = df['EventTemplate'].value_counts()
    prefixes = []
    for tpl in template_counts.index:
        words = tpl.split()
        pref = ' '.join(words[:2]) if len(words) > 1 else words[0]
        prefixes.append(pref)
    prefix_counts = pd.Series(prefixes).value_counts()
    # keep prefixes that correspond to at least one template with count>1
    valid_prefixes = [p for p in prefix_counts.index if (template_counts[template_counts.index.to_series().apply(lambda t: t.startswith(p))] > 1).any()]
    selected_events = st.sidebar.multiselect('Eventos (prefixo)', options=valid_prefixes, default=[])
    unique_only = st.sidebar.checkbox('Mostrar somente eventos únicos', value=False)

    # Hour range
    hour_min, hour_max = st.sidebar.slider('Horas (intervalo)', 0, 23, (0, 23))

    return date_range, selected_components, selected_events, (hour_min, hour_max), unique_only


def apply_filters(df, date_range, components, events, hour_range, unique_only=False):
    d = df.copy()
    if date_range and len(date_range) == 2:
        start = pd.to_datetime(pd.to_datetime(date_range[0]).strftime('%Y-%m-%d'))
        end = pd.to_datetime(pd.to_datetime(date_range[1]).strftime('%Y-%m-%d')) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        d = d[(d['datetime'] >= start) & (d['datetime'] <= end)]
    if components:
        d = d[d.get('Component', '').isin(components)]
    if events:
        # events here are prefixes; match templates starting with any selected prefix
        pattern = '|'.join([f"^{p}" for p in events])
        d = d[d['EventTemplate'].str.contains(pattern, na=False)]
    # hour_range always has a value; skip filtering if full span selected
    if hour_range and not (hour_range[0] == 0 and hour_range[1] == 23):
        d = d[d['hour'].between(hour_range[0], hour_range[1])]
    if unique_only:
        counts = df['EventTemplate'].value_counts()
        singles = counts[counts == 1].index
        d = d[d['EventTemplate'].isin(singles)]
    return d


def main():
    st.set_page_config(page_title='Log Analysis', layout='wide')
    st.title('Análise de Logs — Streamlit')

    st.sidebar.header('Fonte de dados')
    uploaded = st.sidebar.file_uploader('Faça upload do CSV (opcional)', type=['csv'])
    default_path = 'Linux_2k.log_structured.csv'

    if uploaded is not None:
        df = load_data(uploaded)
    else:
        try:
            df = load_data(default_path)
        except Exception as e:
            st.sidebar.error(f'Erro ao abrir arquivo padrão: {e}')
            st.info('Faça upload de um arquivo CSV com a estrutura esperada.')
            return

    date_range, selected_components, selected_events, hour_range, unique_only = sidebar_filters(df)
    df_filtered = apply_filters(df, date_range, selected_components, selected_events, hour_range, unique_only)

    total_events = len(df_filtered)
    freq_by_event = df_filtered['EventTemplate'].value_counts()
    freq_by_component = df_filtered.get('Component', pd.Series([], dtype=str)).value_counts()

    st.subheader('Resumo')
    col1, col2, col3 = st.columns(3)
    col1.metric('Total eventos (filtro)', f'{total_events:,}')
    col2.metric('Eventos únicos', f'{freq_by_event.size:,}')
    top_component = freq_by_component.index[0] if not freq_by_component.empty else 'N/A'
    col3.metric('Componente mais frequente', top_component)

    st.subheader('Top eventos')
    st.dataframe(freq_by_event.head(100).rename_axis('Evento').reset_index(name='Contagem'))

    st.subheader('Gráficos interativos')
    # Top events chart
    top_n = st.selectbox('Top N eventos a exibir', options=[5,10,20,50], index=1)
    top_events = freq_by_event.head(top_n).reset_index()
    top_events.columns = ['EventTemplate', 'count']
    if not top_events.empty:
        fig_px = px.bar(top_events, x='count', y='EventTemplate', orientation='h', title=f'Top {top_n} eventos', text='count')
        fig_px.update_layout(yaxis={'categoryorder':'total ascending'}, height=400)
        st.plotly_chart(fig_px, use_container_width=True)

    # Hourly distribution
    st.subheader('Distribuição por hora')
    hour_counts = df_filtered['hour'].value_counts().reindex(range(24), fill_value=0).reset_index()
    hour_counts.columns = ['hour', 'count']
    fig_hours = px.bar(hour_counts, x='hour', y='count', title='Eventos por hora (0-23)')
    fig_hours.update_layout(xaxis=dict(dtick=1))
    st.plotly_chart(fig_hours, use_container_width=True)

    # Heatmap: component vs hour
    if 'Component' in df_filtered.columns and df_filtered['Component'].notna().any():
        pivot = df_filtered.pivot_table(index='Component', columns='hour', values='EventTemplate', aggfunc='count', fill_value=0)
        if not pivot.empty:
            fig_heat = go.Figure(data=go.Heatmap(
                z=pivot.values,
                x=pivot.columns.astype(str),
                y=pivot.index,
                colorscale='Viridis'
            ))
            fig_heat.update_layout(title='Heatmap: Component x Hora', xaxis_title='Hora', yaxis_title='Componente', height=400)
            st.plotly_chart(fig_heat, use_container_width=True)

    st.subheader('Explorar dados filtrados')
    st.write(f'{len(df_filtered):,} registros correspondentes')
    st.dataframe(df_filtered.head(500))

    csv_bytes = df_filtered.to_csv(index=False).encode('utf-8')
    st.download_button('Baixar CSV filtrado', data=csv_bytes, file_name='filtered_logs.csv', mime='text/csv')

    st.sidebar.markdown('---')
    st.sidebar.write('Arquivo usado:')
    st.sidebar.write(uploaded.name if uploaded is not None else default_path)


if __name__ == '__main__':
    main()
