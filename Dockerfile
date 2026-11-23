# A imagem da Lastrea (doc 38, E6): só o Python e as bibliotecas do requirements.txt. O código não entra na imagem: o
# compose.yaml monta o repositório em /lastrea, e o que a API e as Rodadas gravam fica na sua pasta.
FROM python:3.13.18-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LASTREA_RAIZ=/lastrea \
    PYTHONPATH=/lastrea/src

# as correções de segurança do Debian publicadas depois da imagem base (o trivy achou, em 23/11, três altas já
# corrigidas: o apt e a zlib); sem pacote novo, só as versões corrigidas dos que a imagem já tem
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install -r /tmp/requirements.txt && rm /tmp/requirements.txt

# a API não roda como root: um usuário sem privilégios (no Windows, a pasta montada aceita qualquer usuário)
RUN useradd --create-home --uid 1000 lastrea
USER lastrea
WORKDIR /lastrea
EXPOSE 8000
