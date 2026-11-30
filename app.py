from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title='NordTech | Vadības panelis', layout='wide')
@st.cache_data
def load():
    return pd.read_csv(Path(__file__).with_name('enriched_data.csv'), parse_dates=['Day'])

df = load()
st.sidebar.header('Atlase')
choices = ['Visas kategorijas'] + sorted(df.Product_Category.unique())
cat = st.sidebar.selectbox('Produktu kategorija', choices)
lo, hi = df.Day.min().date(), df.Day.max().date()
dates = st.sidebar.date_input('Notikumu periods', (lo, hi), min_value=lo, max_value=hi,format='DD.MM.YYYY')
st.title('NordTech · pārdošana un kvalitāte')
if len(dates) != 2:
    st.info('Izvēlies perioda beigu datumu.')
    st.stop()
v = df[df.Day.dt.date.between(*dates)]
if cat != choices[0]:
    v = v[v.Product_Category.eq(cat)]
st.caption(f'{dates[0]:%d.%m.%Y} – {dates[1]:%d.%m.%Y}  ·  {cat}  ·  Katra notikuma faktiskais datums')
def number(x):
    return f'{x:,.2f}'.replace(',',' ').replace('.',',')
cards = st.columns(4)
for col,label,val in zip(cards,['Apmaksātie pirkumi','Ieņēmumi, NV','Zināmās atmaksas, NV','Klientu ziņas'],
                        [int(v.Paid.sum()),number(v.Sales.sum()),number(v.Refund.sum()),int(v.Event.eq('Ziņa').sum())]):
    col.metric(label,val)
st.caption(f'NV = avota nominālvienības. Apstiprinātas atmaksas bez summas atlasē: {int(v.Unknown_amount.sum())}.')
if v.empty:
    st.info('Šai atlasei nav notikumu.')
    st.stop()
left,right = st.columns(2)
daily = v[v.Event.eq('Pirkums')].groupby('Day',as_index=False).Sales.sum()
with left:
    st.subheader('Ieņēmumi pa dienām')
    st.altair_chart(alt.Chart(daily).mark_line(point=True,color='#19796c').encode(
        x=alt.X('Day:T',title='Pirkuma datums'), y=alt.Y('Sales:Q',title='Ieņēmumi, NV'),
        tooltip=[alt.Tooltip('Day:T',title='Datums'),alt.Tooltip('Sales:Q',title='NV',format=',.2f')]).properties(height=205).interactive(),width='stretch')
with right:
    st.subheader('Klientu ziņu tēmas')
    counts = v[v.Event.eq('Ziņa')].groupby('Theme').size().reset_index(name='Skaits')
    st.altair_chart(alt.Chart(counts).mark_bar(color='#34668b').encode(
        y=alt.Y('Theme:N',sort='-x',title=None),x=alt.X('Skaits:Q',title='Ziņu skaits'),
        tooltip=['Theme:N','Skaits:Q']).properties(height=205).interactive(),width='stretch')
st.subheader('Produkti ar lielāko apstiprināto atmaksu skaitu')
table = v[v.Processed.eq(1)].groupby('Product_Name').agg(Atmaksas=('ID','size'),Summa=('Refund',lambda s:s.sum(min_count=1))).sort_values('Atmaksas',ascending=False)
st.dataframe(table.rename_axis('Produkts').rename(columns={'Summa':'Zināmā summa, NV'}),width='stretch',height=215)
