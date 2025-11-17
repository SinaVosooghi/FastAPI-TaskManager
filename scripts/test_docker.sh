#!/bin/bash
# Script to run e2e tests against dockerized application

set -e

echo "🚀 Starting dockerized application..."
docker-compose up -d

echo "⏳ Waiting for application to be ready..."
sleep 10

echo "📊 Checking health endpoint..."
until curl -f http://localhost:8000/health > /dev/null 2>&1; do
    echo "   Waiting for app to be healthy..."
    sleep 2
done

echo "🗄️  Running database migrations..."
docker-compose exec -T app alembic upgrade head

echo "🧪 Running e2e tests against dockerized app..."
TEST_BASE_URL=http://localhost:8000 pytest tests/e2e/ \
    -v \
    --confcutdir=tests \
    -p no:cacheprovider \
    --override-ini="pythonpath=." \
    -m "not skip" \
    "$@"

EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ All tests passed!"
else
    echo "❌ Some tests failed!"
fi

exit $EXIT_CODE

