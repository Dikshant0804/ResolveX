#!/bin/bash
set -e

echo "🚀 Building ResolveX for Render..."

# Install backend dependencies
echo "📦 Installing backend dependencies..."
cd backend
pip install -r requirements.txt

# Seed database
echo "🌱 Seeding database..."
python -m app.seed

cd ..

# Install frontend dependencies
echo "📦 Installing frontend dependencies..."
cd frontend
npm install
npm run build

echo "✅ Build complete!"
