FROM python:3.14.4-slim-bookworm@sha256:fc74d22ffd0d5ac395a4b7bdda75a4539758862c49ebf3005647084631e63789

ARG OFL_BUILD_GIT_COMMIT=unknown

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=12 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    OFL_BUILD_GIT_COMMIT=${OFL_BUILD_GIT_COMMIT} \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /opt/openfusionlab

COPY deployment/constraints.txt /tmp/constraints.txt
COPY pyproject.toml README.md ./
COPY solver ./solver
COPY service ./service
COPY reference ./reference

RUN python -m pip install --no-cache-dir --constraint /tmp/constraints.txt \
        numpy scipy sympy matplotlib argon2-cffi fastapi jsonschema starlette uvicorn \
    && groupadd --gid 10001 openfusionlab \
    && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin openfusionlab \
    && mkdir -p /var/lib/openfusionlab /run/openfusionlab /tmp/matplotlib \
    && chown -R 10001:10001 /var/lib/openfusionlab /run/openfusionlab /tmp/matplotlib \
    && rm -f /tmp/constraints.txt

USER 10001:10001

ENTRYPOINT ["python", "-m", "service.cli"]
CMD ["run-api"]
