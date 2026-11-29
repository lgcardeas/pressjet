FROM composer:2 AS dependencies
WORKDIR /opt/bench
COPY dompdf/composer.json dompdf/composer.lock ./
RUN composer install --no-dev --no-interaction --no-progress --classmap-authoritative

FROM php:8.4-cli
COPY --from=dependencies /opt/bench/vendor /opt/bench/vendor
COPY dompdf_server.php /opt/bench/index.php
USER nobody
ENTRYPOINT ["php", "-d", "memory_limit=900M", "-S", "0.0.0.0:8080", "/opt/bench/index.php"]
