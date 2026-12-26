# From the root of the repository:
#   docker build -f demo/Dockerfile -t satim-demo .
#   docker run -p 8000:8000 satim-demo
FROM ghcr.io/astral-sh/uv:0.13-python3.14-trixie-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /code
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --group demo --no-install-project
COPY . .
RUN uv sync --locked --no-dev --group demo --no-editable

FROM python:3.14-slim-trixie
RUN useradd --create-home shop
COPY --from=build /code/.venv /code/.venv
COPY demo /code/demo
USER shop
WORKDIR /code/demo
ENV PATH="/code/.venv/bin:$PATH" PYTHONUNBUFFERED=1 DEMO_DATABASE=/tmp/demo.sqlite3 PORT=8000
EXPOSE 8000
# One worker only: the fake bank keeps its orders in memory.
CMD ["sh", "-c", "python manage.py demo_setup && exec gunicorn shop.wsgi --bind 0.0.0.0:$PORT --workers 1 --threads 8 --worker-tmp-dir /dev/shm --access-logfile -"]
