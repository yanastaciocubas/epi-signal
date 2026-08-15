# epi-signal

An agentic copilot over Peru's public health insurance (SIS) open data.
Ingests claims and affiliate data from [Plataforma Nacional de Datos
Abiertos](https://www.datosabiertos.gob.pe/group/seguro-integral-de-salud-sis)
and answers questions about coverage, diagnoses, and health service
utilization, grounded in source data with citations.

## Status

Early build. Current step: validating the data source and standing up
ingestion before touching the agent layer.

## Data source

[Seguro Integral de Salud (SIS)](https://www.datosabiertos.gob.pe/group/seguro-integral-de-salud-sis)
open data, served via a public CKAN API
(`https://www.datosabiertos.gob.pe/api/3/action/`). No authentication
required for public datasets.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# Pull dataset metadata and download resource files
python src/ingest.py

# Unzip and preview file structure, delimiter, encoding, columns
python src/explore.py
```