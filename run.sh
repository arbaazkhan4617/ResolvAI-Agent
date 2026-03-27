#!/bin/bash
# ResolvAI Startup Script for Hackathon Live Demo

echo "🚀 Starting ResolvAI Agent Server..."
source venv/bin/activate
export PORT=8080
echo "🌐 Dashboard will be live at: http://localhost:8080"
uvicorn main:app --host 0.0.0.0 --port 8080
