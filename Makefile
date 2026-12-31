.PHONY: up down logs

# Refreshes the images first, for security updates.
# Always start through op run: it injects the secrets referenced in secrets.op.env.
up:
	docker compose pull --ignore-buildable
	docker compose build --pull
	op run --env-file=secrets.op.env -- docker compose up -d
	docker image prune -f --filter label=com.docker.compose.project=parking-status

down:
	docker compose down

logs:
	docker compose logs -f
