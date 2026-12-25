ARG PYTHON_IMAGE=docker.io/library/python:3.12-slim
FROM ${PYTHON_IMAGE}

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

# Copy the repository into a scratch directory and assemble the application from it.
# Layout A (intended): main.py + bot/ folder.
# Layout B (what happens when files are uploaded to GitHub without their folders): all
# bot modules sit next to main.py; the package folder is rebuilt here.
# Any missing file stops the build with a readable message. (A bare `COPY bot ./bot` only
# reports '"/bot": not found' and BuildKit then prints a misleading "context canceled".)
COPY . /src
RUN set -eu; \
    mkdir -p bot; \
    [ -f /src/main.py ] || { echo "ERROR: main.py is missing from the repository root." >&2; exit 1; }; \
    cp /src/main.py ./main.py; \
    if [ -d /src/bot ]; then \
      cp -r /src/bot/. ./bot/; \
    else \
      echo "NOTE: no bot/ folder in the repository; assembling it from the flat files at the repository root."; \
      for m in __init__ admin api_client config middleware renewal security ui verification; do \
        [ -f "/src/$m.py" ] || { echo "ERROR: $m.py is missing from the repository." >&2; exit 1; }; \
        cp "/src/$m.py" "./bot/$m.py"; \
      done; \
    fi; \
    for m in __init__ admin api_client config middleware renewal security ui verification; do \
      [ -f "bot/$m.py" ] || { echo "ERROR: bot/$m.py is missing from the repository." >&2; exit 1; }; \
    done; \
    python -m compileall -q main.py bot; \
    python -c "import main"; \
    rm -rf /src

# Run as an unprivileged user.
RUN useradd --create-home --uid 10001 bot
USER bot

# Long-polling worker: no port is exposed and none is needed.
CMD ["python", "main.py"]
