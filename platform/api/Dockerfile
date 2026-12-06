# Student Platform API. No credentials are baked in: everything comes from the environment at runtime.
FROM docker.io/library/python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app ./app
ARG BUILD_SHA=dev
ENV BUILD_SHA=${BUILD_SHA}
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "--factory", "app.main:get_app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
