#!/bin/sh
# Entrypoint común para web, worker y scheduler.
# - Sin argumentos: arranca nginx + php-fpm (contenedor web).
# - Con argumentos: ejecuta el comando (worker/scheduler).
set -e

if [ "$#" -gt 0 ]; then
    exec "$@"
fi

mkdir -p /var/www/html/storage/framework/cache \
         /var/www/html/storage/framework/sessions \
         /var/www/html/storage/framework/views \
         /var/www/html/storage/logs \
         /var/www/html/bootstrap/cache
chown -R www-data:www-data /var/www/html/storage /var/www/html/bootstrap/cache 2>/dev/null || true

exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf
