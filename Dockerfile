FROM node:22-bookworm-slim AS react
WORKDIR /react
RUN npm install --ignore-scripts --no-audit --no-fund --save-exact react@18.3.1 react-dom@18.3.1
FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/mpl OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt requirements-production.txt ./
RUN pip install --no-cache-dir -r requirements-production.txt && useradd --system --uid 10001 --create-home simplex
COPY app.py ./
COPY controllers controllers
COPY models models
COPY database database
COPY templates templates
COPY static static
COPY --from=react /react/node_modules/react/umd/react.production.min.js static/react-v20/react.production.min.js
COPY --from=react /react/node_modules/react-dom/umd/react-dom.production.min.js static/react-v20/react-dom.production.min.js
COPY --from=react /react/node_modules/react/LICENSE static/react-v20/LICENSE-react.txt
COPY --from=react /react/node_modules/react-dom/LICENSE static/react-v20/LICENSE-react-dom.txt
USER simplex
EXPOSE 8000
CMD ["gunicorn","--bind=0.0.0.0:8000","--workers=2","--threads=2","--timeout=90","--access-logfile=-","app:create_app()"]
