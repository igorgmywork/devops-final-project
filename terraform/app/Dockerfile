# ---------- Build stage ----------
FROM python:3.11-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --upgrade pip && pip wheel --no-cache-dir --no-deps -r requirements.txt -w /wheels

# ---------- Run stage ----------
FROM python:3.11-slim
WORKDIR /app
# Minimal OS deps (optional but handy for SSL/certs/locales)
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*

# Copy Python deps from build stage
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/*

# Copy app
COPY app.py /app/app.py

# Default envs; REGION can be overridden at runtime
ENV AWS_REGION=us-east-1 \
  FLASK_ENV=production

EXPOSE 5001
CMD ["python", "app.py"]
