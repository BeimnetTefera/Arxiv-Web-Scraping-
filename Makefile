# Start everything (DB + PgAdmin + Scraper)
up:
	docker-compose up --build

# Start only the scraper (useful if DB is already running)
scrape:
	docker-compose run --rm scrape_arxiv

# Stop all containers
down:
	docker-compose down

# Show logs for scraper
logs:
	docker-compose logs -f scrape_arxiv

# Reset DB (warning: deletes all data)
reset-db:
	docker-compose down -v
