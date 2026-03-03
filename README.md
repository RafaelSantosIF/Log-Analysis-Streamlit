# Log Analysis Streamlit App

Execute a aplicação web com:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

O App vai tentar carregar: `Linux_2k.log_structured.csv` por padrão. Você também pode subir seu prórprio arquivo CSV pela barra lateral.

## Filtros adicionais
- **Período**: dentre as datas do log; vazio significa sem limite.
- **Componente**: selecione múltiplos; deixar em branco usa todos.
- **Eventos (prefixo)**: modelos de eventos são agrupados pelos dois primeiros termos. Assim, qualquer template que comece com o mesmo prefixo é afetado pelo filtro. Items com única ocorrência não aparecem aqui.
- **Mostrar somente eventos únicos**: alterna para exibir apenas os templates que aparecem exatamente uma vez.
- **Horas (intervalo)**: use o slider para escolher o período do dia; intervalo completo (0‑23) não filtra.

Os filtros começam em branco e só passam a limitar quando você escolhe uma opção.
