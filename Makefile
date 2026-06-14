.PHONY: up down status connect stress clean install dev

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

up:
	easy-pg-lab up

up-minimal:
	easy-pg-lab up --minimal

down:
	easy-pg-lab down

down-clean:
	easy-pg-lab down --volumes

status:
	easy-pg-lab status

connect:
	easy-pg-lab connect

connect-replica:
	easy-pg-lab connect --replica

stress:
	easy-pg-lab stress --clients 10 --duration 60

dashboards:
	easy-pg-lab dashboards import
