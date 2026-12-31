.PHONY: up down logs

# Always start through op run: it injects the secrets referenced in secrets.op.env.
up:
	op run --env-file=secrets.op.env -- docker compose up -d --build
	docker image prune -f --filter label=com.docker.compose.project=parking-status

down:
	docker compose down

logs:
	docker compose logs -f
