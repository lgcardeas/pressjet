FROM rust:1.92-slim-bookworm AS native
WORKDIR /native
ENV PYO3_NO_PYTHON=1
COPY services/html/native/Cargo.toml services/html/native/Cargo.lock ./
COPY services/html/native/src src
RUN cargo build --release --locked

FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
RUN apt-get update && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-liberation && rm -rf /var/lib/apt/lists/*
COPY services/html/requirements.txt /opt/html/requirements.txt
RUN pip install --only-binary=:all: --require-hashes --no-cache-dir -r /opt/html/requirements.txt && install -d -o 65532 -g 65532 -m 700 /run/pressjet-html
COPY experiments/html-invoices/import_invoice.py experiments/html-invoices/invoice_css.py experiments/html-invoices/print_input.py experiments/html-invoices/print_html.py services/html/worker.py services/html/accessible.py /opt/html/
COPY --from=native /native/target/release/libpressjet_html_layout.so /opt/html/pressjet_html_layout.so
COPY services/html/native_rows.py /opt/html/
ENV XDG_CACHE_HOME=/tmp/cache
USER 65532:65532
ENTRYPOINT ["python","-B","/opt/html/worker.py"]
