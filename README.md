# Dorper-Black
DEP's de Sheepgenetics

## Despliegue

1. Asegúrate de que el archivo principal es `streamlit_chat_excel.py`.
2. Instala las dependencias desde el archivo `requirements.txt`:

```bash
pip install -r requirements.txt
```

3. Ejecuta localmente con:

```bash
streamlit run streamlit_chat_excel.py
```

## Activar OpenAI

Para habilitar la IA de OpenAI, define una variable de entorno `OPENAI_API_KEY` o `OPEN_AI_KEY` con tu clave de API:

```bash
export OPENAI_API_KEY="tu_clave_openai"
```

En Streamlit Cloud puedes configurar esta clave en `Secrets` o `Environment variables`.

## Despliegue en Streamlit Cloud

1. Sube el repositorio a GitHub.
2. Crea una nueva aplicación en [Streamlit Cloud](https://share.streamlit.io).
3. Selecciona el repositorio y el archivo `streamlit_chat_excel.py`.
4. Añade `OPENAI_API_KEY` en los `Secrets` de la aplicación para activar la IA.
