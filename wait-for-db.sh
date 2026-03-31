#!/bin/sh

HOST="db"
PORT="5432"
USER="postgres"

echo "esperando a que la base de datos esté disponible"

until pg_isready -h $HOST -p $PORT -U $USER; do
    >&2 echo "PostgreSQL no está disponible aún"
    sleep 1
done

echo "La base de datos está lista"
