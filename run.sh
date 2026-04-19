#!/bin/bash
set -e
echo "Installing dependencies..."
pip install -r requirements.txt --quiet
echo "Starting Transformation Office dashboard..."
streamlit run app.py --server.port 8501 --server.headless false
