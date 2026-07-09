#!/usr/bin/env bash
# Script de build para Render: instala dependencias, recopila los estaticos
# (WhiteNoise) y aplica las migraciones de la base de datos.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
