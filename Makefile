.PHONY: dev down logs ps fmt test

dev:
	docker compose up -d --build

down:
	docker compose down -v

logs:
	docker compose logs -f --tail=200

ps:
	docker compose ps

fmt:
	@echo "(اختياري) شغّل formatter في services/api و apps/web حسب بيئتك"

test:
	python -m compileall -q services/api/app services/worker/app
	@echo "OK: python syntax"
	@echo "بعد تشغيل docker compose: شغّل ./scripts/smoke_local.sh"
