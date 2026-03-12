#!/bin/bash
# Lance Streamlit pour Compagnon Immo
# Accessible sur le reseau Tailscale via 0.0.0.0:8501

cd "$(dirname "$0")"
source venv/bin/activate

streamlit run streamlit/app.py \
  --server.port 8501 \
  --server.address 0.0.0.0 \
  --server.headless true \
  --browser.gatherUsageStats false
