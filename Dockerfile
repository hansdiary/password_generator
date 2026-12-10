FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app
RUN useradd --create-home --uid 1000 app

COPY requirements/ requirements/
RUN pip install -r requirements/prod.txt

COPY --chown=app:app . .
RUN chmod +x deploy/entrypoint.sh \
    && mkdir -p /app/staticfiles && chown app:app /app/staticfiles

USER app
EXPOSE 8000
ENTRYPOINT ["deploy/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
