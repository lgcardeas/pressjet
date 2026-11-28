FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
RUN apt-get update && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-liberation && rm -rf /var/lib/apt/lists/*
COPY services/html/requirements.txt /opt/html/requirements.txt
RUN pip install --only-binary=:all: --require-hashes --no-cache-dir -r /opt/html/requirements.txt && install -d -o 65532 -g 65532 -m 700 /run/pressjet-html
COPY experiments/html-invoices/import_invoice.py experiments/html-invoices/invoice_css.py experiments/html-invoices/print_input.py experiments/html-invoices/print_html.py services/html/worker.py services/html/accessible.py /opt/html/
ENV XDG_CACHE_HOME=/tmp/cache
USER 65532:65532
ENTRYPOINT ["python","-B","/opt/html/worker.py"]
