.PHONY: up down logs init-dbs etl-clean etl-produce etl-consume etl-summary etl-full frontend reset

# Docker commands
up:
	cd docker && docker compose up -d

down:
	cd docker && docker compose down

logs:
	cd docker && docker compose logs -f

status:
	cd docker && docker compose ps

# Database initialization
init-dbs:
	cd etl && python prepare_dbs.py

# ETL steps
etl-clean:
	cd etl && python cleaning.py

etl-produce:
	cd etl && python data_producer.py

etl-consume-mysql:
	cd etl && python mysql_consumer.py

etl-consume-mongo:
	cd etl && python mongo_consumer.py

etl-consume-cassandra:
	cd etl && python cassandra_consumer.py

etl-consume: etl-consume-mysql etl-consume-mongo etl-consume-cassandra

etl-summary:
	cd etl && python summary_producer.py
	cd etl && python summary_consumer.py

# Full pipeline
etl-full:
	cd etl && python run_pipeline.py

etl-full-skip-clean:
	cd etl && python run_pipeline.py --skip-clean

# Frontend
frontend:
	cd frontend && python app.py

# Reset (destroys all data)
reset:
	cd docker && docker compose down -v
	rm -rf data/cleaned/*

# Install dependencies
install:
	pip install -r requirements.txt
