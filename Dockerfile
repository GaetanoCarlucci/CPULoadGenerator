# Image to run the CPU load generator in a container (without --plot).
# Build: docker build -t cpuloadgen .
# Run:   docker run --rm cpuloadgen -c 0 -l 0.2 -d 10
FROM python:3.13-slim
LABEL maintainer="GaetanoCarlucci <gaetano.carlucci@gmail.com>"

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY cpu_load_generator.py .
COPY utils/ utils/

USER nobody
ENTRYPOINT ["python", "cpu_load_generator.py"]
CMD ["--help"]
